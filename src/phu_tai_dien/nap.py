"""Nạp CSV và tải dữ liệu điện, thời tiết, ngày lễ; không sửa dữ liệu khi đọc."""
from __future__ import annotations

import logging
import math
import tempfile
import time
from collections.abc import Mapping, Sequence
from datetime import date, datetime, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

import holidays
import pandas as pd
import requests

from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieu, NguonDuLieu

logger = logging.getLogger(__name__)

class NguonNgayLe(NguonDuLieu):
    """Đọc CSV hoặc sinh lịch ngày lễ toàn quốc.
    Tham số: duong_dan: đường dẫn chứa file dữ liệu ngày lễ; cau_hinh: cấu hình tùy chọn
    Trả về: Đối tượng nguồn ngày lễ, chưa đọc hay ghi dữ liệu khi khởi tạo.
    Ngoại lệ: LoiDuLieu: khi cấu hình ngày lễ không hợp lệ.
    """
    COT_BAT_BUOC = ("ngay", "ten_ngay_le")

    def __init__(
        self, duong_dan: str | Path | CauHinh | None = None, cau_hinh: CauHinh | None = None
    ) -> None:
        """Nhận tệp/thư mục hoặc CauHinh, không đọc hay ghi dữ liệu khi khởi tạo."""
        dd, self._cau_hinh = _chuan_hoa_dau_vao(
            duong_dan, cau_hinh, "external", "nguon.ngay_le.tep"
        )
        super().__init__(dd)
        if self._cau_hinh is not None:
            cfg = self._cau_hinh.lay("nguon.ngay_le")
            self.COT_BAT_BUOC = (cfg["cot_ngay"], cfg["cot_ten"])

    def _tep_ngay_le(self) -> Path:
        """Trả về tên file chứa ngày lễ"""
        dd = self.duong_dan
        if dd.is_file() or (not dd.is_dir() and dd.suffix):
            return dd
        ch = self._cau_hinh or CauHinh()
        return dd / str(ch.lay("nguon.ngay_le.tep"))

    def doc(self) -> pd.DataFrame:
        """Đọc CSV ngày lễ có sẵn, không ghi tệp.
        Tham số: Không có.
        Trả về: DataFrame gồm cột ngày và tên ngày lễ theo cấu hình.
        Ngoại lệ: LoiDuLieu: tệp lỗi/rỗng; ThieuCotError: thiếu cột bắt buộc.
        """
        return _doc_bang_csv([self._tep_ngay_le()], self.COT_BAT_BUOC)

    def tai_ve(self) -> Path:
        """Sinh lịch ngày lễ cho các năm cấu hình và lưu CSV.
        Tham số: Không có.
        Trả về: Path của tệp ngày lễ đã lưu.
        Ngoại lệ: LoiDuLieu: cấu hình sai, không sinh được lịch hoặc không ghi được CSV.
        """
        ch = self._cau_hinh or CauHinh()
        cfg = ch.lay("nguon.ngay_le")
        try:
            lich = holidays.country_holidays(
                cfg["quoc_gia"], years=range(ch.ngay_bat_dau.year, ch.ngay_ket_thuc.year + 1),
                language=cfg["ngon_ngu"],
            )
            df = pd.DataFrame([(d.isoformat(), t) for d, t in sorted(lich.items())],
                              columns=[cfg["cot_ngay"], cfg["cot_ten"]])
        except (ValueError, TypeError, NotImplementedError) as loi:
            raise LoiDuLieu(f"Không sinh được lịch ngày lễ: {loi}") from loi
        tep = self._tep_ngay_le()
        _luu_csv_an_toan(df, tep)
        logger.info("Đã sinh %d ngày lễ vào %s", len(df), tep)
        return tep

