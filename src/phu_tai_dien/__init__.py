"""Sáu hàm công khai để xử lý bộ dữ liệu phụ tải điện."""

from pathlib import Path

import pandas as pd

from .cau_hinh import CauHinh
from .lam_sach import lam_sach as _lam_sach
from .lam_sach import thong_ke_lam_sach as _thong_ke_lam_sach
from .phan_tich import BoPhanTich

__all__ = [
    "nap_du_lieu",
    "lam_sach",
    "thong_ke_lam_sach",
    "tong_hop",
    "tra_loi_cau_hoi",
    "ve_bieu_do",
]


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Doc du lieu tu duong dan va tra ve bang cua nguon tuong ung.

    Tham so:
        duong_dan: duong dan den tep hoac thu muc nguon.

    Tra ve:
        Bang du lieu tho cua mot nguon, ghep theo dong neu co nhieu tep.

    Ngoai le:
        ThieuCotError: khi thieu cot bat buoc.
        LoiDuLieu: khi khong doc duoc CSV, bang rong hoac nguon khong dong nhat.
    """
    from .nap import nap_du_lieu as doc_nguon

    return doc_nguon(duong_dan)


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lam sach bang dau vao theo quy tac cua nguon du lieu.

    Tham so:
        df: bang tho cua mot nguon phu tai, thoi tiet hoac ngay le.

    Tra ve:
        Bang da chuan hoa kem thong ke trong attrs["thong_ke_lam_sach"].

    Ngoai le:
        ThieuCotError: khi thieu cot bat buoc.
        LoiDuLieu: khi cau hinh, moc thoi gian hoac ma bang khong hop le.
    """
    return _lam_sach(df)


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Tra ve so loi theo tung loai trong qua trinh lam sach bang.

    Tham so:
        truoc: bang tho dung de tinh lai neu ket qua chua luu thong ke.
        sau: bang sau khi lam sach, co the chua thong ke trong attrs.

    Tra ve:
        Tu dien dem gia tri thieu, ban ghi trung, loi kieu va danh muc da chuan hoa.

    Ngoai le:
        ThieuCotError: khi thieu cot bat buoc.
        LoiDuLieu: khi cau hinh, moc thoi gian hoac ma bang khong hop le.
    """
    return _thong_ke_lam_sach(truoc, sau)


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tinh phu tai trung binh theo nhom voi trong so bang nhau cho moi gio.

    Tham so:
        df: bang phu tai da ghep theo gio UTC.
        theo: danh sach ten cot dung de nhom, de trong de tinh tren toan bang.

    Tra ve:
        Bang phu_tai_mw trung binh cua tung nhom hoac mot dong trung binh toan bang.

    Ngoai le:
        ThieuCotError: khi df thieu phu_tai_mw hoac mot cot trong theo.
        LoiDuLieu: khi cau hinh bi thieu hoac khong hop le.
    """
    return BoPhanTich(CauHinh()).tong_hop(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Tra ve cac chi so va ket luan tu bang phu tai theo gio.

    Tham so:
        df: bang phu tai da ghep theo gio UTC.

    Tra ve:
        Tu dien gom so dong, cac bang ket qua, thong ke dai dich va ket luan.

    Ngoai le:
        ThieuCotError: khi thieu cot bat buoc.
        LoiDuLieu: khi bang rong, moc UTC sai hoac trung, hay ky so sanh khong hop le.
    """
    return BoPhanTich(CauHinh()).tra_loi_cau_hoi(df)


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Luu bieu do phan tich vao thu muc dich va tra ve danh sach duong dan anh.

    Tham so:
        df: bang phu tai da ghep theo gio UTC.
        thu_muc_ra: thu muc luu anh, se duoc tao neu chua co.

    Tra ve:
        Danh sach duong dan cua 11 anh da luu.

    Ngoai le:
        ThieuCotError: khi thieu cot bat buoc.
        LoiDuLieu: khi bang rong, moc UTC sai hoac trung, hay ky so sanh khong hop le.
        OSError: khi khong the tao thu muc hoac ghi tep.
    """
    from .bieu_do import BoVeBieuDo

    return BoVeBieuDo(CauHinh()).ve_bieu_do(df, thu_muc_ra)
