"""Điểm vào dòng lệnh của đồ án phụ tải điện Đức."""

import argparse
import json
import logging
import sys
from datetime import timedelta
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))
from phu_tai_dien.bieu_do import BoVeBieuDo
from phu_tai_dien.cau_hinh import CauHinh
from phu_tai_dien.lam_sach import BoGhepBang, UTC
from phu_tai_dien.lop_co_so import LoiDuLieu
from phu_tai_dien.nap import cac_nguon, ghi_csv, trong_ky
from phu_tai_dien.phan_tich import BoPhanTich


def cache_du(ten, nguon, dau, cuoi, cfg):
    if not nguon.duong_dan.is_file():
        return False
    try:
        df = trong_ky(nguon.nap(), ten, dau, cuoi, cfg)
        if ten == "ngay_le":
            import holidays
            nguon_le = cfg.lay("nguon.ngay_le")
            lich = holidays.country_holidays(nguon_le["quoc_gia"], years=range(dau.year, cuoi.year + 1),
                                              language=nguon_le["ngon_ngu"])
            da_co = set(pd.to_datetime(df.ngay).dt.date)
            return set(lich).issubset(da_co)
        mui = cfg.lay("thoi_gian.mui_gio_hien_thi") if ten == "phu_tai" else "UTC"
        buoc = "15min" if ten == "phu_tai" else "h"
        moc = pd.date_range(pd.Timestamp(dau, tz=mui), pd.Timestamp(cuoi + timedelta(days=1), tz=mui),
                            inclusive="left", freq=buoc).tz_convert("UTC")
        cot = cfg.lay(f"nguon.{ten}.cot_thoi_gian")
        gio = pd.to_datetime(df[cot], format="mixed", utc=True)
        if ten == "phu_tai":
            return moc.difference(gio).empty
        return all(moc.difference(gio[df.bang.eq(ma)]).empty for ma in nguon.ma_vung)
    except (LoiDuLieu, ValueError, OSError):
        return False


def chay(cfg, buoc):
    nhat_ky = cfg.duong_dan("nhat_ky")
    nhat_ky.parent.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(filename=nhat_ky, encoding="utf-8", level=logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s", force=True)
    if buoc == "nap":
        for ten, nguon, dau, cuoi in cac_nguon(cfg):
            if cache_du(ten, nguon, dau, cuoi, cfg):
                logging.info("Đã đủ dữ liệu trong %s", nguon.duong_dan)
            else:
                nguon.tai_ve(dau, cuoi)
                logging.info("Đã tải %s", nguon.duong_dan)
        return

    sach = cfg.duong_dan("processed") / "phu_tai_theo_gio.csv"
    thong_tin = sach.with_suffix(".json")
    if buoc in {"lam-sach", "tat-ca"}:
        tho = {"phu_tai": [], "thoi_tiet": [], "ngay_le": []}
        for ten, nguon, dau, cuoi in cac_nguon(cfg):
            df = trong_ky(nguon.nap(), ten, dau, cuoi, cfg)
            cot = list(cfg.lay(f"anh_xa_cot.{ten}"))
            if ten == "thoi_tiet":
                cot.append("bang")
            tho[ten].append(df[cot])
        nguon = {k: pd.concat(v, ignore_index=True) for k, v in tho.items()}
        df = BoGhepBang(cfg).ghep(**nguon)
        if df.empty:
            raise LoiDuLieu("Phụ tải và thời tiết không có giờ chung")
        chi_tiet = {"so_dong_tho": {k: len(v) for k, v in nguon.items()},
                    "thong_ke_lam_sach": df.attrs["thong_ke_lam_sach"]}
        logging.info("Thống kê làm sạch: %s", chi_tiet)
        ghi_csv(df, sach)
        thong_tin.write_text(json.dumps(chi_tiet, indent=2), encoding="utf-8")
        if buoc == "lam-sach":
            return
    else:
        df = pd.read_csv(sach, float_precision="round_trip")
        df[UTC] = pd.to_datetime(df[UTC], utc=True)
        df["thoi_diem_dia_phuong"] = df[UTC].dt.tz_convert(cfg.lay("thoi_gian.mui_gio_hien_thi"))

    bang, tom_tat = BoPhanTich(cfg).phan_tich(df)
    if buoc in {"phan-tich", "tat-ca"}:
        tom_tat.update(json.loads(thong_tin.read_text(encoding="utf-8")))
        for ten, du_lieu in bang.items():
            ghi_csv(du_lieu, cfg.duong_dan("bang") / f"{ten}.csv")
        dich = cfg.duong_dan("tom_tat")
        dich.parent.mkdir(parents=True, exist_ok=True)
        dich.write_text(json.dumps(tom_tat, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    if buoc in {"bieu-do", "tat-ca"}:
        BoVeBieuDo(cfg).ve(df, cfg.duong_dan("hinh"), bang)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--giai-doan", choices=["nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca"],
                        default="tat-ca")
    parser.add_argument("--cau-hinh", default="cau_hinh.yaml")
    args = parser.parse_args()
    try:
        cfg = CauHinh(args.cau_hinh)
        chay(cfg, args.giai_doan)
    except (LoiDuLieu, OSError, ValueError, KeyError) as loi:
        print(f"Lỗi: {loi}", file=sys.stderr)
        return 1
    print(f"Hoàn tất {args.giai_doan}. Nhật ký: {cfg.duong_dan('nhat_ky')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