class _NguonTheoNam(NguonDuLieu):
    """Dùng chung việc đọc CSV và tải dữ liệu theo năm.
    Tham số: duong_dan: đường dẫn chứa dữ liệu của lớp; cau_hinh: cấu hình tùy chọn.
    Trả về: Đối tượng nguồn dữ liệu theo cấu hình.
    Ngoại lệ: LoiDuLieu: khi cấu hình nguồn không hợp lệ.
    """
    KHOA, MAU_GLOB, TAN_SUAT = "", "", ""

    def __init__(
        self, duong_dan: str | Path | CauHinh | None = None, cau_hinh: CauHinh | None = None
    ) -> None:
        """Nhận tệp/thư mục hoặc cấu hình, không tạo tác dụng phụ I/O."""
        dd, self._cau_hinh = _chuan_hoa_dau_vao(duong_dan, cau_hinh, "raw")
        super().__init__(dd)
        if self.KHOA == "thoi_tiet" and self._cau_hinh is not None:
            cfg = self._cau_hinh.lay("nguon.thoi_tiet")
            self.COT_BAT_BUOC = (cfg["cot_thoi_gian"], cfg["cot_vung"], *cfg["bien"])

    def doc(self) -> pd.DataFrame:
        """Đọc và gộp các CSV có sẵn, không gọi mạng hay ghi tệp.
        Tham số: Không có.
        Trả về: DataFrame chứa các dòng của nguồn dữ liệu.
        Ngoại lệ: LoiDuLieu: thiếu tệp hoặc dữ liệu lỗi/rỗng; ThieuCotError: thiếu cột.
        """
        tep = _tim_danh_sach_tep(
            self.duong_dan, self._cau_hinh, f"nguon.{self.KHOA}.tep_raw", self.MAU_GLOB
        )
        df = _doc_bang_csv(tep, self.COT_BAT_BUOC)
        logger.info("Đã đọc %d dòng %s từ %d tệp", len(df), self.KHOA, len(tep))
        return df

    def tai_ve(self) -> list[Path]:
        """Tải dữ liệu theo năm, dùng lại cache đã kiểm tra.
        Tham số: Không có.
        Trả về: Danh sách Path của các CSV theo năm, gồm cả tệp cache hợp lệ.
        Ngoại lệ: LoiDuLieu: lỗi API, cache, mốc giờ hoặc ghi tệp; ThieuCotError: thiếu cột.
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
                        tep, self.COT_BAT_BUOC, cfg["cot_thoi_gian"], bd, kt,
                        self.TAN_SUAT, cot_vung, vung
                    )
                    logger.info("Dùng cache đã kiểm tra: %s", tep)
                    continue
                if da_goi and nghi:
                    time.sleep(nghi)
                params = self._tham_so(ch, cfg, bd, kt)
                logger.info("Tải năm %d, %s: %s đến %s", nam, self.KHOA, bd, kt)
                du_lieu = _goi_api_co_thu_lai(str(cfg["url"]), params, api, phien)
                da_goi = True
                if cot_vung:
                    df = self.chuyen_json_sang_bang(du_lieu, vung, cot_vung, ("time", *cfg["bien"]))
                else:
                    df = self.chuyen_json_sang_bang(du_lieu)
                self.kiem_tra_cot(df, self.COT_BAT_BUOC, tep)
                _kiem_tra_moc_gio(df, cfg["cot_thoi_gian"], bd, kt, self.TAN_SUAT, cot_vung, vung)
                _luu_csv_an_toan(df, tep)
                logger.info("Đã lưu %d dòng vào %s", len(df), tep)
        return ket_qua

class NguonEnergyCharts(_NguonTheoNam):
    """Nạp phụ tải điện quốc gia từ CSV hoặc Energy-Charts.
    Tham số: duong_dan: đường dẫn chứa file dữ liệu Energy-Charts; cau_hinh: cấu hình tùy chọn.
    Trả về: Đối tượng nguồn phụ tải điện với nhịp dữ liệu 15 phút.
    Ngoại lệ: LoiDuLieu: khi cấu hình nguồn không hợp lệ.
    """
    KHOA, MAU_GLOB, TAN_SUAT = "phu_tai", "energy_charts_*.csv", "15min"
    COT_BAT_BUOC = ("timestamp_utc", "Load", "Residual load", "Solar",
                   "Wind onshore", "Wind offshore", "Renewable share of load")

    @staticmethod
    def _tham_so(ch: CauHinh, cfg: dict, bd: date, kt: date) -> dict[str, str]:
        return {**{str(k): str(v) for k, v in cfg.get("tham_so", {}).items()},
                "start": f"{bd.isoformat()}T00:00Z", "end": f"{kt.isoformat()}T23:59Z"}

    @staticmethod
    def chuyen_json_sang_bang(du_lieu: dict) -> pd.DataFrame:
        """Chuyển JSON Energy-Charts thành bảng theo thời gian.
        Tham số:
            du_lieu: JSON của dữ liệu và có unix_seconds, production_types tương ứng.
        Trả về:
            DataFrame có timestamp_utc và các chỉ tiêu gốc, bỏ mục deprecated.
        Ngoại lệ:
            LoiDuLieu: JSON sai cấu trúc, thời gian sai, tên trùng hoặc lệch số dòng.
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
    """Nạp thời tiết theo giờ của các bang từ CSV hoặc Open-Meteo.
    Tham số: duong_dan: đường dẫn chứa file dữ liệu Open meteo; cau_hinh: cấu hình tùy chọn.
    Trả về: Đối tượng nguồn thời tiết theo danh sách vùng cấu hình.
    Ngoại lệ: LoiDuLieu: khi cấu hình nguồn thời tiết không hợp lệ.
    """
    KHOA, MAU_GLOB, TAN_SUAT = "thoi_tiet", "open_meteo_*.csv", "h"
    COT_BAT_BUOC = ("time", "bang", "temperature_2m", "apparent_temperature",
                   "relative_humidity_2m", "precipitation", "cloud_cover",
                   "shortwave_radiation", "sunshine_duration", "is_day",
                   "wind_speed_10m", "wind_speed_100m")

    @property
    def ma_vung(self) -> tuple[str, ...]:
        """Lấy mã bang theo đúng thứ tự tọa độ cấu hình.
        Tham số: Không có.
        Trả về: Tuple các mã bang dạng chuỗi.
        Ngoại lệ: LoiDuLieu: khi thiếu hoặc sai cấu hình danh sách vùng.
        """
        return tuple(str(v["ma"]) for v in (self._cau_hinh or CauHinh()).vung)

    @staticmethod
    def _tham_so(ch: CauHinh, cfg: dict, bd: date, kt: date) -> dict[str, str]:
        return {"latitude": ",".join(str(v["vi_do"]) for v in ch.vung),
                "longitude": ",".join(str(v["kinh_do"]) for v in ch.vung),
                "start_date": bd.isoformat(), "end_date": kt.isoformat(),
                "hourly": ",".join(cfg["bien"]), "timezone": str(cfg["mui_gio_yeu_cau"])}

    @staticmethod
    def chuyen_json_sang_bang(
        phan_hoi_json: list[dict] | dict, danh_sach_ma_vung: Sequence[str],
        cot_vung: str = "bang", cot_bat_buoc: Sequence[str] | None = None,
    ) -> pd.DataFrame:
        """Chuyển JSON Open-Meteo thành bảng dài theo giờ và vùng.
        Tham số:
            phan_hoi_json: JSON của một hoặc nhiều địa điểm.
            danh_sach_ma_vung: mã vùng theo đúng thứ tự phản hồi.
            cot_vung: tên cột mã vùng cần thêm vào bảng.
            cot_bat_buoc: các cột hourly cần có; None dùng danh sách mặc định.
        Trả về:
            DataFrame ghép dọc các vùng, giữ nguyên giá trị thiếu của nguồn.
        Ngoại lệ:
            LoiDuLieu: mã vùng sai, thiếu hourly/cột hoặc các mảng lệch số dòng.
        """
        ma = danh_sach_ma_vung
        if not ma or len(set(ma)) != len(ma):
            raise LoiDuLieu("Danh sách mã vùng không được rỗng hoặc trùng")
        cot = cot_bat_buoc if cot_bat_buoc is not None else (
            c for c in NguonOpenMeteo.COT_BAT_BUOC if c != "bang"
        )
        cot = tuple(cot)
        ds = [phan_hoi_json] if isinstance(phan_hoi_json, dict) else phan_hoi_json
        if not isinstance(ds, list) or len(ds) != len(ma):
            raise LoiDuLieu(f"Số vùng trả về không khớp danh sách vùng ({len(ma)})")
        bang = []
        for vung, muc in zip(ma, ds):
            hourly = muc.get("hourly") if isinstance(muc, dict) else None
            if not isinstance(hourly, dict) or not isinstance(hourly.get("time"), list):
                raise LoiDuLieu(f"Thiếu hourly/time cho bang {vung}")
            if not hourly["time"] or cot_vung in hourly:
                raise LoiDuLieu(f"time rỗng hoặc cột vùng trùng hourly ở bang {vung}")
            for c in cot:
                if c not in hourly:
                    raise LoiDuLieu(f"Thiếu cột {c!r} ở bang {vung}")
            for c, gia_tri in hourly.items():
                if not isinstance(gia_tri, list) or len(gia_tri) != len(hourly["time"]):
                    raise LoiDuLieu(f"Cột {c!r} lệch số dòng hourly ở bang {vung}")
            df = pd.DataFrame(hourly)
            df.insert(1, cot_vung, vung)
            bang.append(df)
        return pd.concat(bang, ignore_index=True)

