"""Kiểm thử bộ nạp bằng mẫu nhỏ, chặn mạng và không đọc data/ thật."""

import copy
import json
import shutil
import socket
from datetime import date, datetime, timedelta, timezone, tzinfo
from email.utils import format_datetime
from pathlib import Path
from typing import Never
from unittest.mock import Mock, call

import pandas as pd
import pytest
import requests
import yaml

from phu_tai_dien import nap
from phu_tai_dien.cau_hinh import CauHinh
from phu_tai_dien.lop_co_so import LoiDuLieu, NguonDuLieu, ThieuCotError

VUNG = (
    "NW",
    "BY",
    "BW",
    "NI",
    "HE",
    "RP",
    "SN",
    "BE",
    "SH",
    "BB",
    "ST",
    "TH",
    "HH",
    "MV",
    "SL",
    "HB",
)
BIEN = (
    "temperature_2m",
    "apparent_temperature",
    "relative_humidity_2m",
    "precipitation",
    "cloud_cover",
    "shortwave_radiation",
    "sunshine_duration",
    "is_day",
    "wind_speed_10m",
    "wind_speed_100m",
)
CAC_NGUON = [nap.NguonEnergyCharts, nap.NguonOpenMeteo]
CAC_CSV = [
    ("nap_phu_tai.csv", nap.NguonEnergyCharts, "Load", [50000.0, 51000.0]),
    ("nap_thoi_tiet.csv", nap.NguonOpenMeteo, "temperature_2m", [5.0, 7.0]),
    ("nap_ngay_le.csv", nap.NguonNgayLe, "ten_ngay_le", ["New Year's Day", "Christmas Day"]),
]


@pytest.fixture(autouse=True)
def chan_tac_dong_ngoai(monkeypatch: pytest.MonkeyPatch) -> Mock:
    """Mọi mạng thật/đọc data thật đều làm test thất bại; không ngủ thật."""

    def cam_mang(*_args: object, **_kwargs: object) -> Never:
        """Đánh dấu kiểm thử thất bại nếu có yêu cầu mạng thật."""
        pytest.fail("Bộ test nạp dữ liệu không được gọi mạng thật")

    thu_muc_data = Path(__file__).resolve().parents[1] / "data"
    doc_csv = pd.read_csv

    def doc_khong_dung_data(tep: str | Path, *args: object, **kwargs: object) -> pd.DataFrame:
        """Chặn việc đọc CSV trong thư mục dữ liệu thật của đồ án."""
        if isinstance(tep, (str, Path)) and Path(tep).resolve().is_relative_to(thu_muc_data):
            pytest.fail("Bộ test không được đọc dữ liệu thật trong data/")
        return doc_csv(tep, *args, **kwargs)

    monkeypatch.setattr(requests.Session, "request", cam_mang)
    monkeypatch.setattr(socket, "create_connection", cam_mang)
    monkeypatch.setattr(socket.socket, "connect", cam_mang)
    monkeypatch.setattr(pd, "read_csv", doc_khong_dung_data)
    nghi = Mock()
    monkeypatch.setattr(nap.time, "sleep", nghi)
    return nghi


