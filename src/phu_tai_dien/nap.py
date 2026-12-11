"""Đọc CSV ngoại tuyến và tải từng nguồn vào bộ nhớ đệm theo năm."""

import logging
import time
from datetime import date, timedelta
from pathlib import Path
from tempfile import NamedTemporaryFile

import pandas as pd
import requests

from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieu, NguonDuLieu

LOG = logging.getLogger(__name__)


def ghi_csv(bang, tep):
    """Chỉ thay tệp đích khi đã ghi xong toàn bộ CSV."""
    tep = Path(tep)
    tep.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile(dir=tep.parent, delete=False, mode="w", encoding="utf-8", newline="") as tam:
        try:
            bang.to_csv(tam, index=False)
            tam.close()
            Path(tam.name).replace(tep)
        finally:
            Path(tam.name).unlink(missing_ok=True)


class _NguonCSV(NguonDuLieu):
    def __init__(self, duong_dan, cau_hinh=None):
        super().__init__(duong_dan)
        self.cau_hinh = cau_hinh or CauHinh()

    def doc(self):
        return pd.read_csv(self.duong_dan)

    def _goi(self, url, tham_so, chuyen):
        quy_tac = self.cau_hinh.lay("goi_api")
        for lan in range(1, quy_tac["so_lan_thu_lai"] + 1):
            try:
                phan_hoi = requests.get(url, params=tham_so, timeout=quy_tac["thoi_gian_cho_giay"])
                phan_hoi.raise_for_status()
                return chuyen(phan_hoi.json())
            except (requests.RequestException, ValueError, KeyError, TypeError, LoiDuLieu) as loi:
                if lan == quy_tac["so_lan_thu_lai"]:
                    raise LoiDuLieu(f"{url}: thất bại sau {lan} lần: {loi}") from loi
                LOG.warning("%s: lần %d thất bại (%s)", url, lan, loi)
                time.sleep(quy_tac["nghi_giua_cac_lan_goi_giay"])


class NguonEnergyCharts(_NguonCSV):
    COT_BAT_BUOC = ("timestamp_utc", "Load", "Residual load", "Solar", "Wind onshore",
                    "Wind offshore", "Renewable share of load")

    def tai_ve(self, dau, cuoi):
        cau_hinh = self.cau_hinh.lay("nguon.phu_tai")
        mui = self.cau_hinh.lay("thoi_gian.mui_gio_hien_thi")
        tu = pd.Timestamp(dau, tz=mui)
        den = pd.Timestamp(cuoi + timedelta(days=1), tz=mui)
        def chuyen(json):
            moc = pd.to_datetime(json["unix_seconds"], unit="s", utc=True)
            bang = pd.DataFrame({x["name"]: x["data"] for x in json["production_types"]}, index=moc)
            bang = bang.loc[(bang.index >= tu) & (bang.index < den)].rename_axis("timestamp_utc").reset_index()
            self.kiem_tra_cot(bang, self.COT_BAT_BUOC, self.duong_dan)
            ky_vong = pd.date_range(tu, den, freq="15min", inclusive="left").tz_convert("UTC")
            if not ky_vong.difference(bang["timestamp_utc"]).empty:
                raise LoiDuLieu("Phản hồi Energy-Charts còn thiếu mốc 15 phút trong kỳ yêu cầu")
            return bang
        tham_so = {**cau_hinh["tham_so"], "start": int(tu.timestamp()), "end": int(den.timestamp()) - 1}
        ghi_csv(self._goi(cau_hinh["url"], tham_so, chuyen), self.duong_dan)


