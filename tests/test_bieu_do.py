from pathlib import Path

import pandas as pd
from matplotlib.figure import Figure

from src.phu_tai_dien import ve_bieu_do
from src.phu_tai_dien.bieu_do import BoVeBieuDo
from src.phu_tai_dien.cau_hinh import CauHinh


def test_ve_png_vao_thu_muc_tam(tmp_path: Path) -> None:
    """Kiểm tra cả 11 ảnh PNG khi dữ liệu chỉ có một giờ và thiếu cột tùy chọn."""
    df = pd.DataFrame(
        {
            "thoi_diem_utc": ["2024-01-01T00:00Z"],
            "nam": [2024],
            "gio": [1],
            "mua_trong_nam": ["dong"],
            "nhom_nhiet_do": ["mat"],
            "loai_ngay": ["le"],
            "phu_tai_mw": [100.0],
            "phu_tai_du_mw": [-2.0],
            "nhiet_do_c": [4.0],
        }
    )
    dich = tmp_path / "hinh"
    cac_tep = ve_bieu_do(df, dich)
    assert {tep.stem for tep in cac_tep} == {
        "nhip_ngay",
        "gio_dinh",
        "chenh_lech_nhiet_do",
        "dai_dich",
        "chenh_lech_gio_mua",
        "phu_tai_theo_mua",
        "nhiet_do_phu_tai",
        "phu_tai_du",
        "xu_huong_thang",
        "phan_bo_phu_tai",
        "tuong_quan_thoi_tiet",
    }
    for tep in cac_tep:
        assert tep.parent == dich
        assert tep.read_bytes().startswith(bytes.fromhex("89504e470d0a1a0a"))
        assert tep.stat().st_size > 1000


def test_tuong_quan_va_duong_phu_tai() -> None:
    """Kiểm tra hệ số với tốc độ gió và phép đổi trung bình giờ từ MW sang GW."""
    df = pd.DataFrame(
        {
            "gio": [8, 8],
            "phu_tai_mw": [2000, 4000],
            "phu_tai_du_mw": [1000, 2000],
            "dien_mat_troi_mw": [200, 400],
            "toc_do_gio_10m_kmh": [20, 10],
        }
    )
    ve = BoVeBieuDo(CauHinh())
    hinh = Figure()
    ve._tuong_quan(hinh, df)
    assert hinh.axes[0].images[0].get_array()[0, 1] == -1
    hinh = Figure()
    ve._phu_tai_du(hinh, df)
    assert [duong.get_ydata()[8] for duong in hinh.axes[0].lines] == [3, 1.5, 0.3]