@pytest.fixture
def cau_hinh(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> CauHinh:
    """Cấu hình độc lập với YAML của dự án, mọi đường dẫn đều vào tmp_path."""
    du_lieu = {
        "nhom": {"so_nhom": "99", "thanh_vien": ["10000001", "10000002", "10000003"]},
        "thoi_gian": {"bat_dau": "2024-01-01", "ket_thuc": "2024-01-01"},
        "ngau_nhien": {"seed": 42},
        "duong_dan": {"raw": "raw", "external": "external"},
        "vung": [
            {"ma": ma, "vi_do": 50 + i / 100, "kinh_do": 10 + i / 100, "dan_so_trieu": 1}
            for i, ma in enumerate(VUNG)
        ],
        "goi_api": {
            "so_lan_thu_lai": 5,
            "nghi_giua_cac_lan_goi_giay": 3,
            "thoi_gian_cho_giay": 180,
            "cho_429_ban_dau_giay": 60,
        },
        "nguon": {
            "phu_tai": {
                "url": "https://energy.invalid/public_power",
                "tham_so": {"country": "de"},
                "cot_thoi_gian": "timestamp_utc",
                "tep_raw": "energy_charts_de_{nam}.csv",
            },
            "thoi_tiet": {
                "url": "https://weather.invalid/archive",
                "bien": list(BIEN),
                "cot_thoi_gian": "time",
                "cot_vung": "bang",
                "mui_gio_yeu_cau": "UTC",
                "tep_raw": "open_meteo_de_{nam}.csv",
            },
            "ngay_le": {
                "quoc_gia": "DE",
                "ngon_ngu": "en_US",
                "cot_ngay": "ngay",
                "cot_ten": "ten_ngay_le",
                "tep": "ngay_le_de.csv",
            },
        },
    }
    tep = tmp_path / "cau_hinh.yaml"
    tep.write_text(yaml.safe_dump(du_lieu), encoding="utf-8")
    monkeypatch.setattr(CauHinh, "THU_MUC_GOC", tmp_path)
    return CauHinh(tep)


def _json_phu_tai(bat_dau: str | date, ket_thuc: str | date) -> dict:
    """Tạo dữ liệu JSON phụ tải mẫu cho khoảng ngày yêu cầu."""
    moc = pd.date_range(
        bat_dau,
        pd.Timestamp(ket_thuc) + pd.Timedelta(days=1),
        freq="15min",
        inclusive="left",
        tz="UTC",
    )
    cot = {
        "Load": 50000.0,
        "Residual load": -20.0,
        "Solar": 0.0,
        "Wind onshore": 1000.0,
        "Wind offshore": 500.0,
        "Renewable share of load": 110.0,
    }
    return {
        "unix_seconds": [int(t.timestamp()) for t in moc],
        "production_types": [{"name": c, "data": [v] * len(moc)} for c, v in cot.items()],
    }


def _json_thoi_tiet(bat_dau: str | date, ket_thuc: str | date) -> list[dict]:
    """Tạo phản hồi thời tiết mẫu theo vùng cho khoảng ngày yêu cầu."""
    moc = (
        pd.date_range(
            bat_dau, pd.Timestamp(ket_thuc) + pd.Timedelta(days=1), freq="h", inclusive="left"
        )
        .strftime("%Y-%m-%dT%H:%M")
        .tolist()
    )
    return [
        {
            "hourly": {
                "time": moc.copy(),
                **{c: [float(i + 5) if c == "temperature_2m" else 0.0] * len(moc) for c in BIEN},
            }
        }
        for i in range(16)
    ]


def _phan_hoi(
    ma: int, du_lieu: dict | list | None = None, retry_after: str | None = None
) -> requests.Response:
    """Tạo phản hồi HTTP giả với mã trạng thái, dữ liệu JSON và Retry-After tùy chọn."""
    r = requests.Response()
    r.status_code = ma
    r._content = json.dumps({} if du_lieu is None else du_lieu).encode("utf-8")
    if retry_after is not None:
        r.headers["Retry-After"] = retry_after
    return r


@pytest.fixture
def http_gia(cau_hinh: CauHinh, monkeypatch: pytest.MonkeyPatch) -> Mock:
    """Giả lập ở ranh giới HTTP, vẫn chạy thật phần chuyển đổi/kiểm tra/ghi CSV."""

    def tra_loi(url: str, *, params: dict[str, str], timeout: float) -> requests.Response:
        """Trả về dữ liệu mẫu theo địa chỉ API và khoảng ngày trong yêu cầu."""
        assert timeout == cau_hinh.lay("goi_api.thoi_gian_cho_giay")
        if url == cau_hinh.lay("nguon.phu_tai.url"):
            du_lieu = _json_phu_tai(params["start"][:10], params["end"][:10])
        else:
            assert url == cau_hinh.lay("nguon.thoi_tiet.url")
            du_lieu = _json_thoi_tiet(params["start_date"], params["end_date"])
        return _phan_hoi(200, du_lieu)

    goi_gia = Mock(side_effect=tra_loi)
    monkeypatch.setattr(requests.Session, "get", goi_gia)
    return goi_gia


@pytest.mark.parametrize("ten,lop,cot,mong_doi", CAC_CSV)
def test_nap_du_lieu_doc_dung_ba_nguon(
    thu_muc_mau: Path, ten: str, lop: type[NguonDuLieu], cot: str, mong_doi: list[float] | list[str]
) -> None:
    """Kiểm tra việc nhận diện và đọc đúng từng nguồn trong ba nguồn dữ liệu."""
    df = nap.nap_du_lieu(thu_muc_mau / ten)
    assert len(df) == 2
    assert df[cot].tolist() == mong_doi
    assert set(lop.COT_BAT_BUOC) <= set(df.columns)


def test_nap_du_lieu_khong_phu_thuoc_ten_tep(thu_muc_mau: Path, tmp_path: Path) -> None:
    """Kiểm tra việc đổi tên tệp không ảnh hưởng đến nhận diện nguồn."""
    tep = tmp_path / "open_meteo_nhung_la_phu_tai.csv"
    tep.write_bytes((thu_muc_mau / "nap_phu_tai.csv").read_bytes())
    assert nap.nap_du_lieu(tep)["Load"].tolist() == [50000.0, 51000.0]


@pytest.mark.parametrize("loai", ["khong_ton_tai", "rong", "chi_tieu_de", "thieu_cot", "la"])
def test_nap_du_lieu_bao_loi_dau_vao(thu_muc_mau: Path, tmp_path: Path, loai: str) -> None:
    """Kiểm tra lỗi khi đường dẫn hoặc nội dung đầu vào không hợp lệ."""
    tep = tmp_path / "mau.csv"
    if loai == "rong":
        tep.touch()
    elif loai == "chi_tieu_de":
        tep.write_text((thu_muc_mau / "nap_phu_tai.csv").read_text().splitlines()[0] + "\n")
    elif loai == "thieu_cot":
        pd.read_csv(thu_muc_mau / "nap_phu_tai.csv").drop(columns="Load").to_csv(tep, index=False)
    elif loai == "la":
        tep.write_text("cot_la\n1\n")
    ngoai_le = ThieuCotError if loai == "thieu_cot" else LoiDuLieu
    with pytest.raises(ngoai_le) as loi:
        nap.nap_du_lieu(tep)
    assert str(tep) in str(loi.value)


def test_nap_du_lieu_tu_choi_thu_muc_tron_nguon(thu_muc_mau: Path, tmp_path: Path) -> None:
    """Kiểm tra bộ nạp từ chối thư mục chứa nhiều loại nguồn."""
    for ten, *_ in CAC_CSV:
        shutil.copyfile(thu_muc_mau / ten, tmp_path / ten)
    with pytest.raises(LoiDuLieu, match="nhiều loại nguồn"):
        nap.nap_du_lieu(tmp_path)


@pytest.mark.parametrize("ten,lop,cot,mong_doi", CAC_CSV)
def test_doc_khong_ghi_tep_va_nap_cap_nhat_so_dong(
    thu_muc_mau: Path,
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    ten: str,
    lop: type[NguonDuLieu],
    cot: str,
    mong_doi: list[float] | list[str],
) -> None:
    """Kiểm tra thao tác đọc không ghi tệp và thao tác nạp cập nhật số dòng."""
    tep = tmp_path / ten
    tep.write_bytes((thu_muc_mau / ten).read_bytes())
    truoc = {p.name: p.read_bytes() for p in tmp_path.iterdir()}
    monkeypatch.setattr(pd.DataFrame, "to_csv", Mock(side_effect=AssertionError("Không ghi")))
    nguon = lop(tep)
    assert len(nguon) == 0
    assert nguon.doc()[cot].tolist() == mong_doi
    assert len(nguon) == 0
    pd.testing.assert_frame_equal(nguon.nap(), nap.nap_du_lieu(tep))
    assert len(nguon) == 2
    assert repr(nguon) == f"{lop.__name__}({str(tep)!r})"
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir()} == truoc