class NguonOpenMeteo(_NguonCSV):
    @property
    def COT_BAT_BUOC(self):
        return ["time", "bang", *self.cau_hinh.lay("nguon.thoi_tiet.bien")]

    @property
    def ma_vung(self):
        return [v["ma"] for v in self.cau_hinh.vung]

    @staticmethod
    def chuyen_json(json, ma_vung, bien):
        if isinstance(json, dict):
            json = [json]
        if len(json) != len(ma_vung):
            raise LoiDuLieu("Open-Meteo trả sai số vùng")
        cac_bang = []
        for ma, vung in zip(ma_vung, json):
            hourly = vung["hourly"]
            bang = pd.DataFrame({c: hourly[c] for c in ["time", *bien]})
            if bang.empty:
                raise LoiDuLieu(f"Open-Meteo thiếu dữ liệu bang {ma}")
            cac_bang.append(bang.assign(bang=ma))
        return pd.concat(cac_bang, ignore_index=True)

    def tai_ve(self, dau, cuoi):
        cfg = self.cau_hinh.lay("nguon.thoi_tiet")
        params = {"timezone": cfg["mui_gio_yeu_cau"], "hourly": ",".join(cfg["bien"]),
                  "latitude": ",".join(str(v["vi_do"]) for v in self.cau_hinh.vung),
                  "longitude": ",".join(str(v["kinh_do"]) for v in self.cau_hinh.vung)}
        cac_doan = []
        while dau <= cuoi:
            den = min(cuoi, dau + timedelta(days=6))
            params.update(start_date=dau.isoformat(), end_date=den.isoformat())
            def chuyen(json):
                bang = self.chuyen_json(json, self.ma_vung, cfg["bien"])
                gio = pd.date_range(dau, den + timedelta(days=1), freq="h", inclusive="left")
                for ma, nhom in bang.groupby("bang"):
                    if not pd.DatetimeIndex(nhom["time"]).equals(gio):
                        raise LoiDuLieu(f"Open-Meteo thiếu giờ của bang {ma}")
                return bang
            cac_doan.append(self._goi(cfg["url"], params, chuyen))
            dau = den + timedelta(days=1)
        ghi_csv(pd.concat(cac_doan, ignore_index=True), self.duong_dan)


class NguonNgayLe(_NguonCSV):
    COT_BAT_BUOC = ("ngay", "ten_ngay_le")

    def tai_ve(self, dau, cuoi):
        import holidays

        cfg = self.cau_hinh.lay("nguon.ngay_le")
        lich = holidays.country_holidays(cfg["quoc_gia"], years=range(dau.year, cuoi.year + 1),
                                         language=cfg["ngon_ngu"])
        ghi_csv(pd.DataFrame(sorted(lich.items()), columns=self.COT_BAT_BUOC), self.duong_dan)


def cac_nguon(cfg):
    for nam in range(cfg.ngay_bat_dau.year, cfg.ngay_ket_thuc.year + 1):
        dau = max(date(nam, 1, 1), cfg.ngay_bat_dau)
        cuoi = min(date(nam, 12, 31), cfg.ngay_ket_thuc)
        for ten, lop in [("phu_tai", NguonEnergyCharts), ("thoi_tiet", NguonOpenMeteo)]:
            tep = cfg.lay(f"nguon.{ten}.tep_raw").format(nam=nam)
            yield ten, lop(cfg.duong_dan("raw") / tep, cfg), dau, cuoi
    tep = cfg.duong_dan("external") / cfg.lay("nguon.ngay_le.tep")
    yield "ngay_le", NguonNgayLe(tep, cfg), cfg.ngay_bat_dau, cfg.ngay_ket_thuc


def trong_ky(bang, ten, dau, cuoi, cfg):
    if ten == "ngay_le":
        return bang
    cot = cfg.lay(f"nguon.{ten}.cot_thoi_gian")
    moc = pd.to_datetime(bang[cot], utc=True, format="mixed", errors="coerce")
    if moc.isna().any():
        raise LoiDuLieu(f"{ten}: {moc.isna().sum()} giá trị {cot} không hợp lệ")
    mui = cfg.lay("thoi_gian.mui_gio_hien_thi") if ten == "phu_tai" else "UTC"
    return bang.loc[(moc >= pd.Timestamp(dau, tz=mui)) &
                    (moc < pd.Timestamp(cuoi + timedelta(days=1), tz=mui))]


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Đọc một CSV thô và kiểm tra lược đồ theo nguồn."""
    try:
        cot = pd.read_csv(duong_dan, nrows=0).columns
    except (OSError, ValueError) as loi:
        raise LoiDuLieu(f"{duong_dan}: {loi}") from loi
    if {"ngay", "ten_ngay_le"}.intersection(cot):
        lop = NguonNgayLe
    elif {"bang", "time", "temperature_2m"}.intersection(cot):
        lop = NguonOpenMeteo
    else:
        lop = NguonEnergyCharts
    return lop(duong_dan).nap()
