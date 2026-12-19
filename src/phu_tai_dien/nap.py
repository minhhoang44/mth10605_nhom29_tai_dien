"""Nạp CSV và tải dữ liệu điện, thời tiết, ngày lễ; không sửa dữ liệu khi đọc."""

from __future__ import annotations

import csv
import logging
import math
import tempfile
import time
from collections.abc import Iterator, Mapping, Sequence
from datetime import date, datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import holidays
import pandas as pd
import requests

from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieu, NguonDuLieu


class NguonNgayLe(NguonDuLieu):
    """Doc CSV hoac sinh lich ngay le toan quoc bang python-holidays.

    Tham so:
        duong_dan: tep, thu muc hoac CauHinh, mac dinh lay tu cau hinh.
        cau_hinh: cau hinh tuy chon de xac dinh duong dan va tham so nguon.

    Tra ve:
        Doi tuong NguonNgayLe.

    Ngoai le:
        LoiDuLieu: khi cau hinh bi thieu hoac khong hop le.
    """

    COT_BAT_BUOC = ("ngay", "ten_ngay_le")

    def __init__(
        self, duong_dan: str | Path | CauHinh | None = None, cau_hinh: CauHinh | None = None
    ) -> None:
        """Xac dinh duong dan va cau hinh cua nguon du lieu.

        Tham so:
            duong_dan: tep, thu muc hoac CauHinh, mac dinh lay tu cau hinh.
            cau_hinh: cau hinh tuy chon de xac dinh duong dan va tham so nguon.

        Tra ve:
            None.

        Ngoai le:
            LoiDuLieu: khi cau hinh bi thieu hoac khong hop le.
        """
        dd, self._cau_hinh = _chuan_hoa_dau_vao(
            duong_dan, cau_hinh, "external", "nguon.ngay_le.tep"
        )
        super().__init__(dd)
        if self._cau_hinh is not None:
            cfg = self._cau_hinh.lay("nguon.ngay_le")
            self.COT_BAT_BUOC = (cfg["cot_ngay"], cfg["cot_ten"])

    def _tep_ngay_le(self) -> Path:
        """Xac dinh duong dan tep ngay le.

        Tham so:
            Khong co.

        Tra ve:
            Duong dan tep CSV chua lich ngay le.

        Ngoai le:
            LoiDuLieu: khi cau hinh bi thieu hoac khong hop le.
        """
        dd = self.duong_dan
        if dd.is_file() or (not dd.is_dir() and dd.suffix):
            return dd
        ch = self._cau_hinh or CauHinh()
        return dd / str(ch.lay("nguon.ngay_le.tep"))

    def doc(self) -> pd.DataFrame:
        """Doc lich co san, khong ghi tep.

        Tham so:
            Khong co.

        Tra ve:
            Bang ngay va ten ngay le.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc.
            LoiDuLieu: khi khong doc duoc CSV, bang rong hoac nguon khong dong nhat.
        """
        return _doc_bang_csv([self._tep_ngay_le()], self.COT_BAT_BUOC)

    def tai_ve(self) -> Path:
        """Sinh lich ngay le cho cac nam trong cau hinh.

        Tham so:
            Khong co.

        Tra ve:
            Duong dan tep CSV da ghi.

        Ngoai le:
            LoiDuLieu: khi khong tao duoc lich hoac khong ghi duoc CSV.
        """
        ch = self._cau_hinh or CauHinh()
        cfg = ch.lay("nguon.ngay_le")
        try:
            lich = holidays.country_holidays(
                cfg["quoc_gia"],
                years=range(ch.ngay_bat_dau.year, ch.ngay_ket_thuc.year + 1),
                language=cfg["ngon_ngu"],
            )
            df = pd.DataFrame(
                [(d.isoformat(), t) for d, t in sorted(lich.items())],
                columns=[cfg["cot_ngay"], cfg["cot_ten"]],
            )
        except (ValueError, TypeError, NotImplementedError) as loi:
            raise LoiDuLieu(f"Không sinh được lịch ngày lễ: {loi}") from loi
        tep = self._tep_ngay_le()
        _luu_csv_an_toan(df, tep)
        logging.getLogger(__name__).info("Đã sinh %d ngày lễ vào %s", len(df), tep)
        return tep


