"""Sáu hàm công khai để xử lý bộ dữ liệu phụ tải điện."""

from importlib import import_module
from pathlib import Path

import pandas as pd

from . import lam_sach as _mo_dun_b
from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieu
from .phan_tich import BoPhanTich

__all__ = ["nap_du_lieu", "lam_sach", "thong_ke_lam_sach", "tong_hop",
           "tra_loi_cau_hoi", "ve_bieu_do"]


def _ban_giao(mo_dun, ten):
    """Tìm hàm theo tên trong mô-đun và báo lỗi nếu hàm chưa có."""
    ham = getattr(mo_dun, ten, None)
    if ham is None:
        raise LoiDuLieu(f"Chưa có {ten} trong {Path(mo_dun.__file__).name}")
    return ham


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Đọc dữ liệu từ đường dẫn và trả về bảng của nguồn tương ứng."""
    mo_dun = import_module(".nap", __name__)
    return _ban_giao(mo_dun, "nap_du_lieu")(duong_dan)


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Làm sạch bảng đầu vào theo quy tắc của nguồn dữ liệu."""
    return _ban_giao(_mo_dun_b, "lam_sach")(df)


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Trả về số lỗi theo từng loại trong quá trình làm sạch bảng."""
    return _ban_giao(_mo_dun_b, "thong_ke_lam_sach")(truoc, sau)


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    """Tính phụ tải trung bình theo nhóm hoặc trên toàn bảng nếu không có cột nhóm."""
    return BoPhanTich(CauHinh()).tong_hop(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    """Trả về các chỉ số và kết luận từ bảng phụ tải theo giờ."""
    return BoPhanTich(CauHinh()).tra_loi_cau_hoi(df)


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    """Lưu biểu đồ phân tích vào thư mục đích và trả về danh sách đường dẫn ảnh."""
    from .bieu_do import BoVeBieuDo

    return BoVeBieuDo(CauHinh()).ve_bieu_do(df, thu_muc_ra)