def test_nap_du_lieu_giu_nguyen_thieu_am_va_ty_le_tren_100(
    thu_muc_mau: Path, tmp_path: Path
) -> None:
    """Kiểm tra bộ nạp giữ nguyên giá trị thiếu, số âm và tỷ lệ trên 100%."""
    df = pd.read_csv(thu_muc_mau / "nap_phu_tai.csv")
    df["Load"] = float("nan")
    tep = tmp_path / "mau.csv"
    df.to_csv(tep, index=False)
    sau = nap.nap_du_lieu(tep)
    assert len(sau) == 2 and sau["Load"].isna().all()
    assert sau["Residual load"].iloc[0] == -20.0
    assert sau["Renewable share of load"].iloc[0] == 110.0


def test_energy_json_dung_utc_giu_cot_va_bo_deprecated() -> None:
    """Kiểm tra chuyển đổi sang UTC và giữ các cột còn hiệu lực của Energy-Charts."""
    du_lieu = _json_phu_tai("2024-01-01", "2024-01-01")
    du_lieu["production_types"].extend(
        [
            {"name": "deprecated", "data": [0] * 96},
            {"name": "Nuclear", "data": [None] * 96},
        ]
    )
    truoc = copy.deepcopy(du_lieu)
    df = nap.NguonEnergyCharts.chuyen_json_sang_bang(du_lieu)
    assert len(df) == 96 and "deprecated" not in df.columns
    assert df["timestamp_utc"].iloc[0] == "2024-01-01T00:00:00+0000"
    assert df["timestamp_utc"].iloc[-1] == "2024-01-01T23:45:00+0000"
    assert df["Load"].eq(50000).all() and df["Nuclear"].isna().all()
    assert du_lieu == truoc