class _NguonTheoNam(NguonDuLieu):
    """Dung chung quy trinh doc CSV va tai moi nam bang mot yeu cau API.

    Tham so:
        duong_dan: tep, thu muc hoac CauHinh, mac dinh lay tu cau hinh.
        cau_hinh: cau hinh tuy chon de xac dinh duong dan va tham so nguon.

    Tra ve:
        Doi tuong _NguonTheoNam.

    Ngoai le:
        LoiDuLieu: khi cau hinh bi thieu hoac khong hop le.
    """

    KHOA = ""
    MAU_GLOB = ""
    TAN_SUAT = ""

    def __init__(
        self, duong_dan: str | Path | CauHinh | None = None, cau_hinh: CauHinh | None = None
    ) -> None:
        """Xac dinh duong dan va cau hinh cua nguon du lieu.

        Tham so:
            duong_dan: tep, thu muc hoac CauHinh, mac dinh lay tu cau hinh.
            cau_hinh: cau hinh tuy chon de xac dinh duong dan va tham so nguon.

        Tra ve:
            None.

        Ngoai le:
            LoiDuLieu: khi cau hinh bi thieu hoac khong hop le.
        """
        dd, self._cau_hinh = _chuan_hoa_dau_vao(duong_dan, cau_hinh, "raw")
        super().__init__(dd)
        if self.KHOA == "thoi_tiet" and self._cau_hinh is not None:
            cfg = self._cau_hinh.lay("nguon.thoi_tiet")
            self.COT_BAT_BUOC = (cfg["cot_thoi_gian"], cfg["cot_vung"], *cfg["bien"])

    def doc(self) -> pd.DataFrame:
        """Doc cac CSV da co, khong goi mang hay ghi tep.

        Tham so:
            Khong co.

        Tra ve:
            Bang du lieu tho doc tu nguon.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc.
            LoiDuLieu: khi khong doc duoc CSV, bang rong hoac nguon khong dong nhat.
        """
        tep = _tim_danh_sach_tep(
            self.duong_dan, self._cau_hinh, f"nguon.{self.KHOA}.tep_raw", self.MAU_GLOB
        )
        df = _doc_bang_csv(tep, self.COT_BAT_BUOC)
        logging.getLogger(__name__).info(
            "Đã đọc %d dòng %s từ %d tệp", len(df), self.KHOA, len(tep)
        )
        return df

    def tai_ve(self) -> list[Path]:
        """Tai du lieu theo nam va dung lai cac tep dem hop le.

        Tham so:
            Khong co.

        Tra ve:
            Danh sach duong dan CSV theo nam, ke ca cac tep da co va hop le.

        Ngoai le:
            ThieuCotError: khi du lieu tai ve thieu cot.
            LoiDuLieu: khi loi API, tep dem hong, thieu moc hoac ghi CSV that bai.
        """
        ch = self._cau_hinh or CauHinh()
        cfg, api = ch.lay(f"nguon.{self.KHOA}"), ch.lay("goi_api")
        _, nghi, _ = _tham_so_api(api)
        thu_muc = _thu_muc_tai(self.duong_dan)
        cot_vung = str(cfg["cot_vung"]) if self.KHOA == "thoi_tiet" else None
        vung = tuple(str(v["ma"]) for v in ch.vung) if cot_vung else ()
        ket_qua, da_goi = [], False
        with requests.Session() as phien:
            for nam in range(ch.ngay_bat_dau.year, ch.ngay_ket_thuc.year + 1):
                tep = thu_muc / str(cfg["tep_raw"]).format(nam=nam)
                bd = max(ch.ngay_bat_dau, date(nam, 1, 1))
                kt = min(ch.ngay_ket_thuc, date(nam, 12, 31))
                ket_qua.append(tep)
                if tep.exists():
                    _kiem_tra_cache(
                        tep,
                        self.COT_BAT_BUOC,
                        cfg["cot_thoi_gian"],
                        bd,
                        kt,
                        self.TAN_SUAT,
                        cot_vung,
                        vung,
                    )
                    logging.getLogger(__name__).info("Dùng cache đã kiểm tra: %s", tep)
                    continue
                if da_goi and nghi:
                    time.sleep(nghi)
                tham_so = self._tham_so(ch, cfg, bd, kt)
                logging.getLogger(__name__).info(
                    "Tải năm %d, %s: %s đến %s", nam, self.KHOA, bd, kt
                )
                du_lieu = _goi_api_co_thu_lai(str(cfg["url"]), tham_so, api, phien)
                da_goi = True
                if cot_vung:
                    df = self.chuyen_json_sang_bang(du_lieu, vung, cot_vung, ("time", *cfg["bien"]))
                else:
                    df = self.chuyen_json_sang_bang(du_lieu)
                self.kiem_tra_cot(df, self.COT_BAT_BUOC, tep)
                _kiem_tra_moc_gio(df, cfg["cot_thoi_gian"], bd, kt, self.TAN_SUAT, cot_vung, vung)
                _luu_csv_an_toan(df, tep)
                logging.getLogger(__name__).info("Đã lưu %d dòng vào %s", len(df), tep)
        return ket_qua


