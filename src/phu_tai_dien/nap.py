"""Mô-đun nạp dữ liệu thô từ Energy-Charts, Open-Meteo và thư viện holidays."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date
import logging
from pathlib import Path
import time

import holidays
import pandas as pd
import requests

from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieu, NguonDuLieu

logger = logging.getLogger(__name__)


class NguonNgayLe(NguonDuLieu):
    """Sinh và đọc bảng ngày lễ toàn quốc của Đức bằng thư viện python-holidays."""

    COT_BAT_BUOC = ("ngay", "ten_ngay_le")

    def __init__(
        self,
        duong_dan: str | Path | CauHinh | None = None,
        cau_hinh: CauHinh | None = None,
    ) -> None:
        """Khởi tạo nguồn ngày lễ từ đường dẫn tệp CSV hoặc đối tượng CauHinh."""
        dd, ch = _chuan_hoa_dau_vao(duong_dan, cau_hinh, "external", "nguon.ngay_le.tep")
        super().__init__(dd)
        self._cau_hinh = ch
        if ch is not None:
            cfg = ch.lay("nguon.ngay_le")
            self.COT_BAT_BUOC = (cfg["cot_ngay"], cfg["cot_ten"])

    def doc(self) -> pd.DataFrame:
        """Đọc bảng ngày lễ từ tệp CSV có sẵn, không ghi tệp.

        Trả về:
            Bảng DataFrame gồm cột ngày và tên ngày lễ.

        Ngoại lệ:
            LoiDuLieu: khi tệp không tồn tại, lỗi định dạng hoặc bảng rỗng.
            ThieuCotError: khi tệp thiếu cột bắt buộc.
        """
        tep = (
            self.duong_dan / (self._cau_hinh or CauHinh()).lay("nguon.ngay_le.tep")
            if self.duong_dan.is_dir()
            else self.duong_dan
        )
        return _doc_bang_csv([tep], self.COT_BAT_BUOC)

    def tai_ve(self) -> Path:
        """Sinh tệp ngay_le_de.csv bằng thư viện holidays với ngôn ngữ cố định.

        Trả về:
            Đường dẫn tệp CSV ngày lễ đã lưu.
        """
        ch = self._cau_hinh or CauHinh()
        cfg = ch.lay("nguon.ngay_le")
        ds_le = holidays.country_holidays(
            cfg["quoc_gia"],
            years=range(ch.ngay_bat_dau.year, ch.ngay_ket_thuc.year + 1),
            language=cfg["ngon_ngu"],
        )
        ds_cap = sorted(ds_le.items())
        cot_ngay, cot_ten = str(cfg["cot_ngay"]), str(cfg["cot_ten"])
        df_le = pd.DataFrame(
            {
                cot_ngay: [d.isoformat() for d, _ in ds_cap],
                cot_ten: [ten for _, ten in ds_cap],
            }
        )
        tep_dich = self.duong_dan / cfg["tep"] if self.duong_dan.is_dir() else self.duong_dan
        _luu_csv_an_toan(df_le, tep_dich)
        logger.info("Đã sinh %d ngày lễ vào %s", len(df_le), tep_dich)
        return tep_dich


class NguonEnergyCharts(NguonDuLieu):
    """Nạp dữ liệu phụ tải điện 15 phút của Đức từ Energy-Charts API hoặc CSV."""

    COT_BAT_BUOC = (
        "timestamp_utc",
        "Load",
        "Residual load",
        "Solar",
        "Wind onshore",
        "Wind offshore",
        "Renewable share of load",
    )

    def __init__(
        self,
        duong_dan: str | Path | CauHinh | None = None,
        cau_hinh: CauHinh | None = None,
    ) -> None:
        """Khởi tạo nguồn phụ tải điện từ đường dẫn CSV/thư mục hoặc CauHinh."""
        dd, ch = _chuan_hoa_dau_vao(duong_dan, cau_hinh, "raw")
        super().__init__(dd)
        self._cau_hinh = ch

    def doc(self) -> pd.DataFrame:
        """Đọc dữ liệu phụ tải điện từ các tệp CSV có sẵn, không gọi mạng.

        Trả về:
            Bảng DataFrame gộp theo tên cột của các tệp nguồn.

        Ngoại lệ:
            LoiDuLieu: khi tệp không tồn tại, lỗi định dạng hoặc bảng rỗng.
            ThieuCotError: khi tệp thiếu một trong các cột bắt buộc.
        """
        ds_tep = _tim_danh_sach_tep(self.duong_dan, self._cau_hinh, "nguon.phu_tai.tep_raw", "energy_charts_*.csv")
        df = _doc_bang_csv(ds_tep, self.COT_BAT_BUOC)
        logger.info("Đã đọc %d dòng phụ tải từ %d tệp.", len(df), len(ds_tep))
        return df

    def tai_ve(self) -> list[Path]:
        """Gọi API Energy-Charts theo từng quý và lưu CSV theo năm vào data/raw/.

        Trả về:
            Danh sách đường dẫn các tệp CSV theo từng năm.

        Ngoại lệ:
            LoiDuLieu: khi gọi API thất bại hoặc phản hồi JSON không hợp lệ.
        """
        ch = self._cau_hinh or CauHinh()
        cfg, cfg_api = ch.lay("nguon.phu_tai"), ch.lay("goi_api")
        thu_muc = self.duong_dan.parent if self.duong_dan.suffix == ".csv" else self.duong_dan
        ngay_bd, ngay_kt = ch.ngay_bat_dau, ch.ngay_ket_thuc
        tham_so_goc = {str(k): str(v) for k, v in cfg.get("tham_so", {}).items()}
        tep_da_luu: list[Path] = []

        for nam in range(ngay_bd.year, ngay_kt.year + 1):
            tep_ra = thu_muc / cfg["tep_raw"].format(nam=nam)
            tep_da_luu.append(tep_ra)
            if tep_ra.exists():
                logger.info("Bỏ qua tải lại vì đã có: %s", tep_ra)
                continue

            cac_quy = _chia_theo_quy(nam, ngay_bd, ngay_kt)
            bang_cac_quy: list[pd.DataFrame] = []
            for thu_tu, (d_bd, d_kt) in enumerate(cac_quy, start=1):
                logger.info(
                    "Đang tải phụ tải năm %d - quý %d/%d (%s -> %s)...",
                    nam,
                    thu_tu,
                    len(cac_quy),
                    d_bd,
                    d_kt,
                )
                params = {
                    **tham_so_goc,
                    "start": f"{d_bd.isoformat()}T00:00Z",
                    "end": f"{d_kt.isoformat()}T23:59Z",
                }
                du_lieu = _goi_api_co_thu_lai(cfg["url"], params, cfg_api)
                if not isinstance(du_lieu, dict):
                    raise LoiDuLieu("Phản hồi Energy-Charts không phải từ điển JSON")
                bang_cac_quy.append(self.chuyen_json_sang_bang(du_lieu))

            df_nam = pd.concat(bang_cac_quy, ignore_index=True)
            self.kiem_tra_cot(df_nam, self.COT_BAT_BUOC, tep_ra)
            _luu_csv_an_toan(df_nam, tep_ra)
            logger.info("Đã lưu %d dòng phụ tải vào %s", len(df_nam), tep_ra)
        return tep_da_luu

    @staticmethod
    def chuyen_json_sang_bang(du_lieu: dict) -> pd.DataFrame:
        """Chuyển phản hồi JSON của Energy-Charts thành bảng DataFrame.

        Tham số:
            du_lieu: từ điển JSON trả về từ endpoint public_power.

        Trả về:
            Bảng DataFrame gồm cột timestamp_utc và các cột nguồn phát.

        Ngoại lệ:
            LoiDuLieu: khi JSON thiếu khóa bắt buộc hoặc độ dài cột bị lệch.
        """
        moc_giay = du_lieu.get("unix_seconds")
        ds_nguon = du_lieu.get("production_types")
        if not isinstance(moc_giay, list) or not moc_giay or not isinstance(ds_nguon, list):
            raise LoiDuLieu("JSON Energy-Charts thiếu unix_seconds hoặc production_types")
        cot_dict: dict[str, list] = {
            "timestamp_utc": pd.to_datetime(moc_giay, unit="s", utc=True)
            .strftime("%Y-%m-%dT%H:%M:%S%z")
            .tolist()
        }
        for muc in ds_nguon:
            if not isinstance(muc, dict):
                continue
            ten, data = muc.get("name"), muc.get("data")
            if not ten or ten == "deprecated":
                continue
            if not isinstance(data, list) or len(data) != len(moc_giay):
                raise LoiDuLieu(f"Cột {ten!r} lệch số dòng so với unix_seconds")
            cot_dict[str(ten)] = data
        return pd.DataFrame(cot_dict)


def _chia_theo_quy(nam: int, ngay_bd: date, ngay_kt: date) -> list[tuple[date, date]]:
    """Chia khoảng ngày cần tải trong một năm thành tối đa 4 quý."""
    bd_nam = max(ngay_bd, date(nam, 1, 1))
    kt_nam = min(ngay_kt, date(nam, 12, 31))
    cac_moc = (
        (date(nam, 1, 1), date(nam, 3, 31)),
        (date(nam, 4, 1), date(nam, 6, 30)),
        (date(nam, 7, 1), date(nam, 9, 30)),
        (date(nam, 10, 1), date(nam, 12, 31)),
    )
    return [
        (max(bd_nam, q_bd), min(kt_nam, q_kt))
        for q_bd, q_kt in cac_moc
        if max(bd_nam, q_bd) <= min(kt_nam, q_kt)
    ]


def _chuan_hoa_dau_vao(
    duong_dan: str | Path | CauHinh | None,
    cau_hinh: CauHinh | None,
    khoa_thu_muc: str,
    khoa_tep: str | None = None,
) -> tuple[Path, CauHinh | None]:
    """Chuẩn hóa tham số đường dẫn và CauHinh khi khởi tạo các lớp nguồn."""
    if isinstance(duong_dan, CauHinh):
        ch = duong_dan
    elif duong_dan is None:
        ch = cau_hinh or CauHinh()
    else:
        return Path(duong_dan), cau_hinh
    thu_muc = ch.duong_dan(khoa_thu_muc)
    return (thu_muc / str(ch.lay(khoa_tep)) if khoa_tep else thu_muc), ch


def _tim_danh_sach_tep(duong_dan: Path, cau_hinh: CauHinh | None, khoa_mau_ten: str, mau_glob: str) -> list[Path]:
    """Xác định danh sách tệp CSV cần đọc từ tệp đơn lẻ hoặc thư mục."""
    if duong_dan.suffix.lower() == ".csv" or duong_dan.is_file():
        return [duong_dan]
    if not duong_dan.exists():
        raise LoiDuLieu(f"Không tìm thấy đường dẫn dữ liệu: {duong_dan}")
    if cau_hinh is not None:
        mau = str(cau_hinh.lay(khoa_mau_ten))
        nam_bd, nam_kt = cau_hinh.ngay_bat_dau.year, cau_hinh.ngay_ket_thuc.year
        return [duong_dan / mau.format(nam=nam) for nam in range(nam_bd, nam_kt + 1)]
    ds_tep = sorted(duong_dan.glob(mau_glob))
    if not ds_tep:
        raise LoiDuLieu(f"Không tìm thấy tệp CSV ({mau_glob}) trong: {duong_dan}")
    return ds_tep


def _doc_bang_csv(ds_tep: Sequence[Path], cot_bat_buoc: Sequence[str]) -> pd.DataFrame:
    """Đọc và ghép danh sách tệp CSV sau khi kiểm tra tồn tại, cột và bảng rỗng."""
    cac_bang: list[pd.DataFrame] = []
    for tep in ds_tep:
        if not tep.is_file():
            raise LoiDuLieu(f"Không tìm thấy tệp dữ liệu: {tep}")
        try:
            df = pd.read_csv(tep)
        except (
            pd.errors.EmptyDataError,
            pd.errors.ParserError,
            UnicodeDecodeError,
            OSError,
        ) as loi:
            raise LoiDuLieu(f"Không đọc được tệp CSV {tep}: {loi}") from loi
        NguonDuLieu.kiem_tra_cot(df, list(cot_bat_buoc), tep)
        if df.empty:
            raise LoiDuLieu(f"Bảng dữ liệu rỗng: {tep}")
        cac_bang.append(df)
    return cac_bang[0] if len(cac_bang) == 1 else pd.concat(cac_bang, ignore_index=True)


def _luu_csv_an_toan(df: pd.DataFrame, tep_dich: Path) -> None:
    """Ghi DataFrame qua tệp tạm rồi đổi tên để tránh để lại tệp hỏng."""
    tep_dich.parent.mkdir(parents=True, exist_ok=True)
    tep_tam = tep_dich.with_suffix(".csv.tmp")
    try:
        df.to_csv(tep_tam, index=False)
        tep_tam.replace(tep_dich)
    except Exception:
        tep_tam.unlink(missing_ok=True)
        raise


def _goi_api_co_thu_lai(
    url: str,
    params: Mapping[str, str],
    cfg_api: Mapping[str, object],
) -> dict | list:
    """Gọi GET API với cơ chế thử lại khi gặp lỗi mạng, HTTP 5xx hoặc JSON rỗng."""
    so_lan = int(str(cfg_api["so_lan_thu_lai"]))
    nghi = float(str(cfg_api["nghi_giua_cac_lan_goi_giay"]))
    cho = float(str(cfg_api["thoi_gian_cho_giay"]))
    loi_cuoi: Exception | None = None

    for lan in range(1, so_lan + 1):
        try:
            phan_hoi = requests.get(url, params=params, timeout=cho)
            if getattr(phan_hoi, "status_code", 200) >= 400:
                phan_hoi.raise_for_status()
                raise requests.HTTPError(f"HTTP {phan_hoi.status_code}")
            phan_hoi.raise_for_status()
            noi_dung = phan_hoi.json()
            if not noi_dung or (isinstance(noi_dung, dict) and noi_dung.get("error")):
                raise ValueError("Phản hồi JSON rỗng hoặc báo lỗi từ API")
            return noi_dung
        except (requests.RequestException, ValueError) as loi:
            loi_cuoi = loi
            logger.warning("Lần %d/%d gọi %s thất bại: %s", lan, so_lan, url, loi)
            if lan < so_lan:
                time.sleep(nghi)

    raise LoiDuLieu(f"Gọi API {url} thất bại sau {so_lan} lần: {loi_cuoi}") from loi_cuoi

class NguonOpenMeteo(NguonDuLieu):
    """Nạp dữ liệu thời tiết theo giờ của 16 bang Đức từ Open-Meteo Archive."""

    COT_BAT_BUOC: tuple[str, ...] = (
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

    def __init__(
        self,
        duong_dan: str | Path | CauHinh | None = None,
        cau_hinh: CauHinh | None = None,
    ) -> None:
        """Khởi tạo nguồn thời tiết 16 bang từ đường dẫn hoặc đối tượng CauHinh.

        Tham số:
            duong_dan: đường dẫn tệp CSV, thư mục raw hoặc đối tượng CauHinh.
            cau_hinh: đối tượng cấu hình chứa danh sách 16 vùng và biến thời tiết.
        """
        dd, ch = _chuan_hoa_dau_vao(duong_dan, cau_hinh, "raw")
        super().__init__(dd)
        self._cau_hinh = ch
        if ch is not None:
            cfg = ch.lay("nguon.thoi_tiet")
            self.COT_BAT_BUOC = (
                str(cfg["cot_thoi_gian"]),
                str(cfg["cot_vung"]),
                *(str(b) for b in cfg["bien"]),
            )

    @property
    def ma_vung(self) -> tuple[str, ...]:
        """Trả về bộ mã 16 bang theo đúng thứ tự tọa độ trong cấu hình."""
        ch = self._cau_hinh or CauHinh()
        return tuple(str(v["ma"]) for v in ch.vung)

    def doc(self) -> pd.DataFrame:
        """Đọc dữ liệu thời tiết dạng bảng dài từ các tệp CSV có sẵn.

        Trả về:
            Bảng DataFrame gồm thời gian, mã bang và 10 biến thời tiết.

        Ngoại lệ:
            LoiDuLieu: khi tệp không tồn tại, lỗi định dạng hoặc bảng rỗng.
            ThieuCotError: khi tệp thiếu một trong các cột bắt buộc.
        """
        ds_tep = _tim_danh_sach_tep(self.duong_dan, self._cau_hinh, "nguon.thoi_tiet.tep_raw", "open_meteo_*.csv")
        df = _doc_bang_csv(ds_tep, self.COT_BAT_BUOC)
        logger.info("Đã đọc %d dòng thời tiết từ %d tệp.", len(df), len(ds_tep))
        return df

    @staticmethod
    def chuyen_json_sang_bang(phan_hoi_json: list[dict] | dict, danh_sach_ma_vung: Sequence[str], cot_vung: str = "bang") -> pd.DataFrame:
        """Chuyển phản hồi JSON 16 tọa độ từ Open-Meteo thành bảng dài có cột bang.

        Tham số:
            phan_hoi_json: danh sách từ điển JSON trả về từ Open-Meteo.
            danh_sach_ma_vung: danh sách mã bang đúng theo thứ tự gửi tọa độ.
            cot_vung: tên cột lưu mã bang trong bảng kết quả.

        Trả về:
            Bảng DataFrame ghép dọc tất cả các bang, giữ nguyên chuỗi time gốc.

        Ngoại lệ:
            LoiDuLieu: khi số phần tử JSON lệch số vùng hoặc dữ liệu hourly không hợp lệ.
        """
        if not danh_sach_ma_vung:
            raise LoiDuLieu("Danh sách mã vùng không được rỗng")
        ds_kq = [phan_hoi_json] if isinstance(phan_hoi_json, dict) else phan_hoi_json
        if not isinstance(ds_kq, list) or len(ds_kq) != len(danh_sach_ma_vung):
            raise LoiDuLieu(f"Số vùng trả về không khớp danh sách vùng ({len(danh_sach_ma_vung)})")

        cac_bang: list[pd.DataFrame] = []
        for ma, muc in zip(danh_sach_ma_vung, ds_kq):
            hourly = muc.get("hourly") if isinstance(muc, dict) else None
            if not isinstance(hourly, dict) or not hourly.get("time"):
                raise LoiDuLieu(f"Phản hồi Open-Meteo thiếu dữ liệu hourly cho bang {ma}")
            try:
                df_vung = pd.DataFrame(hourly)
            except ValueError as loi:
                raise LoiDuLieu(f"Dữ liệu hourly lệch độ dài cột ở bang {ma}: {loi}") from loi
            df_vung.insert(1, cot_vung, ma)
            cac_bang.append(df_vung)

        return pd.concat(cac_bang, ignore_index=True)