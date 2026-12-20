"""Test cơ bản bằng CSV mẫu và JSON nhỏ, không tải dữ liệu qua mạng."""

from pathlib import Path
import sys

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from phu_tai_dien.cau_hinh import CauHinh
from phu_tai_dien.lop_co_so import LoiDuLieu, ThieuCotError
from phu_tai_dien.nap import NguonEnergyCharts, NguonOpenMeteo, nap_du_lieu

MAU = Path(__file__).parent / "du_lieu_mau"


def test_nap_du_lieu_phu_tai():
    """Đọc đúng số dòng và giá trị phụ tải từ CSV mẫu."""
    df = nap_du_lieu(MAU / "nap_phu_tai.csv")
    assert len(df) == 2
    assert df["Load"].tolist() == [50000.0, 51000.0]


def test_nap_du_lieu_thoi_tiet():
    """Đọc đúng nhiệt độ từ CSV thời tiết mẫu."""
    df = nap_du_lieu(MAU / "nap_thoi_tiet.csv")
    assert df["temperature_2m"].tolist() == [5.0, 7.0]


def test_nap_du_lieu_ngay_le():
    """Đọc đúng tên ngày lễ từ CSV mẫu."""
    df = nap_du_lieu(MAU / "nap_ngay_le.csv")
    assert df["ten_ngay_le"].tolist() == ["New Year's Day", "Christmas Day"]


def test_nap_du_lieu_bang_rong(tmp_path):
    """CSV chỉ có tiêu đề phải báo lỗi dữ liệu rỗng."""
    tep = tmp_path / "rong.csv"
    pd.read_csv(MAU / "nap_phu_tai.csv").iloc[:0].to_csv(tep, index=False)
    with pytest.raises(LoiDuLieu, match="rỗng"):
        nap_du_lieu(tep)


def test_nap_du_lieu_thieu_cot(tmp_path):
    """Thiếu cột Load phải báo đúng loại ngoại lệ."""
    tep = tmp_path / "thieu_cot.csv"
    df = pd.read_csv(MAU / "nap_phu_tai.csv").drop(columns="Load")
    df.to_csv(tep, index=False)
    with pytest.raises(ThieuCotError, match="Load"):
        nap_du_lieu(tep)


def test_nap_du_lieu_cot_toan_thieu(tmp_path):
    """Khâu nạp giữ nguyên giá trị thiếu để khâu làm sạch xử lý sau."""
    tep = tmp_path / "thieu_gia_tri.csv"
    df = pd.read_csv(MAU / "nap_phu_tai.csv")
    df["Load"] = float("nan")
    df.to_csv(tep, index=False)
    sau = nap_du_lieu(tep)
    assert len(sau) == 2
    assert sau["Load"].isna().all()


def test_chuyen_json_energy_charts_dung_du_lieu():
    """Mỗi chuỗi số liệu điện trở thành một cột trong bảng."""
    du_lieu = {
        "unix_seconds": [1577836800, 1577837700],
        "production_types": [
            {"name": "Load", "data": [50000.0, 51000.0]},
            {"name": "Solar", "data": [0.0, 1.0]},
        ],
    }
    df = NguonEnergyCharts.chuyen_json_sang_bang(du_lieu)
    assert list(df.columns) == ["timestamp_utc", "Load", "Solar"]
    assert df["Load"].tolist() == [50000.0, 51000.0]
    assert df["timestamp_utc"].iloc[0] == "2020-01-01T00:00:00+0000"


def test_chuyen_json_energy_charts_lech_so_dong():
    """Số giá trị không khớp số mốc thời gian phải báo lỗi."""
    du_lieu = {
        "unix_seconds": [1577836800, 1577837700],
        "production_types": [{"name": "Load", "data": [50000.0]}],
    }
    with pytest.raises(LoiDuLieu, match="lệch số dòng"):
        NguonEnergyCharts.chuyen_json_sang_bang(du_lieu)


def test_chuyen_json_open_meteo_ghep_hai_bang():
    """Thời tiết của mỗi bang được thêm mã bang và ghép thành bảng dài."""
    du_lieu = [
        {"hourly": {"time": ["2020-01-01T00:00"], "temperature_2m": [5.0]}},
        {"hourly": {"time": ["2020-01-01T00:00"], "temperature_2m": [-1.0]}},
    ]
    df = NguonOpenMeteo.chuyen_json_sang_bang(
        du_lieu, ["NW", "BY"], cot_bat_buoc=["time", "temperature_2m"]
    )
    assert df["bang"].tolist() == ["NW", "BY"]
    assert df["temperature_2m"].tolist() == [5.0, -1.0]


@pytest.mark.parametrize(
    ("mui_gio", "ngay", "loi"),
    [
        ("UTC", "2020-01-01", ""),
        ("Europe/Berlin", "2020-01-01", ""),
        ("Europe/Berlin", "2024-03-31", ""),
        ("Europe/Berlin", "2024-10-27", ""),
        ("UTC", "2020-01-01", "thieu"),
        ("Europe/Berlin", "2020-01-01", "thieu"),
        ("Europe/Berlin", "2020-01-01", "trung"),
        ("Europe/Berlin", "2020-01-01", "sai_nhip"),
    ],
)
def test_tai_ve_kiem_tra_cache(tmp_path, monkeypatch, mui_gio, ngay, loi):
    """Cache UTC/Berlin hợp lệ được giữ nguyên; thiếu, trùng, sai nhịp phải báo lỗi."""
    ch = CauHinh()
    ch.ngay_bat_dau = ch.ngay_ket_thuc = pd.Timestamp(ngay).date()
    dau = pd.Timestamp(ngay, tz=mui_gio)
    cuoi = (pd.Timestamp(ngay) + pd.Timedelta(days=1)).tz_localize(mui_gio)
    moc = pd.date_range(dau, cuoi, freq="15min", inclusive="left").tz_convert("UTC")
    df = pd.DataFrame({"timestamp_utc": moc})
    for cot in NguonEnergyCharts.COT_BAT_BUOC[1:]:
        df[cot] = 50000.0
    if loi == "thieu":
        df = df.iloc[:-4]
    elif loi == "trung":
        df = pd.concat([df, df.iloc[[1]]], ignore_index=True)
    elif loi == "sai_nhip":
        df.loc[1, "timestamp_utc"] += pd.Timedelta(minutes=1)
    tep = tmp_path / f"energy_charts_de_{ch.ngay_bat_dau.year}.csv"
    df.to_csv(tep, index=False)
    truoc = tep.read_bytes()
    monkeypatch.setattr(
        "requests.sessions.Session.request", lambda *a, **k: pytest.fail("Không được gọi API")
    )
    nguon = NguonEnergyCharts(tmp_path, ch)
    if loi:
        with pytest.raises(LoiDuLieu, match="Cache không hợp lệ"):
            nguon.tai_ve()
    else:
        assert nguon.tai_ve() == [tep]
    assert tep.read_bytes() == truoc
