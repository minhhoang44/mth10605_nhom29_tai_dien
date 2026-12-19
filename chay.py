"""Điểm vào cho năm giai đoạn của đồ án phụ tải điện."""

import argparse
import json
import logging
import sys
from collections.abc import Callable
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd

from src import phu_tai_dien as goi
from src.phu_tai_dien.bieu_do import BoVeBieuDo
from src.phu_tai_dien.cau_hinh import CauHinh
from src.phu_tai_dien.lam_sach import BoGhepBang
from src.phu_tai_dien.lop_co_so import LoiDuLieu
from src.phu_tai_dien.phan_tich import BoPhanTich


def ghi_tep(dich: Path, ghi: Callable[[Path], object]) -> None:
    """Chi thay tep dich sau khi ghi thanh cong.

    Tham so:
        dich: duong dan tep ket qua.
        ghi: ham nhan duong dan tep tam va ghi noi dung vao tep.

    Tra ve:
        None.

    Ngoai le:
        OSError: khi khong the tao thu muc hoac ghi tep.
    """
    dich.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=dich.parent, delete=False) as tep:
        tam = Path(tep.name)
    try:
        ghi(tam)
        tam.replace(dich)
    finally:
        tam.unlink(missing_ok=True)


def ghi_json(du_lieu: object, dich: Path) -> None:
    """Ghi du lieu thanh JSON UTF-8 va tu choi gia tri NaN hoac vo cuc.

    Tham so:
        du_lieu: du lieu can ghi duoi dang JSON.
        dich: duong dan tep ket qua.

    Tra ve:
        None.

    Ngoai le:
        OSError: khi khong the tao thu muc hoac ghi tep.
        ValueError: khi du lieu chua NaN hoac vo cuc.
        TypeError: khi doi tuong khong ma hoa duoc thanh JSON.
    """
    noi_dung = json.dumps(du_lieu, ensure_ascii=False, indent=2, allow_nan=False)
    ghi_tep(dich, lambda tam: tam.write_text(noi_dung, encoding="utf-8"))


def tao_bang_sach(ch: CauHinh) -> tuple[pd.DataFrame, dict[str, dict[str, int]]]:
    """Doc, lam sach va ghep ba nguon du lieu theo gio.

    Tham so:
        ch: cau hinh cua du an.

    Tra ve:
        Cap gom bang theo gio va tu dien so dong tho cung thong ke lam sach.

    Ngoai le:
        ThieuCotError: khi thieu cot nguon.
        LoiDuLieu: khi du lieu sai hoac phu tai va thoi tiet khong co gio chung.
    """
    nguon_tho = {}
    so_dong = {}
    for ten in ["phu_tai", "thoi_tiet", "ngay_le"]:
        if ten == "ngay_le":
            tep = [ch.duong_dan("external") / ch.lay("nguon.ngay_le.tep")]
        else:
            mau = ch.lay(f"nguon.{ten}.tep_raw")
            tep = [
                ch.duong_dan("raw") / mau.format(nam=nam)
                for nam in range(ch.ngay_bat_dau.year, ch.ngay_ket_thuc.year + 1)
            ]
        truoc = pd.concat([goi.nap_du_lieu(p) for p in tep], ignore_index=True)
        so_dong[ten] = len(truoc)
        nguon_tho[ten] = truoc
    bang = BoGhepBang(ch).ghep(**nguon_tho)
    if bang.empty:
        raise LoiDuLieu("Phụ tải và thời tiết không có giờ chung")
    return bang, {"so_dong_tho": so_dong, "thong_ke_lam_sach": bang.attrs["thong_ke_lam_sach"]}