class NguonCSV(NguonDuLieu):
    """Nhận diện và đọc một loại nguồn dữ liệu từ CSV.
    Tham số: duong_dan: tệp CSV hoặc thư mục chứa các CSV cùng nguồn.
    Trả về: Đối tượng nguồn CSV, chưa đọc tệp khi khởi tạo.
    Ngoại lệ: Không chủ động phát sinh khi khởi tạo với đường dẫn hợp lệ.
    """

    def doc(self) -> pd.DataFrame:
        """Đọc một CSV hoặc thư mục chỉ chứa một loại nguồn.
        Tham số: Không có.
        Trả về: DataFrame đã kiểm tra cột, giữ nguyên dữ liệu nguồn và không ghi tệp.
        Ngoại lệ: LoiDuLieu: tệp lỗi/rỗng/trộn nguồn; ThieuCotError: thiếu cột bắt buộc.
        """
        dd = self.duong_dan
        tep = sorted(dd.glob("*.csv")) if dd.is_dir() else [dd]
        return _doc_bang_csv(tep)

    @staticmethod
    def _nhan_dien(cot: Sequence[str], tep: Path) -> type[NguonDuLieu]:
        """Nhận diện loại nguồn dữ liệu dựa vào tên các cột trong tệp CSV"""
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

def nap_du_lieu(duong_dan: str | Path) -> pd.DataFrame:
    """Đọc và kiểm tra dữ liệu nguồn từ CSV, không ghi tệp.
    Tham số:
        duong_dan: tệp CSV hoặc thư mục chỉ chứa một loại nguồn.
    Trả về:
        DataFrame giữ nguyên các giá trị đọc từ CSV.
    Ngoại lệ:
        LoiDuLieu: tệp lỗi/rỗng/không rõ nguồn; ThieuCotError: thiếu cột.
    """
    return NguonCSV(duong_dan).nap()