@pytest.mark.parametrize("loai", ["thieu_khoa", "rong", "thoi_gian_thieu", "lech", "trung"])
def test_energy_json_bao_loi_cau_truc(loai: str) -> None:
    """Kiểm tra bộ chuyển đổi từ chối cấu trúc JSON phụ tải không hợp lệ."""
    du_lieu = _json_phu_tai("2024-01-01", "2024-01-01")
    if loai == "thieu_khoa":
        del du_lieu["production_types"]
    elif loai == "rong":
        du_lieu["unix_seconds"] = []
    elif loai == "thoi_gian_thieu":
        du_lieu["unix_seconds"] = [None] * 96
    elif loai == "lech":
        du_lieu["production_types"][0]["data"].pop()
    else:
        du_lieu["production_types"].append(copy.deepcopy(du_lieu["production_types"][0]))
    with pytest.raises(LoiDuLieu):
        nap.NguonEnergyCharts.chuyen_json_sang_bang(du_lieu)


def test_thoi_tiet_json_ghep_dung_16_bang() -> None:
    """Kiểm tra dữ liệu thời tiết của 16 bang được ghép đúng."""
    du_lieu = _json_thoi_tiet("2024-01-01", "2024-01-01")
    truoc = copy.deepcopy(du_lieu)
    df = nap.NguonOpenMeteo.chuyen_json_sang_bang(du_lieu, VUNG)
    assert len(df) == 384 and list(df["bang"].unique()) == list(VUNG)
    assert df.groupby("bang").size().eq(24).all()
    assert df["temperature_2m"].iloc[0] == 5.0
    assert df["temperature_2m"].iloc[-1] == 20.0
    assert df["time"].iloc[0] == "2024-01-01T00:00"
    assert set(BIEN) <= set(df.columns) and du_lieu == truoc


def test_thoi_tiet_ma_vung_theo_thu_tu_cau_hinh(cau_hinh: CauHinh) -> None:
    """Kiểm tra mã vùng được gán theo thứ tự vùng trong cấu hình."""
    cau_hinh.vung.reverse()
    assert nap.NguonOpenMeteo(cau_hinh).ma_vung == tuple(reversed(VUNG))


@pytest.mark.parametrize("loai", ["thieu_vung", "thieu_bien", "lech", "trung_ma"])
def test_thoi_tiet_json_bao_loi_tung_vung(loai: str) -> None:
    """Kiểm tra lỗi dữ liệu thời tiết trong từng vùng được phát hiện."""
    du_lieu = _json_thoi_tiet("2024-01-01", "2024-01-01")
    ma = list(VUNG)
    if loai == "thieu_vung":
        du_lieu.pop()
    elif loai == "thieu_bien":
        del du_lieu[2]["hourly"]["precipitation"]
    elif loai == "lech":
        du_lieu[2]["hourly"]["temperature_2m"].pop()
    else:
        ma[-1] = ma[0]
    with pytest.raises(LoiDuLieu):
        nap.NguonOpenMeteo.chuyen_json_sang_bang(du_lieu, ma)


