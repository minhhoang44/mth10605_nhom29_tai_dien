"""Kiểm tra các trang Streamlit bằng bảng giờ nhỏ, không cần dữ liệu thật."""

from pathlib import Path

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest

from src.phu_tai_dien.cau_hinh import CauHinh


def test_trang_va_bo_loc(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Kiểm tra 11 biểu đồ, lọc theo năm, xuất bảng và đặt lại bộ lọc."""
    monkeypatch.setattr(CauHinh, "duong_dan", lambda _self, _ten: tmp_path)
    df = pd.DataFrame(
        {
            "thoi_diem_utc": ["2023-12-25T10:00Z", "2024-12-02T10:00Z"],
            "nam": [2023, 2024],
            "gio": 11,
            "mua_trong_nam": "dong",
            "nhom_nhiet_do": "mat",
            "loai_ngay": ["le", "lam_viec"],
            "phu_tai_mw": [40000, 60000],
            "phu_tai_du_mw": 30000,
            "nhiet_do_c": [2, 6],
            "ty_le_tai_tao_pct": 50,
            "dien_mat_troi_mw": 5000,
            "gio_tren_bo_mw": 3000,
            "gio_ngoai_khoi_mw": 2000,
            "do_am_pct": 50,
            "luong_mua_mm": 0,
            "may_che_phu_pct": 20,
            "buc_xa_wm2": 40,
            "toc_do_gio_10m_kmh": 10,
        }
    )
    df.to_csv(tmp_path / "phu_tai_theo_gio.csv", index=False)
    app = AppTest.from_file(
        str(Path(__file__).resolve().parents[1] / "app.py"), default_timeout=30
    ).run()
    for ten, so_hinh in zip(app.radio[0].options, [2, 3, 4, 1, 1, 0, 0], strict=True):
        app.radio[0].set_value(ten).run()
        assert not app.exception
        assert len(app.get("plotly_chart")) == so_hinh
    app.radio[0].set_value("Tổng quan").run()
    app.multiselect[0].select(2024).run()
    assert app.metric[0].value == "60.00 GW"
    app.radio[0].set_value("Dữ liệu").run()
    assert len(app.dataframe[0].value) == 1
    app.button[0].click().run()
    assert len(app.dataframe[0].value) == 2