def _chuan_hoa_dau_vao(duong_dan, cau_hinh, khoa_thu_muc, khoa_tep=None):
    """Trả về đường dẫn và cấu hình một cách hợp lệ"""
    if duong_dan is not None and not isinstance(duong_dan, CauHinh):
        return Path(duong_dan), cau_hinh
    ch = duong_dan if isinstance(duong_dan, CauHinh) else cau_hinh or CauHinh()
    dd = ch.duong_dan(khoa_thu_muc)
    return (dd / str(ch.lay(khoa_tep)) if khoa_tep else dd), ch

def _thu_muc_tai(dd: Path) -> Path:
    """Lấy thư mục lưu dữ liệu từ đường dẫn tệp hoặc thư mục."""
    return dd.parent if dd.is_file() or (not dd.is_dir() and dd.suffix.lower() == ".csv") else dd

def _tim_danh_sach_tep(dd, ch, khoa, mau):
    """Xác định danh sách tệp cần đọc dựa trên đường dẫn và cấu hình( nếu có)"""
    if dd.is_file() or (not dd.is_dir() and dd.suffix.lower() == ".csv"):
        return [dd]
    if not dd.is_dir():
        raise LoiDuLieu(f"Không tìm thấy thư mục dữ liệu: {dd}")
    if ch is not None:
        return [dd / str(ch.lay(khoa)).format(nam=n)
                for n in range(ch.ngay_bat_dau.year, ch.ngay_ket_thuc.year + 1)]
    return sorted(dd.glob(mau))


