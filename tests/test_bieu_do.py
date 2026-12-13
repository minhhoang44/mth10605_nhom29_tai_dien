from pathlib import Path
import sys

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.phu_tai_dien import ve_bieu_do


def test_ve_png_vao_thu_muc_tam(tmp_path):
    """Kiểm tra bốn ảnh xuất ra có đúng định dạng PNG và nằm trong thư mục tạm."""
    df = pd.DataFrame({
        "thoi_diem_utc": ["2024-01-01T00:00Z"], "nam": [2024], "gio": [1],
        "mua_trong_nam": ["dong"], "nhom_nhiet_do": ["mat"], "loai_ngay": ["le"],
        "phu_tai_mw": [100.0], "phu_tai_du_mw": [-2.0], "nhiet_do_c": [4.0],
    })
    dich = tmp_path / "hinh"
    cac_tep = ve_bieu_do(df, dich)
    assert len(set(cac_tep)) == 4
    for tep in cac_tep:
        assert tep.parent == dich
        assert tep.read_bytes().startswith(bytes.fromhex("89504e470d0a1a0a"))
        assert tep.stat().st_size > 1000
