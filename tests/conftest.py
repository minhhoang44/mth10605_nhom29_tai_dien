from pathlib import Path

import pandas as pd
import pytest

from phu_tai_dien.lam_sach import BoGhepBang

MAU = Path(__file__).parent / "du_lieu_mau"


@pytest.fixture
def tho():
    """Đọc ba tệp CSV mẫu thành các bảng dữ liệu thô theo tên nguồn."""
    return {ten: pd.read_csv(MAU / f"{ten}.csv") for ten in ("phu_tai", "thoi_tiet", "ngay_le")}


@pytest.fixture
def sach(tho):
    """Làm sạch và ghép ba bảng mẫu thành bảng theo giờ."""
    return BoGhepBang().ghep(**tho)