@pytest.mark.parametrize("lop", CAC_NGUON)
@pytest.mark.parametrize(
    "bd,kt,khoang,so_ngay",
    [
        (
            date(2023, 12, 31),
            date(2024, 1, 2),
            [("2023-12-31", "2023-12-31"), ("2024-01-01", "2024-01-02")],
            3,
        ),
        (date(2024, 2, 28), date(2024, 3, 1), [("2024-02-28", "2024-03-01")], 3),
        (date(2026, 11, 29), date(2026, 11, 30), [("2026-11-29", "2026-11-30")], 2),
    ],
)
def test_tai_ve_dung_ranh_gioi_nam_va_nam_nhuan(
    cau_hinh: CauHinh,
    http_gia: Mock,
    lop: type[nap.NguonEnergyCharts] | type[nap.NguonOpenMeteo],
    bd: date,
    kt: date,
    khoang: list[tuple[str, str]],
    so_ngay: int,
) -> None:
    """Kiểm tra các mốc tải dữ liệu ở ranh giới năm và trong năm nhuận."""
    cau_hinh.ngay_bat_dau, cau_hinh.ngay_ket_thuc = bd, kt
    nguon = lop(cau_hinh)
    tep = nguon.tai_ve()
    thuc_te = []
    for lan in http_gia.call_args_list:
        p = lan.kwargs["params"]
        assert lan.kwargs["timeout"] == 180
        if lop is nap.NguonEnergyCharts:
            thuc_te.append((p["start"][:10], p["end"][:10]))
            assert p["country"] == "de" and p["end"].endswith("T23:59Z")
        else:
            thuc_te.append((p["start_date"], p["end_date"]))
            assert p["timezone"] == "UTC" and p["hourly"].split(",") == list(BIEN)
            assert len(p["latitude"].split(",")) == len(p["longitude"].split(",")) == 16
    assert thuc_te == khoang and len(tep) == len(khoang)
    assert len(nguon.nap()) == so_ngay * (96 if lop is nap.NguonEnergyCharts else 384)


@pytest.mark.parametrize("lop", CAC_NGUON)
def test_tai_ve_khong_luu_khi_thieu_moc_gio(
    cau_hinh: CauHinh, http_gia: Mock, lop: type[nap.NguonEnergyCharts] | type[nap.NguonOpenMeteo]
) -> None:
    """Kiểm tra dữ liệu tải về thiếu mốc thời gian không được lưu."""
    if lop is nap.NguonEnergyCharts:
        du_lieu = _json_phu_tai("2024-01-01", "2024-01-01")
        du_lieu["unix_seconds"].pop()
        for cot in du_lieu["production_types"]:
            cot["data"].pop()
    else:
        du_lieu = _json_thoi_tiet("2024-01-01", "2024-01-01")
        for cot in du_lieu[0]["hourly"].values():
            cot.pop()
    http_gia.side_effect = [_phan_hoi(200, du_lieu)]
    with pytest.raises(LoiDuLieu):
        lop(cau_hinh).tai_ve()
    assert not list(cau_hinh.duong_dan("raw").glob("*.csv"))


@pytest.mark.parametrize("lop", CAC_NGUON)
def test_tai_ve_dung_cache_khong_goi_api(
    cau_hinh: CauHinh, http_gia: Mock, lop: type[nap.NguonEnergyCharts] | type[nap.NguonOpenMeteo]
) -> None:
    """Kiểm tra bộ nạp dùng bộ nhớ đệm hợp lệ mà không gọi API."""
    nguon = lop(cau_hinh)
    tep = nguon.tai_ve()
    truoc = {p: p.read_bytes() for p in tep}
    http_gia.reset_mock()
    http_gia.side_effect = AssertionError("Cache hợp lệ không được gọi mạng")
    assert nguon.tai_ve() == tep
    http_gia.assert_not_called()
    assert {p: p.read_bytes() for p in tep} == truoc