def _doc_csv(tep: Path, **tuy_chon) -> pd.DataFrame:
    """Dùng thư viện pandas để đọc file CSV( có thêm tham số cho hàm đọc)"""
    try:
        return pd.read_csv(tep, **tuy_chon)
    except (
        pd.errors.EmptyDataError, pd.errors.ParserError, UnicodeError, OSError, ValueError
    ) as loi:
        raise LoiDuLieu(f"Không đọc được CSV {tep}: {loi}") from loi

def _doc_bang_csv(ds_tep, cot_bat_buoc=None) -> pd.DataFrame:
    """Đọc và ghép các CSV, tự nhận diện nguồn khi chưa biết tệp thuộc lớp nào."""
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

def _kiem_tra_moc_gio(df, cot, ngay_bd, ngay_kt, tan_suat, cot_vung=None, ma_vung=()):
    """Kiểm tra đủ mốc UTC, chấp nhận thêm cache điện chia theo ngày Berlin."""
    NguonDuLieu.kiem_tra_cot(df, [cot] + ([cot_vung] if cot_vung else []))
    try:
        moc = pd.to_datetime(df[cot], utc=True, format="mixed", errors="raise")
    except (ValueError, TypeError, OverflowError) as loi:
        raise LoiDuLieu(f"Cột {cot} có thời gian không hợp lệ: {loi}") from loi
    if moc.isna().any():
        raise LoiDuLieu(f"Cột {cot} có mốc thời gian rỗng")
    bd, kt = pd.Timestamp(ngay_bd, tz="UTC"), pd.Timestamp(ngay_kt, tz="UTC")
    kt += pd.Timedelta(days=1)
    if not cot_vung and tan_suat == "15min":
        bd_cu = pd.Timestamp(ngay_bd, tz="Europe/Berlin").tz_convert("UTC")
        kt_cu = kt.tz_localize(None).tz_localize("Europe/Berlin").tz_convert("UTC")
        moc_cu = pd.date_range(bd_cu, kt_cu, freq=tan_suat, inclusive="left")
        if pd.DatetimeIndex(moc).sort_values().equals(moc_cu):
            return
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

def _kiem_tra_cache(tep, cac_cot, cot, ngay_bd, ngay_kt, tan_suat, cot_vung=None, ma_vung=()):
    """Đọc tiêu đề để kiểm tra dữ liệu, chỉ nạp khóa thời gian/vùng để kiểm tra độ phủ."""
    try:
        NguonDuLieu.kiem_tra_cot(_doc_csv(tep, nrows=0), cac_cot, tep)
        df = _doc_csv(tep, usecols=[cot] + ([cot_vung] if cot_vung else []))
        _kiem_tra_moc_gio(df, cot, ngay_bd, ngay_kt, tan_suat, cot_vung, ma_vung)
    except (LoiDuLieu, OSError, UnicodeError) as loi:
        raise LoiDuLieu(f"Cache không hợp lệ {tep}: {loi}. Giữ nguyên tệp; "
                        "hãy kiểm tra hoặc chuyển tệp ra ngoài trước khi tải lại.") from loi