class NguonEnergyCharts(_NguonTheoNam):
    """Nap phu tai dien quoc gia tu Energy-Charts hoac CSV.

    Tham so:
        duong_dan: tep, thu muc hoac CauHinh, mac dinh lay tu cau hinh.
        cau_hinh: cau hinh tuy chon de xac dinh duong dan va tham so nguon.

    Tra ve:
        Doi tuong NguonEnergyCharts.

    Ngoai le:
        LoiDuLieu: khi cau hinh bi thieu hoac khong hop le.
    """

    KHOA, MAU_GLOB, TAN_SUAT = "phu_tai", "energy_charts_*.csv", "15min"
    COT_BAT_BUOC = (
        "timestamp_utc",
        "Load",
        "Residual load",
        "Solar",
        "Wind onshore",
        "Wind offshore",
        "Renewable share of load",
    )

    @staticmethod
    def _tham_so(_ch: CauHinh, cfg: dict, bd: date, kt: date) -> dict[str, str]:
        """Tao tham so truy van phu tai tu dau ngay bat dau den het ngay ket thuc theo UTC.

        Tham so:
            _ch: tham so chung cua cac nguon, Energy-Charts khong can doc toa do.
            cfg: cau hinh cua nguon du lieu.
            bd: ngay bat dau truy van.
            kt: ngay ket thuc truy van.

        Tra ve:
            Tu dien tham so dung cho yeu cau HTTP.

        Ngoai le:
            LoiDuLieu: khi cau hinh bi thieu hoac khong hop le.
        """
        return {
            **{str(k): str(v) for k, v in cfg.get("tham_so", {}).items()},
            "start": f"{bd.isoformat()}T00:00Z",
            "end": f"{kt.isoformat()}T23:59Z",
        }

    @staticmethod
    def chuyen_json_sang_bang(du_lieu: dict) -> pd.DataFrame:
        """Chuyen du lieu Energy-Charts thanh bang cong suat theo thoi gian UTC.

        Tham so:
            du_lieu: phan hoi JSON gom unix_seconds va production_types.

        Tra ve:
            Bang gom timestamp_utc va cac cot cong suat, bo qua muc deprecated.

        Ngoai le:
            LoiDuLieu: khi cau truc JSON, moc thoi gian hoac do dai cot khong hop le.
        """
        if not isinstance(du_lieu, dict):
            raise LoiDuLieu("Phản hồi Energy-Charts không phải từ điển JSON")
        giay, nguon = du_lieu.get("unix_seconds"), du_lieu.get("production_types")
        if not isinstance(giay, list) or not giay or not isinstance(nguon, list):
            raise LoiDuLieu("JSON Energy-Charts thiếu unix_seconds hoặc production_types")
        try:
            moc = pd.to_datetime(giay, unit="s", utc=True, errors="raise")
            if moc.isna().any():
                raise ValueError("Có mốc thời gian rỗng")
        except (ValueError, TypeError, OverflowError) as loi:
            raise LoiDuLieu(f"unix_seconds không hợp lệ: {loi}") from loi
        cot = {"timestamp_utc": moc.strftime("%Y-%m-%dT%H:%M:%S%z").tolist()}
        for muc in nguon:
            if not isinstance(muc, dict):
                raise LoiDuLieu("Phần tử production_types không phải từ điển")
            ten, gia_tri = muc.get("name"), muc.get("data")
            if ten == "deprecated":
                continue
            if not isinstance(ten, str) or not ten.strip() or ten in cot:
                raise LoiDuLieu(f"Tên cột Energy-Charts rỗng hoặc trùng: {ten!r}")
            if not isinstance(gia_tri, list) or len(gia_tri) != len(giay):
                raise LoiDuLieu(f"Cột {ten!r} lệch số dòng so với unix_seconds")
            cot[ten] = gia_tri
        return pd.DataFrame(cot)


