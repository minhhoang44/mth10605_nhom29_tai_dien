"""Điểm vào cho năm giai đoạn của đồ án phụ tải điện."""

import argparse
import json
import logging
import platform
import sys
from collections.abc import Callable
from pathlib import Path
from tempfile import NamedTemporaryFile
from time import perf_counter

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


def tep_nguon(ch: CauHinh) -> dict[str, list[Path]]:
    """Liệt kê từng CSV theo cấu hình để đọc và ghi nguồn vào bản tóm tắt."""
    nam = range(ch.ngay_bat_dau.year, ch.ngay_ket_thuc.year + 1)
    nguon = {}
    for ten in ("phu_tai", "thoi_tiet"):
        mau = ch.lay(f"nguon.{ten}.tep_raw")
        nguon[ten] = [ch.duong_dan("raw") / mau.format(nam=n) for n in nam]
    nguon["ngay_le"] = [ch.duong_dan("external") / ch.lay("nguon.ngay_le.tep")]
    return nguon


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
    for ten, tep in tep_nguon(ch).items():
        truoc = pd.concat([goi.nap_du_lieu(p) for p in tep], ignore_index=True)
        so_dong[ten] = len(truoc)
        nguon_tho[ten] = truoc
    bang = BoGhepBang(ch).ghep(**nguon_tho)
    if bang.empty:
        raise LoiDuLieu("Phụ tải và thời tiết không có giờ chung")
    return bang, {"so_dong_tho": so_dong, "thong_ke_lam_sach": bang.attrs["thong_ke_lam_sach"]}


def tao_ket_qua(df: pd.DataFrame, tom_tat: dict) -> dict[str, float | str]:
    """Tính các chỉ số từ bảng giờ và kết quả phân tích theo mục 5.4."""
    ket_qua = {
        "phu_tai_trung_binh_mw": float(df.phu_tai_mw.mean()),
        "phu_tai_cao_nhat_mw": float(df.phu_tai_mw.max()),
        "gio_dinh_trung_binh": int(df.groupby("gio").phu_tai_mw.mean().idxmax()),
    }
    for dong in tom_tat["phu_tai_theo_mua"]:
        if dong["phu_tai_mw"] is not None:
            ket_qua[f"phu_tai_mua_{dong['mua_trong_nam']}_mw"] = dong["phu_tai_mw"]
    for dong in tom_tat["chenh_lech_nhiet_do"]:
        if dong["chenh_lech_mw"] is not None:
            ket_qua[f"chenh_lech_{dong['nhom_nhiet_do']}_mw"] = dong["chenh_lech_mw"]
    dai_dich = tom_tat["thong_ke_dai_dich"]
    if dai_dich["did_hdd_mw"] is not None:
        ket_qua["did_hdd_mw"] = dai_dich["did_hdd_mw"]
    for nam, muc in dai_dich["thay_doi_pct"].items():
        ket_qua[f"thay_doi_{nam}_pct"] = muc
    for i, cau in enumerate(tom_tat["ket_luan"], 1):
        ket_qua[f"ket_luan_{i}"] = cau
    return ket_qua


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
    bat_dau = perf_counter()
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
        nhat_ky.info("Đã ghi %d bảng", len(bang))
    cac_tep = []
    if giai_doan in ("bieu-do", "tat-ca"):
        cac_tep = BoVeBieuDo(ch).ve_tu_bang(bang, ch.duong_dan("hinh"), df)
        nhat_ky.info("Đã ghi %d hình", len(cac_tep))

    dich = ch.duong_dan("tom_tat")
    hinh = [(Path(ch.lay("duong_dan.hinh")) / p.name).as_posix() for p in cac_tep]
    if giai_doan == "bieu-do":
        if dich.is_file():
            cu = json.loads(dich.read_text(encoding="utf-8"))
            if "ket_qua" in cu:
                ghi_json({**cu, "hinh": hinh}, dich)
        return

    nguon = [
        {
            "ten": ch.lay(f"nguon.{ten}.ten"),
            "loai": "csv",
            "duong_dan": p.relative_to(ch.THU_MUC_GOC, walk_up=True).as_posix(),
        }
        for ten, tep in tep_nguon(ch).items()
        for p in tep
    ]
    thu_muc = Path(ch.lay("duong_dan.bang"))
    bao_cao = {
        "nhom": ch.lay("nhom.so_nhom"),
        "thanh_vien": ch.lay("nhom.thanh_vien"),
        "cau_hoi": (
            "Phụ tải và chênh lệch giữa ngày làm việc với ngày nghỉ thay đổi ra sao "
            "theo nhiệt độ? Giờ đỉnh phụ tải và phụ tải dư thay đổi thế nào theo mùa và năm?"
        ),
        "nguon_du_lieu": nguon if thong_ke else [],
        "so_dong_tho": sum(thong_ke["so_dong_tho"].values()) if thong_ke else None,
        "so_dong_sach": tom_tat["so_dong_sach"],
        "thong_ke_lam_sach": thong_ke.get("thong_ke_lam_sach"),
        "ket_qua": tao_ket_qua(df, tom_tat),
        "hinh": hinh,
        "bang": [(thu_muc / f"{ten}.csv").as_posix() for ten in bang],
        "seed": ch.lay("ngau_nhien.seed"),
        "phien_ban_python": platform.python_version(),
        "thoi_gian_chay_giay": round(perf_counter() - bat_dau, 3),
    }
    ghi_json(bao_cao, dich)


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
        sys.stdout.write(f"[xong] {tham_so.giai_doan}\n")
    except (LoiDuLieu, OSError, KeyError, ValueError) as loi:
        nhat_ky.error("%s", loi)
        bo_doc.exit(1, f"Lỗi giai đoạn {tham_so.giai_doan}: {loi}\n")


if __name__ == "__main__":
    main()