@pytest.mark.parametrize("lop", CAC_NGUON)
@pytest.mark.parametrize("loai", ["rong", "thieu_moc"])
def test_tai_ve_cache_hong_duoc_giu_nguyen(
    cau_hinh: CauHinh,
    http_gia: Mock,
    lop: type[nap.NguonEnergyCharts] | type[nap.NguonOpenMeteo],
    loai: str,
) -> None:
    """Kiểm tra tệp bộ nhớ đệm bị lỗi vẫn được giữ nguyên."""
    if loai == "thieu_moc":
        tep = lop(cau_hinh).tai_ve()[0]
        pd.read_csv(tep).iloc[:-1].to_csv(tep, index=False)
    else:
        khoa = "phu_tai" if lop is nap.NguonEnergyCharts else "thoi_tiet"
        tep = cau_hinh.duong_dan("raw") / cau_hinh.lay(f"nguon.{khoa}.tep_raw").format(nam=2024)
        tep.parent.mkdir()
        tep.touch()
    truoc = tep.read_bytes()
    http_gia.reset_mock()
    with pytest.raises(LoiDuLieu, match="Cache không hợp lệ"):
        lop(cau_hinh).tai_ve()
    assert tep.read_bytes() == truoc
    http_gia.assert_not_called()


def test_http_500_thu_lai_roi_thanh_cong(
    cau_hinh: CauHinh, http_gia: Mock, chan_tac_dong_ngoai: Mock
) -> None:
    """Kiểm tra yêu cầu thành công khi thử lại sau lỗi HTTP 500."""
    http_gia.side_effect = [
        _phan_hoi(500),
        _phan_hoi(200, _json_phu_tai("2024-01-01", "2024-01-01")),
    ]
    assert len(nap.NguonEnergyCharts(cau_hinh).tai_ve()) == 1
    assert http_gia.call_count == 2
    chan_tac_dong_ngoai.assert_called_once_with(3)


def test_http_500_dung_sau_nam_lan(
    cau_hinh: CauHinh, http_gia: Mock, chan_tac_dong_ngoai: Mock
) -> None:
    """Kiểm tra bộ tải dừng sau năm lần gặp lỗi HTTP 500 liên tiếp."""
    http_gia.side_effect = None
    http_gia.return_value = _phan_hoi(500)
    with pytest.raises(LoiDuLieu, match="sau 5 lần"):
        nap.NguonEnergyCharts(cau_hinh).tai_ve()
    assert http_gia.call_count == 5
    assert chan_tac_dong_ngoai.call_args_list == [call(3)] * 4
    assert not list(cau_hinh.duong_dan("raw").glob("*.csv"))


@pytest.mark.parametrize("loai", ["timeout", "json_hong", "json_rong"])
def test_http_loi_tam_thoi_phuc_hoi(cau_hinh: CauHinh, http_gia: Mock, loai: str) -> None:
    """Kiểm tra bộ tải phục hồi sau lỗi kết nối tạm thời."""
    hong = requests.Timeout("Hết thời gian chờ") if loai == "timeout" else _phan_hoi(200)
    if loai == "json_hong":
        hong._content = b"{invalid-json"
    http_gia.side_effect = [hong, _phan_hoi(200, _json_phu_tai("2024-01-01", "2024-01-01"))]
    assert len(nap.NguonEnergyCharts(cau_hinh).tai_ve()) == 1
    assert http_gia.call_count == 2


@pytest.mark.parametrize("ma", [400, 401, 403, 404])
def test_http_4xx_khong_thu_lai(
    cau_hinh: CauHinh, http_gia: Mock, chan_tac_dong_ngoai: Mock, ma: int
) -> None:
    """Kiểm tra bộ tải dừng ngay với các mã lỗi yêu cầu được thử nghiệm."""
    http_gia.side_effect = [_phan_hoi(ma)]
    with pytest.raises(LoiDuLieu, match=f"HTTP {ma}"):
        nap.NguonEnergyCharts(cau_hinh).tai_ve()
    assert http_gia.call_count == 1
    chan_tac_dong_ngoai.assert_not_called()


@pytest.mark.parametrize("tieu_de,giay", [("4", 5), ("14", 15), ("635", 636), ("0", 1)])
def test_http_429_retry_after_giay(
    cau_hinh: CauHinh, http_gia: Mock, chan_tac_dong_ngoai: Mock, tieu_de: str, giay: int
) -> None:
    """Kiểm tra thời gian chờ sau lỗi 429 khi Retry-After được tính bằng giây."""
    http_gia.side_effect = [
        _phan_hoi(429, retry_after=tieu_de),
        _phan_hoi(200, _json_phu_tai("2024-01-01", "2024-01-01")),
    ]
    assert len(nap.NguonEnergyCharts(cau_hinh).tai_ve()) == 1
    assert http_gia.call_count == 2
    chan_tac_dong_ngoai.assert_called_once_with(giay)