class NguonOpenMeteo(_NguonTheoNam):
    """Nap thoi tiet theo gio cho cac bang Duc tu Open-Meteo hoac CSV.

    Tham so:
        duong_dan: tep, thu muc hoac CauHinh, mac dinh lay tu cau hinh.
        cau_hinh: cau hinh tuy chon de xac dinh duong dan va tham so nguon.

    Tra ve:
        Doi tuong NguonOpenMeteo.

    Ngoai le:
        LoiDuLieu: khi cau hinh bi thieu hoac khong hop le.
    """

    KHOA, MAU_GLOB, TAN_SUAT = "thoi_tiet", "open_meteo_*.csv", "h"
    COT_BAT_BUOC = (
        "time",
        "bang",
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

    @property
    def ma_vung(self) -> tuple[str, ...]:
        """Tra ve ma bang theo dung thu tu toa do cau hinh.

        Tham so:
            Khong co.

        Tra ve:
            Bo ma bang theo thu tu toa do trong cau hinh.

        Ngoai le:
            LoiDuLieu: khi cau hinh bi thieu hoac khong hop le.
        """
        return tuple(str(v["ma"]) for v in (self._cau_hinh or CauHinh()).vung)

    @staticmethod
    def _tham_so(ch: CauHinh, cfg: dict, bd: date, kt: date) -> dict[str, str]:
        """Tao tham so truy van thoi tiet theo toa do cac vung, khoang ngay va bien do.

        Tham so:
            ch: cau hinh cua du an.
            cfg: cau hinh cua nguon du lieu.
            bd: ngay bat dau truy van.
            kt: ngay ket thuc truy van.

        Tra ve:
            Tu dien tham so dung cho yeu cau HTTP.

        Ngoai le:
            LoiDuLieu: khi cau hinh bi thieu hoac khong hop le.
        """
        return {
            "latitude": ",".join(str(v["vi_do"]) for v in ch.vung),
            "longitude": ",".join(str(v["kinh_do"]) for v in ch.vung),
            "start_date": bd.isoformat(),
            "end_date": kt.isoformat(),
            "hourly": ",".join(cfg["bien"]),
            "timezone": str(cfg["mui_gio_yeu_cau"]),
        }

    @staticmethod
    def chuyen_json_sang_bang(
        phan_hoi_json: list[dict] | dict,
        danh_sach_ma_vung: Sequence[str],
        cot_vung: str = "bang",
        cot_bat_buoc: Sequence[str] | None = None,
    ) -> pd.DataFrame:
        """Kiem tra va ghep du lieu thoi tiet theo gio cua tung vung.

        Tham so:
            phan_hoi_json: phan hoi Open-Meteo cua mot hoac nhieu vung.
            danh_sach_ma_vung: cac ma vung theo dung thu tu truy van.
            cot_vung: ten cot chua ma vung.
            cot_bat_buoc: danh sach cot bat buoc.

        Tra ve:
            Bang theo gio va ma vung, giu nguyen cac gia tri thieu.

        Ngoai le:
            LoiDuLieu: khi ma vung, so vung hoac cac cot theo gio khong hop le.
        """
        ma = danh_sach_ma_vung
        if not ma or len(set(ma)) != len(ma):
            raise LoiDuLieu("Danh sách mã vùng không được rỗng hoặc trùng")
        cot = (
            cot_bat_buoc
            if cot_bat_buoc is not None
            else (c for c in NguonOpenMeteo.COT_BAT_BUOC if c != "bang")
        )
        cot = tuple(cot)
        ds = [phan_hoi_json] if isinstance(phan_hoi_json, dict) else phan_hoi_json
        if not isinstance(ds, list) or len(ds) != len(ma):
            raise LoiDuLieu(f"Số vùng trả về không khớp danh sách vùng ({len(ma)})")
        bang = []
        for vung, muc in zip(ma, ds, strict=True):
            theo_gio = muc.get("hourly") if isinstance(muc, dict) else None
            if not isinstance(theo_gio, dict) or not isinstance(theo_gio.get("time"), list):
                raise LoiDuLieu(f"Thiếu hourly/time cho bang {vung}")
            if not theo_gio["time"] or cot_vung in theo_gio:
                raise LoiDuLieu(f"time rỗng hoặc cột vùng trùng hourly ở bang {vung}")
            for c in cot:
                if c not in theo_gio:
                    raise LoiDuLieu(f"Thiếu cột {c!r} ở bang {vung}")
            for c, gia_tri in theo_gio.items():
                if not isinstance(gia_tri, list) or len(gia_tri) != len(theo_gio["time"]):
                    raise LoiDuLieu(f"Cột {c!r} lệch số dòng hourly ở bang {vung}")
            df = pd.DataFrame(theo_gio)
            df.insert(1, cot_vung, vung)
            bang.append(df)
        return pd.concat(bang, ignore_index=True)


class NguonCSV(NguonDuLieu):
    """Nhan dien nguon bang cot, doc moi CSV mot lan va khong phu thuoc ten tep.

    Tham so:
        duong_dan: duong dan den tep hoac thu muc nguon.

    Tra ve:
        Doi tuong NguonCSV.

    Ngoai le:
        Khong co.
    """

    def doc(self) -> pd.DataFrame:
        """Doc mot CSV hoac thu muc chi chua mot loai nguon.

        Tham so:
            Khong co.

        Tra ve:
            Bang du lieu tho doc tu nguon.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc.
            LoiDuLieu: khi khong doc duoc CSV, bang rong hoac nguon khong dong nhat.
        """
        dd = self.duong_dan
        tep = sorted(dd.glob("*.csv")) if dd.is_dir() else [dd]
        return _doc_bang_csv(tep)

    @staticmethod
    def _nhan_dien(cot: Sequence[str], tep: Path) -> type[NguonDuLieu]:
        """Nhan dien loai nguon du lieu dua vao ten cac cot trong tep CSV.

        Tham so:
            cot: cac ten cot trong tep CSV.
            tep: duong dan tep CSV.

        Tra ve:
            Lop nguon du lieu phu hop voi cac cot.

        Ngoai le:
            LoiDuLieu: khi khong xac dinh duoc duy nhat mot nguon.
        """
        nguon = (NguonNgayLe, NguonOpenMeteo, NguonEnergyCharts)
        cot = set(cot)
        day_du = [lop for lop in nguon if set(lop.COT_BAT_BUOC) <= cot]
        if len(day_du) == 1:
            return day_du[0]
        diem = {lop: len(cot.intersection(lop.COT_BAT_BUOC)) for lop in nguon}
        tot_nhat = max(diem.values())
        ung_vien = [lop for lop, so_cot in diem.items() if so_cot == tot_nhat]
        if not day_du and tot_nhat and len(ung_vien) == 1:
            return ung_vien[0]
        raise LoiDuLieu(f"Không nhận diện được duy nhất một nguồn từ cột CSV {tep}")


# Tác giả: Hải (nhánh hoanghai).
def cac_nguon(cfg: CauHinh) -> Iterator[tuple[str, NguonDuLieu, date, date]]:
    """Liet ke cac tep phu tai, thoi tiet theo nam va lich ngay le trong ky khao sat.

    Tham so:
        cfg: cau hinh cua du an.

    Tra ve:
        Bo lap sinh lan luot ten nguon, doi tuong doc, ngay dau va ngay cuoi.

    Ngoai le:
        LoiDuLieu: khi cau hinh bi thieu hoac khong hop le.
    """
    for nam in range(cfg.ngay_bat_dau.year, cfg.ngay_ket_thuc.year + 1):
        dau = max(date(nam, 1, 1), cfg.ngay_bat_dau)
        cuoi = min(date(nam, 12, 31), cfg.ngay_ket_thuc)
        for ten, lop in [("phu_tai", NguonEnergyCharts), ("thoi_tiet", NguonOpenMeteo)]:
            tep = cfg.lay(f"nguon.{ten}.tep_raw").format(nam=nam)
            yield ten, lop(cfg.duong_dan("raw") / tep, cfg), dau, cuoi
    tep = cfg.duong_dan("external") / cfg.lay("nguon.ngay_le.tep")
    yield "ngay_le", NguonNgayLe(tep, cfg), cfg.ngay_bat_dau, cfg.ngay_ket_thuc


# Tác giả: Hải (nhánh hoanghai).
def trong_ky(bang: pd.DataFrame, ten: str, dau: date, cuoi: date, cfg: CauHinh) -> pd.DataFrame:
    """Loc phu tai theo ngay dia phuong, thoi tiet theo UTC va giu nguyen lich ngay le.

    Tham so:
        bang: bang du lieu can xu ly.
        ten: ten nguon phu_tai, thoi_tiet hoac ngay_le.
        dau: ngay dau tien cua ky.
        cuoi: ngay cuoi cung cua ky.
        cfg: cau hinh cua du an.

    Tra ve:
        Bang da loc theo ky hoac bang ngay le nguyen ven.

    Ngoai le:
        LoiDuLieu: khi co moc thoi gian khong hop le hoac thieu cau hinh.
    """
    if ten == "ngay_le":
        return bang
    cot = cfg.lay(f"nguon.{ten}.cot_thoi_gian")
    moc = pd.to_datetime(bang[cot], utc=True, format="mixed", errors="coerce")
    if moc.isna().any():
        raise LoiDuLieu(f"{ten}: {moc.isna().sum()} giá trị {cot} không hợp lệ")
    mui = cfg.lay("thoi_gian.mui_gio_hien_thi") if ten == "phu_tai" else "UTC"
    return bang.loc[
        (moc >= pd.Timestamp(dau, tz=mui)) & (moc < pd.Timestamp(cuoi + timedelta(days=1), tz=mui))
    ]


def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Doc va kiem tra du lieu nguon, khong ghi tep.

    Tham so:
        duong_dan: duong dan den tep hoac thu muc nguon.

    Tra ve:
        Bang du lieu tho cua mot nguon, ghep theo dong neu co nhieu tep.

    Ngoai le:
        ThieuCotError: khi thieu cot bat buoc.
        LoiDuLieu: khi khong doc duoc CSV, bang rong hoac nguon khong dong nhat.
    """
    return NguonCSV(duong_dan).nap()


def _chuan_hoa_dau_vao(
    duong_dan: str | Path | CauHinh | None,
    cau_hinh: CauHinh | None,
    khoa_thu_muc: str,
    khoa_tep: str | None = None,
) -> tuple[Path, CauHinh | None]:
    """Tra ve duong dan va cau hinh mot cach hop le.

    Tham so:
        duong_dan: tep, thu muc hoac CauHinh, mac dinh lay tu cau hinh.
        cau_hinh: cau hinh tuy chon de xac dinh duong dan va tham so nguon.
        khoa_thu_muc: khoa chi thu muc nguon.
        khoa_tep: khoa chi ten tep neu can ghep them vao duong dan.

    Tra ve:
        Cap duong dan va cau hinh tuong ung.

    Ngoai le:
        LoiDuLieu: khi cau hinh bi thieu hoac khong hop le.
    """
    if duong_dan is not None and not isinstance(duong_dan, CauHinh):
        return Path(duong_dan), cau_hinh
    ch = duong_dan if isinstance(duong_dan, CauHinh) else cau_hinh or CauHinh()
    dd = ch.duong_dan(khoa_thu_muc)
    return (dd / str(ch.lay(khoa_tep)) if khoa_tep else dd), ch


def _thu_muc_tai(dd: Path) -> Path:
    """Xac dinh thu muc luu du lieu tai ve.

    Tham so:
        dd: duong dan tep hoac thu muc du lieu.

    Tra ve:
        Thu muc da cho hoac thu muc cha neu dd chi mot tep CSV.

    Ngoai le:
        Khong co.
    """
    return dd.parent if dd.is_file() or (not dd.is_dir() and dd.suffix.lower() == ".csv") else dd


def _tim_danh_sach_tep(dd: Path, ch: CauHinh | None, khoa: str, mau: str) -> list[Path]:
    """Tim cac tep CSV can doc theo duong dan va cau hinh.

    Tham so:
        dd: duong dan tep hoac thu muc du lieu.
        ch: cau hinh cua du an.
        khoa: ten khoa cau hinh, co the gom nhieu cap cach nhau bang dau cham.
        mau: mau ten tep CSV dung khi khong co cau hinh.

    Tra ve:
        Danh sach duong dan theo nam cau hinh hoac theo mau ten tep.

    Ngoai le:
        LoiDuLieu: khi thu muc khong ton tai hoac thieu cau hinh ten tep.
    """
    if dd.is_file() or (not dd.is_dir() and dd.suffix.lower() == ".csv"):
        return [dd]
    if not dd.is_dir():
        raise LoiDuLieu(f"Không tìm thấy thư mục dữ liệu: {dd}")
    if ch is not None:
        return [
            dd / str(ch.lay(khoa)).format(nam=n)
            for n in range(ch.ngay_bat_dau.year, ch.ngay_ket_thuc.year + 1)
        ]
    return sorted(dd.glob(mau))


def _doc_csv(tep: Path, **tuy_chon: object) -> pd.DataFrame:
    """Doc tep CSV voi cac tuy chon cua pandas.

    Tham so:
        tep: duong dan tep CSV.
        tuy_chon: cac doi so tu khoa chuyen cho pandas.read_csv.

    Tra ve:
        Bang du lieu doc tu tep.

    Ngoai le:
        LoiDuLieu: khi khong mo hoac phan tich duoc CSV.
    """
    try:
        return pd.read_csv(tep, **tuy_chon)
    except (
        pd.errors.EmptyDataError,
        pd.errors.ParserError,
        UnicodeError,
        OSError,
        ValueError,
    ) as loi:
        raise LoiDuLieu(f"Không đọc được CSV {tep}: {loi}") from loi


def _doc_bang_csv(
    ds_tep: Sequence[Path], cot_bat_buoc: Sequence[str] | None = None
) -> pd.DataFrame:
    """Kiem tra nguon va ghep cac tep CSV theo dong.

    Tham so:
        ds_tep: danh sach duong dan CSV cua cung mot nguon.
        cot_bat_buoc: cac cot can co, mac dinh tu nhan dien nguon.

    Tra ve:
        Bang ghep theo dong tu cac tep da kiem tra.

    Ngoai le:
        ThieuCotError: khi thieu cot bat buoc.
        LoiDuLieu: khi khong doc duoc CSV, bang rong hoac nguon khong dong nhat.
    """
    if not ds_tep:
        raise LoiDuLieu("Danh sách tệp CSV không được rỗng")
    bang, nguon = [], None
    for tep in ds_tep:
        df = _doc_csv(tep)
        if cot_bat_buoc is None:
            lop = NguonCSV._nhan_dien(df.columns, tep)
            if nguon is not None and lop is not nguon:
                raise LoiDuLieu(f"Thư mục {tep.parent} chứa nhiều loại nguồn, chọn tệp cụ thể")
            nguon, cot = lop, lop.COT_BAT_BUOC
        else:
            cot = cot_bat_buoc
        NguonDuLieu.kiem_tra_cot(df, cot, tep)
        if df.empty:
            raise LoiDuLieu(f"Bảng dữ liệu rỗng: {tep}")
        bang.append(df)
    return bang[0] if len(bang) == 1 else pd.concat(bang, ignore_index=True)


def _kiem_tra_moc_gio(
    df: pd.DataFrame,
    cot: str,
    ngay_bd: date,
    ngay_kt: date,
    tan_suat: str,
    cot_vung: str | None = None,
    ma_vung: Sequence[str] = (),
) -> None:
    """Kiem tra do phu thoi gian cua tung vung trong ky yeu cau.

    Tham so:
        df: bang chua cac moc thoi gian can kiem tra.
        cot: ten cot thoi gian.
        ngay_bd: ngay dau tien can kiem tra.
        ngay_kt: ngay cuoi cung can kiem tra.
        tan_suat: khoang cach giua hai moc thoi gian.
        cot_vung: ten cot chua ma vung.
        ma_vung: cac ma vung can co trong du lieu.

    Tra ve:
        None.

    Ngoai le:
        ThieuCotError: khi thieu cot thoi gian hoac cot vung.
        LoiDuLieu: khi cac moc hoac ma vung khong khop voi yeu cau.
    """
    NguonDuLieu.kiem_tra_cot(df, [cot] + ([cot_vung] if cot_vung else []))
    try:
        moc = pd.to_datetime(df[cot], utc=True, format="mixed", errors="raise")
    except (ValueError, TypeError, OverflowError) as loi:
        raise LoiDuLieu(f"Cột {cot} có thời gian không hợp lệ: {loi}") from loi
    if moc.isna().any():
        raise LoiDuLieu(f"Cột {cot} có mốc thời gian rỗng")
    bd, kt = pd.Timestamp(ngay_bd, tz="UTC"), pd.Timestamp(ngay_kt, tz="UTC")
    kt += pd.Timedelta(days=1)
    mong_doi = pd.date_range(bd, kt, freq=tan_suat, inclusive="left")
    giu = (moc >= bd) & (moc < kt)
    nhom = {"toàn quốc": moc[giu]}
    if cot_vung:
        vung = df[cot_vung]
        if vung.isna().any() or set(vung.unique()) != set(ma_vung):
            raise LoiDuLieu(f"Cột {cot_vung} không khớp danh sách vùng cấu hình")
        vi_tri = vung[giu].reset_index(drop=True).groupby(vung[giu].to_numpy()).indices
        moc_giu = moc[giu].reset_index(drop=True)
        nhom = {ma: moc_giu.iloc[vi_tri.get(ma, [])] for ma in ma_vung}
    for ma, gia_tri in nhom.items():
        thuc_te = pd.DatetimeIndex(gia_tri)
        if thuc_te.sort_values().equals(mong_doi):
            continue
        raise LoiDuLieu(
            f"Cột {cot}, vùng {ma}, {ngay_bd} đến {ngay_kt}: "
            f"thiếu {len(mong_doi.difference(thuc_te))}, "
            f"sai nhịp {len(thuc_te.difference(mong_doi))}, "
            f"trùng {int(thuc_te.duplicated().sum())} mốc ({tan_suat})"
        )


def _kiem_tra_cache(
    tep: Path,
    cac_cot: Sequence[str],
    cot: str,
    ngay_bd: date,
    ngay_kt: date,
    tan_suat: str,
    cot_vung: str | None = None,
    ma_vung: Sequence[str] = (),
) -> None:
    """Doc tieu de de kiem tra du lieu, chi nap khoa thoi gian/vung de kiem tra do phu.

    Tham so:
        tep: duong dan tep CSV.
        cac_cot: cac cot bat buoc trong tep.
        cot: ten cot thoi gian.
        ngay_bd: ngay dau tien can kiem tra.
        ngay_kt: ngay cuoi cung can kiem tra.
        tan_suat: khoang cach giua hai moc thoi gian.
        cot_vung: ten cot chua ma vung.
        ma_vung: cac ma vung can co trong du lieu.

    Tra ve:
        None.

    Ngoai le:
        LoiDuLieu: khi tep dem khong doc duoc hoac khong du cot, vung hay moc gio.
    """
    try:
        with tep.open(encoding="utf-8-sig", newline="") as f:
            tieu_de = next(csv.reader(f), [])
        NguonDuLieu.kiem_tra_cot(pd.DataFrame(columns=tieu_de), cac_cot, tep)
        df = _doc_csv(tep, usecols=[cot] + ([cot_vung] if cot_vung else []))
        _kiem_tra_moc_gio(df, cot, ngay_bd, ngay_kt, tan_suat, cot_vung, ma_vung)
    except (LoiDuLieu, OSError, UnicodeError, csv.Error) as loi:
        raise LoiDuLieu(
            f"Cache không hợp lệ {tep}: {loi}. Giữ nguyên tệp; "
            "hãy kiểm tra hoặc chuyển tệp ra ngoài trước khi tải lại."
        ) from loi


def _luu_csv_an_toan(df: pd.DataFrame, tep_dich: Path) -> None:
    """Ghi CSV vao tep tam truoc khi thay the tep dich.

    Tham so:
        df: bang can ghi ra CSV.
        tep_dich: duong dan tep CSV can ghi.

    Tra ve:
        None.

    Ngoai le:
        LoiDuLieu: khi khong the ghi hoac thay the tep CSV.
    """
    tep_tam = None
    try:
        tep_dich.parent.mkdir(parents=True, exist_ok=True)
        with tempfile.NamedTemporaryFile(dir=tep_dich.parent, suffix=".tmp", delete=False) as f:
            tep_tam = Path(f.name)
        df.to_csv(tep_tam, index=False)
        tep_tam.replace(tep_dich)
    except (OSError, ValueError, TypeError) as loi:
        raise LoiDuLieu(f"Không ghi được CSV {tep_dich}: {loi}") from loi
    finally:
        if tep_tam is not None:
            try:
                tep_tam.unlink(missing_ok=True)
            except OSError as loi:
                logging.getLogger(__name__).warning("Không dọn được tệp tạm %s: %s", tep_tam, loi)


def _tham_so_api(cfg: Mapping[str, object]) -> tuple[int, float, float]:
    """Kiem tra so lan thu va cac khoang cho khi goi API.

    Tham so:
        cfg: cau hinh cua nguon du lieu.

    Tra ve:
        So lan goi toi da, so giay nghi va thoi gian cho phan hoi tinh bang giay.

    Ngoai le:
        LoiDuLieu: khi cau hinh bi thieu hoac khong hop le.
    """
    try:
        so_lan = int(str(cfg["so_lan_thu_lai"]))
        nghi, cho = (
            float(str(cfg["nghi_giua_cac_lan_goi_giay"])),
            float(str(cfg["thoi_gian_cho_giay"])),
        )
    except (KeyError, ValueError, TypeError, OverflowError) as loi:
        raise LoiDuLieu(f"Cấu hình API không hợp lệ: {loi}") from loi
    if so_lan < 1 or not math.isfinite(nghi) or nghi < 0 or not math.isfinite(cho) or cho <= 0:
        raise LoiDuLieu("Cấu hình API cần số lần >= 1, thời gian chờ > 0 và nghỉ >= 0")
    return so_lan, nghi, cho


def _cho_429(phan_hoi: requests.Response, lan: int, co_so: float) -> float:
    """Tinh thoi gian cho sau loi 429, uu tien gia tri Retry-After hop le.

    Tham so:
        phan_hoi: phan hoi HTTP 429 tu may chu.
        lan: so thu tu lan goi hien tai.
        co_so: thoi gian cho ban dau tinh bang giay.

    Tra ve:
        So giay can cho truoc lan goi tiep theo.

    Ngoai le:
        Khong co.
    """
    cho = co_so * min(2 ** min(lan - 1, 3), 5)
    retry_after = phan_hoi.headers.get("Retry-After", "")
    try:
        giay = float(retry_after)
    except (ValueError, TypeError):
        try:
            moc = parsedate_to_datetime(retry_after)
            if moc.tzinfo is None:
                moc = moc.replace(tzinfo=timezone.utc)
            giay = (moc - datetime.now(timezone.utc)).total_seconds()
        except (ValueError, TypeError, OverflowError):
            return cho
    return (
        max(giay + 1, min(co_so, 2 ** min(lan - 1, 6)))
        if (math.isfinite(giay) and giay >= 0)
        else cho
    )


def _goi_api_co_thu_lai(
    url: str,
    tham_so: Mapping[str, str],
    cfg_api: Mapping[str, object],
    phien: requests.Session | None = None,
) -> dict | list:
    """Thu lai loi tam thoi, 429 cho tang dan va ton trong Retry-After.

    Tham so:
        url: dia chi API.
        tham_so: cac tham so truy van.
        cfg_api: cau hinh thu lai va thoi gian cho.
        phien: phien HTTP dung chung neu co.

    Tra ve:
        Doi tuong hoac danh sach doc tu phan hoi JSON.

    Ngoai le:
        LoiDuLieu: khi cau hinh sai, API bao loi hoac da het so lan thu.
    """
    so_lan, nghi, cho = _tham_so_api(cfg_api)
    try:
        cho_429 = float(str(cfg_api.get("cho_429_ban_dau_giay", 60)))
    except (ValueError, TypeError, OverflowError) as loi:
        raise LoiDuLieu(f"Thời gian chờ 429 không hợp lệ: {loi}") from loi
    if not math.isfinite(cho_429) or cho_429 <= 0:
        raise LoiDuLieu("cho_429_ban_dau_giay phải là số dương hữu hạn")
    gui_yeu_cau, loi_cuoi = (phien.get if phien is not None else requests.get), None
    for lan in range(1, so_lan + 1):
        cho_lai = nghi
        try:
            phan_hoi = gui_yeu_cau(url, params=tham_so, timeout=cho)
            if phan_hoi.status_code == 429:
                cho_lai = _cho_429(phan_hoi, lan, max(cho_429, nghi))
            if 400 <= phan_hoi.status_code < 500 and phan_hoi.status_code not in (408, 429):
                raise LoiDuLieu(f"API {url} bị HTTP {phan_hoi.status_code}: {phan_hoi.text[:300]}")
            phan_hoi.raise_for_status()
            du_lieu = phan_hoi.json()
            if not isinstance(du_lieu, (dict, list)) or not du_lieu:
                raise ValueError("JSON rỗng hoặc không phải bảng/đối tượng")
            if isinstance(du_lieu, dict) and du_lieu.get("error"):
                raise LoiDuLieu(f"API {url} báo lỗi: {du_lieu.get('reason', du_lieu['error'])}")
            return du_lieu
        except (requests.RequestException, ValueError) as loi:
            loi_cuoi = loi
            logging.getLogger(__name__).warning(
                "Lần %d/%d gọi %s thất bại: %s", lan, so_lan, url, loi
            )
            if lan < so_lan:
                logging.getLogger(__name__).info(
                    "Chờ %.1f giây trước lần thử %d: %s", cho_lai, lan + 1, url
                )
                time.sleep(cho_lai)
    raise LoiDuLieu(f"Gọi API {url} thất bại sau {so_lan} lần: {loi_cuoi}") from loi_cuoi