def chay(ch: CauHinh, giai_doan: str, nhat_ky: logging.Logger) -> None:
    """Chay giai doan duoc chon va luu ket qua theo cau hinh cua do an.

    Tham so:
        ch: cau hinh cua du an.
        giai_doan: ten giai doan can chay hoac tat-ca.
        nhat_ky: doi tuong ghi nhat ky cua chuong trinh.

    Tra ve:
        None.

    Ngoai le:
        OSError: khi khong the tao thu muc hoac ghi tep.
        LoiDuLieu: khi thieu bang sach hoac du lieu khong hop le.
    """
    if giai_doan == "nap":
        from src.phu_tai_dien.nap import NguonEnergyCharts, NguonNgayLe, NguonOpenMeteo

        for nguon in (NguonEnergyCharts, NguonOpenMeteo, NguonNgayLe):
            nguon(ch).tai_ve()
        return

    tep_sach = ch.duong_dan("processed") / "phu_tai_theo_gio.csv"
    tep_dem = tep_sach.with_suffix(".json")
    thong_ke = {}
    if giai_doan in ("lam-sach", "tat-ca"):
        df, thong_ke = tao_bang_sach(ch)
        ghi_tep(tep_sach, lambda tam: df.to_csv(tam, index=False))
        ghi_json(thong_ke, tep_dem)
        nhat_ky.info("Làm sạch và ghép được %d giờ. %s", len(df), thong_ke)
        if giai_doan == "lam-sach":
            return
    else:
        if not tep_sach.is_file():
            raise LoiDuLieu(f"Thiếu bảng theo giờ {tep_sach}. Cần chạy giai đoạn lam-sach.")
        df = pd.read_csv(tep_sach)
        if tep_dem.is_file():
            thong_ke = json.loads(tep_dem.read_text(encoding="utf-8"))

    bang, tom_tat = BoPhanTich(ch).phan_tich(df)
    if giai_doan in ("phan-tich", "tat-ca"):
        for ten, du_lieu in bang.items():
            ghi_tep(
                ch.duong_dan("bang") / f"{ten}.csv",
                lambda tam, bang_csv=du_lieu: bang_csv.to_csv(tam, index=False),
            )
        ghi_json({**thong_ke, **tom_tat}, ch.duong_dan("tom_tat"))
    if giai_doan in ("bieu-do", "tat-ca"):
        cac_tep = BoVeBieuDo(ch).ve_tu_bang(bang, ch.duong_dan("hinh"), df)
        nhat_ky.info("Đã ghi %d hình", len(cac_tep))


def main() -> None:
    """Doc tham so dong lenh, thiet lap nhat ky va chay giai doan duoc yeu cau.

    Tham so:
        Khong co.

    Tra ve:
        None.

    Ngoai le:
        SystemExit: khi hien thi tro giup, tham so sai hoac chay that bai.
    """
    if sys.platform == "win32":
        for luong in (sys.stdout, sys.stderr):
            if not luong.isatty():
                luong.reconfigure(encoding="utf-8")
    bo_doc = argparse.ArgumentParser(description="Phân tích phụ tải điện tại Đức")
    bo_doc.add_argument(
        "--giai-doan", default="nap", choices=["nap", "lam-sach", "phan-tich", "bieu-do", "tat-ca"]
    )
    bo_doc.add_argument("--cau-hinh", default="cau_hinh.yaml")
    tham_so = bo_doc.parse_args()
    nhat_ky = logging.getLogger("phu_tai_dien")
    try:
        ch = CauHinh(tham_so.cau_hinh)
        tep = ch.duong_dan("nhat_ky")
        tep.parent.mkdir(parents=True, exist_ok=True)
        logging.basicConfig(
            filename=tep,
            encoding="utf-8",
            level=logging.INFO,
            format="%(asctime)s %(levelname)s %(message)s",
        )
        chay(ch, tham_so.giai_doan, nhat_ky)
        nhat_ky.info("Hoàn thành %s", tham_so.giai_doan)
    except (LoiDuLieu, OSError, KeyError, ValueError) as loi:
        nhat_ky.error("%s", loi)
        bo_doc.exit(1, f"Lỗi giai đoạn {tham_so.giai_doan}: {loi}\n")


if __name__ == "__main__":
    main()