def test_http_429_retry_after_ngay_http(
    cau_hinh: CauHinh, http_gia: Mock, monkeypatch: pytest.MonkeyPatch, chan_tac_dong_ngoai: Mock
) -> None:
    """Kiểm tra thời gian chờ sau lỗi 429 khi Retry-After là ngày giờ HTTP."""
    hien_tai = datetime(2024, 1, 1, tzinfo=timezone.utc)

    class DongHoCoDinh(datetime):
        """Mo phong dong ho co thoi diem hien tai co dinh.

        Tham so:
            Khong co tham so rieng, dung cac tham so cua datetime.

        Tra ve:
            Doi tuong DongHoCoDinh.

        Ngoai le:
            ValueError: khi ngay gio nam ngoai pham vi hop le.
        """

        @classmethod
        def now(cls, tz: tzinfo | None = None) -> datetime:
            """Tra ve thoi diem co dinh de tinh khoang cho trong kiem thu.

            Tham so:
                tz: mui gio dung de bieu dien thoi diem mau.

            Tra ve:
                Thoi diem da dat truoc trong kiem thu.

            Ngoai le:
                Khong co.
            """
            return cls.fromtimestamp(hien_tai.timestamp(), tz)

    monkeypatch.setattr(nap, "datetime", DongHoCoDinh)
    tieu_de = format_datetime(hien_tai + timedelta(seconds=19), usegmt=True)
    http_gia.side_effect = [
        _phan_hoi(429, retry_after=tieu_de),
        _phan_hoi(200, _json_phu_tai("2024-01-01", "2024-01-01")),
    ]
    nap.NguonEnergyCharts(cau_hinh).tai_ve()
    chan_tac_dong_ngoai.assert_called_once_with(20)


@pytest.mark.parametrize("tieu_de", [None, "sai", "-1", "nan", "inf"])
def test_http_429_header_sai_dung_backoff(
    cau_hinh: CauHinh, http_gia: Mock, chan_tac_dong_ngoai: Mock, tieu_de: str | None
) -> None:
    """Kiểm tra thời gian chờ tăng dần khi Retry-After không hợp lệ."""
    http_gia.side_effect = [
        _phan_hoi(429, retry_after=tieu_de),
        _phan_hoi(429, retry_after=tieu_de),
        _phan_hoi(200, _json_phu_tai("2024-01-01", "2024-01-01")),
    ]
    nap.NguonEnergyCharts(cau_hinh).tai_ve()
    assert http_gia.call_count == 3
    assert chan_tac_dong_ngoai.call_args_list == [call(60), call(120)]


def test_ngay_le_sinh_dung_ngon_ngu_va_doc_lai(
    cau_hinh: CauHinh, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Kiểm tra ngôn ngữ của lịch ngày lễ và khả năng đọc lại tệp đã tạo."""
    sinh_lich = Mock(wraps=nap.holidays.country_holidays)
    monkeypatch.setattr(nap.holidays, "country_holidays", sinh_lich)
    nguon = nap.NguonNgayLe(cau_hinh.duong_dan("external"), cau_hinh)
    tep = nguon.tai_ve()
    assert tep == cau_hinh.duong_dan("external") / "ngay_le_de.csv"
    sinh_lich.assert_called_once_with("DE", years=range(2024, 2025), language="en_US")
    df = nguon.nap()
    assert len(df) == 9 and not df["ngay"].duplicated().any()
    assert df.loc[df["ngay"] == "2024-01-01", "ten_ngay_le"].item() == "New Year's Day"


def test_ghi_that_bai_khong_lam_hong_tep_dich(
    thu_muc_mau: Path, cau_hinh: CauHinh, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Kiểm tra lỗi ghi dữ liệu không làm thay đổi tệp đích."""
    tep = tmp_path / "ngay_le.csv"
    tep.write_bytes((thu_muc_mau / "nap_ngay_le.csv").read_bytes())
    truoc = {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()}
    monkeypatch.setattr(pd.DataFrame, "to_csv", Mock(side_effect=OSError("Hết chỗ trống")))
    with pytest.raises(LoiDuLieu, match="Không ghi được"):
        nap.NguonNgayLe(tep, cau_hinh).tai_ve()
    assert {p.name: p.read_bytes() for p in tmp_path.iterdir() if p.is_file()} == truoc
