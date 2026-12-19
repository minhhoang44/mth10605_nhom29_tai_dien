from pathlib import Path

import pandas as pd
import pytest

from phu_tai_dien import lam_sach, thong_ke_lam_sach
from phu_tai_dien.lam_sach import BoGhepBang
from phu_tai_dien.lop_co_so import LoiDuLieu


def test_mau_tinh_tay(tho: dict[str, pd.DataFrame], sach: pd.DataFrame) -> None:
    """Đối chiếu kết quả với mẫu tính tay và kiểm tra dữ liệu gốc được giữ nguyên."""
    mau = pd.read_csv(Path(__file__).parent / "du_lieu_mau/sach.csv")
    pd.testing.assert_frame_equal(sach[mau.columns], mau, check_dtype=False)
    assert sach.phu_tai_du_mw.eq(-5).all() and sach.ty_le_tai_tao_pct.eq(105).all()
    dau = tho["phu_tai"].copy()
    a = lam_sach(dau)
    assert thong_ke_lam_sach(dau, a)["ban_ghi_trung"] == 1
    pd.testing.assert_frame_equal(a, lam_sach(dau))
    pd.testing.assert_frame_equal(dau, tho["phu_tai"])


def test_ngay_loi(tho: dict[str, pd.DataFrame]) -> None:
    """Kiểm tra thông báo lỗi nêu đúng số mốc thời gian không hợp lệ."""
    tho["thoi_tiet"].loc[:1, "time"] = "sai"
    with pytest.raises(LoiDuLieu, match="2 giá trị time|2 giá trị thoi_diem_utc"):
        lam_sach(tho["thoi_tiet"])


@pytest.mark.parametrize("so_moc", [12, 13])
def test_khoang_thieu(tho: dict[str, pd.DataFrame], so_moc: int) -> None:
    """Kiểm tra giới hạn nội suy khi thiếu liên tiếp 12 hoặc 13 mốc."""
    df = tho["phu_tai"].iloc[:24].copy()
    df.loc[2 : 1 + so_moc, "Solar"] = None
    assert len(lam_sach(df)) == (24 if so_moc == 12 else 24 - so_moc)


def test_thieu_bang(tho: dict[str, pd.DataFrame]) -> None:
    """Kiểm tra nhiệt độ tổng hợp khi một bang thiếu số liệu ở giờ cuối."""
    tho["thoi_tiet"] = tho["thoi_tiet"].iloc[:-1]
    assert BoGhepBang().ghep(**tho).iloc[-1].nhiet_do_c == 4


@pytest.mark.parametrize(("ngay", "so_gio"), [("2024-03-31", 23), ("2024-10-27", 25)])
def test_doi_gio(tho: dict[str, pd.DataFrame], ngay: str, so_gio: int) -> None:
    """Kiểm tra ngày đổi giờ có 23 hoặc 25 giờ với các mốc UTC duy nhất."""
    gio = pd.date_range(
        pd.Timestamp(ngay, tz="Europe/Berlin"), periods=so_gio, freq="h"
    ).tz_convert("UTC")
    tai = tho["phu_tai"].iloc[[0] * (4 * so_gio)].copy()
    tai["timestamp_utc"] = pd.date_range(gio[0], periods=len(tai), freq="15min")
    tiet = tho["thoi_tiet"].iloc[[0] * so_gio].copy()
    tiet["time"] = gio
    sach = BoGhepBang().ghep(tai, tiet, tho["ngay_le"])
    assert len(sach) == so_gio and sach.thoi_diem_utc.is_unique
    assert sach.thoi_diem_dia_phuong.dt.strftime("%Y-%m-%d").eq(ngay).all()


@pytest.mark.parametrize(
    ("moc", "do_dai"),
    [
        ("2020-03-29 00:45", 1),
        ("2026-03-28 00:00", 4),
        ("2026-10-29 18:15", 4),
    ],
)
def test_cum_tut_cuc_bo(tho: dict[str, pd.DataFrame], moc: str, do_dai: int) -> None:
    """Kiểm tra bộ làm sạch khôi phục các cụm phụ tải giảm bất thường ngắn hạn."""
    # Dựng đoạn có tối đa bốn mốc tụt liên tiếp bên trong cửa sổ chín điểm.
    df = tho["phu_tai"].iloc[:24].copy()
    df["timestamp_utc"] = pd.date_range(
        pd.Timestamp(moc, tz="UTC") - pd.Timedelta(hours=2), periods=len(df), freq="15min"
    )
    df["Load"] = 50000
    df.loc[8 : 7 + do_dai, "Load"] = 35000
    assert lam_sach(df).phu_tai_mw.eq(50000).all()
