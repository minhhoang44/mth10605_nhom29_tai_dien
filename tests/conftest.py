from pathlib import Path

import pandas as pd
import pytest

from phu_tai_dien.lam_sach import BoGhepBang


@pytest.fixture(scope="session")
def thu_muc_mau() -> Path:
    """Xac dinh thu muc chua du lieu mau cua bo kiem thu.

    Tham so:
        Khong co.

    Tra ve:
        Duong dan den thu muc du_lieu_mau.

    Ngoai le:
        Khong co.
    """
    return Path(__file__).parent / "du_lieu_mau"


@pytest.fixture
def tho(thu_muc_mau: Path) -> dict[str, pd.DataFrame]:
    """Đọc ba tệp CSV mẫu thành các bảng dữ liệu thô theo tên nguồn."""
    return {
        ten: pd.read_csv(thu_muc_mau / f"{ten}.csv") for ten in ("phu_tai", "thoi_tiet", "ngay_le")
    }


@pytest.fixture
def sach(tho: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Làm sạch và ghép ba bảng mẫu thành bảng theo giờ."""
    return BoGhepBang().ghep(**tho)