def _luu_csv_an_toan(df: pd.DataFrame, tep_dich: Path) -> None:
    """Lưu file CSV an toàn bằng cách ghi vào file tạm xong mới thay thế vào file chính"""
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
                logger.warning("Không dọn được tệp tạm %s: %s", tep_tam, loi)

def _tham_so_api(cfg: Mapping[str, object]) -> tuple[int, float, float]:
    """Từ cấu hình lấy ra các biến như so_lan, nghi, cho và chuyển thành kiểu số"""
    try:
        so_lan = int(str(cfg["so_lan_thu_lai"]))
        nghi, cho = (float(str(cfg["nghi_giua_cac_lan_goi_giay"])),
                     float(str(cfg["thoi_gian_cho_giay"])))
    except (KeyError, ValueError, TypeError, OverflowError) as loi:
        raise LoiDuLieu(f"Cấu hình API không hợp lệ: {loi}") from loi
    if so_lan < 1 or not math.isfinite(nghi) or nghi < 0 or not math.isfinite(cho) or cho <= 0:
        raise LoiDuLieu("Cấu hình API cần số lần >= 1, thời gian chờ > 0 và nghỉ >= 0")
    return so_lan, nghi, cho

def _cho_429(phan_hoi: requests.Response, lan: int, co_so: float) -> float:
    """Ưu tiên Retry-After cộng 1 giây đệm, chỉ dùng backoff dài khi thiếu header."""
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
    return (max(giay + 1, min(co_so, 2 ** min(lan - 1, 6)))
            if math.isfinite(giay) and giay >= 0 else cho)


def _goi_api_co_thu_lai(url: str, params: Mapping[str, str], cfg_api: Mapping[str, object],
                       phien: requests.Session | None = None) -> dict | list:
    """Thử lại lỗi tạm thời, 429 chờ tăng dần và ưu tiên Retry-After."""
    so_lan, nghi, cho = _tham_so_api(cfg_api)
    try:
        cho_429 = float(str(cfg_api.get("cho_429_ban_dau_giay", 60)))
    except (ValueError, TypeError, OverflowError) as loi:
        raise LoiDuLieu(f"Thời gian chờ 429 không hợp lệ: {loi}") from loi
    if not math.isfinite(cho_429) or cho_429 <= 0:
        raise LoiDuLieu("cho_429_ban_dau_giay phải là số dương hữu hạn")
    get, loi_cuoi = (phien.get if phien is not None else requests.get), None
    for lan in range(1, so_lan + 1):
        cho_lai = nghi
        try:
            r = get(url, params=params, timeout=cho)
            if r.status_code == 429:
                cho_lai = _cho_429(r, lan, max(cho_429, nghi))
            if 400 <= r.status_code < 500 and r.status_code not in (408, 429):
                raise LoiDuLieu(f"API {url} bị HTTP {r.status_code}: {r.text[:300]}")
            r.raise_for_status()
            data = r.json()
            if not isinstance(data, (dict, list)) or not data:
                raise ValueError("JSON rỗng hoặc không phải bảng/đối tượng")
            if isinstance(data, dict) and data.get("error"):
                raise LoiDuLieu(f"API {url} báo lỗi: {data.get('reason', data['error'])}")
            return data
        except (requests.RequestException, ValueError) as loi:
            loi_cuoi = loi
            logger.warning("Lần %d/%d gọi %s thất bại: %s", lan, so_lan, url, loi)
            if lan < so_lan:
                logger.info("Chờ %.1f giây trước lần thử %d: %s", cho_lai, lan + 1, url)
                time.sleep(cho_lai)
    raise LoiDuLieu(f"Gọi API {url} thất bại sau {so_lan} lần: {loi_cuoi}") from loi_cuoi
