import pandas as pd
import pytest
import requests

from phu_tai_dien import nap_du_lieu
from phu_tai_dien.lop_co_so import LoiDuLieu, ThieuCotError
from phu_tai_dien.nap import NguonEnergyCharts, NguonOpenMeteo, NguonNgayLe
from datetime import date


def test_doc_offline(tmp_path, tho):
    tep = tmp_path / "tai.csv"
    tho["phu_tai"].to_csv(tep, index=False)
    truoc = tep.stat().st_mtime_ns
    pd.testing.assert_frame_equal(nap_du_lieu(tep), tho["phu_tai"])
    assert tep.stat().st_mtime_ns == truoc
    tho["phu_tai"].drop(columns="Load").to_csv(tep, index=False)
    with pytest.raises(ThieuCotError, match="Load"):
        nap_du_lieu(tep)
    with pytest.raises(LoiDuLieu, match="thieu.csv"):
        nap_du_lieu(tmp_path / "thieu.csv")


def test_16_vung(tmp_path):
    nguon = NguonOpenMeteo(tmp_path / "tiet.csv")
    mau = [{"hourly": {"time": ["2024-01-01T00:00"], "temperature_2m": [i]}} for i in range(16)]
    bang = nguon.chuyen_json(mau, nguon.ma_vung, ["temperature_2m"])
    assert bang.bang.tolist() == nguon.ma_vung
    assert bang.temperature_2m.tolist() == list(range(16))


@pytest.mark.parametrize("thanh_cong", [True, False])
def test_thu_lai(monkeypatch, tmp_path, thanh_cong):
    nguon = NguonEnergyCharts(tmp_path / "tai.csv")
    so_lan = []
    class PhanHoi:
        def raise_for_status(self):
            if not thanh_cong or len(so_lan) < 2:
                raise requests.HTTPError("500")
        def json(self):
            return {"unix_seconds": list(range(1704063600, 1704150000, 900)), "production_types": [
                {"name": c, "data": [20] * 96} for c in nguon.COT_BAT_BUOC[1:]]}
    def get(*args, **kwargs):
        so_lan.append(1)
        return PhanHoi()
    monkeypatch.setattr("requests.get", get)
    monkeypatch.setattr("time.sleep", lambda _: None)
    ngay = date(2024, 1, 1)
    if thanh_cong:
        nguon.tai_ve(ngay, ngay)
        assert len(nguon.nap()) == 96 and len(so_lan) == 2
    else:
        with pytest.raises(LoiDuLieu, match="5 lần"):
            nguon.tai_ve(ngay, ngay)
        assert len(so_lan) == 5 and not nguon.duong_dan.exists()


def test_sinh_lich(tmp_path):
    nguon = NguonNgayLe(tmp_path / "lich.csv")
    nguon.tai_ve(date(2024, 1, 1), date(2024, 12, 31))
    assert len(nguon.nap()) == 9
    assert "German Unity Day" in nguon.doc().ten_ngay_le.values
