"""Mô-đun nạp dữ liệu thô từ Energy-Charts, Open-Meteo và thư viện holidays."""

from __future__ import annotations

from collections.abc import Callable, Sequence
import logging
from pathlib import Path

import holidays
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieu, NguonDuLieu

logger = logging.getLogger(__name__)


def _chuan_hoa_khoi_tao(
    duong_dan: str | Path | CauHinh | None,
    cau_hinh: CauHinh | None,
    lay_mac_dinh: Callable[[CauHinh], Path],
) -> tuple[Path, CauHinh | None]:
    """Tách đường dẫn và đối tượng CauHinh từ tham số khởi tạo linh hoạt."""
    if isinstance(duong_dan, CauHinh):
        if cau_hinh is not None:
            raise LoiDuLieu("Chỉ truyền một đối tượng CauHinh khi khởi tạo nguồn")
        return lay_mac_dinh(duong_dan), duong_dan

    if duong_dan is None:
        ch = cau_hinh or CauHinh()
        return lay_mac_dinh(ch), ch

    return Path(duong_dan), cau_hinh


def _doc_mot_tep_csv(tep: Path, cot_bat_buoc: Sequence[str]) -> pd.DataFrame:
    """Đọc một tệp CSV, kiểm tra tồn tại, cột bắt buộc và bảng rỗng."""
    if not tep.exists() or not tep.is_file():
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
        raise LoiDuLieu(f"Bảng dữ liệu rỗng (không có dòng dữ liệu): {tep}")
    return df


def _ghi_csv_an_toan(df: pd.DataFrame, tep_dich: Path) -> None:
    """Ghi DataFrame ra tệp tạm rồi đổi tên để tránh để lại tệp hỏng."""
    tep_dich.parent.mkdir(parents=True, exist_ok=True)
    tep_tam = tep_dich.with_suffix(".csv.tmp")
    try:
        df.to_csv(tep_tam, index=False)
        tep_tam.replace(tep_dich)
    except Exception:
        if tep_tam.exists():
            tep_tam.unlink()
        raise


class NguonNgayLe(NguonDuLieu):
    """Sinh và đọc bảng ngày lễ toàn quốc của Đức bằng thư viện python-holidays."""

    COT_BAT_BUOC = ("ngay", "ten_ngay_le")

    def __init__(
        self,
        duong_dan: str | Path | CauHinh | None = None,
        cau_hinh: CauHinh | None = None,
    ) -> None:
        """Khởi tạo nguồn dữ liệu ngày lễ toàn quốc của Đức.

        Tham số:
            duong_dan: đường dẫn tệp CSV ngày lễ hoặc đối tượng CauHinh.
            cau_hinh: đối tượng cấu hình chứa thông tin quốc gia và ngôn ngữ.

        Ngoại lệ:
            LoiDuLieu: khi truyền tham số cấu hình không hợp lệ.
        """
        dd_thuc, ch = _chuan_hoa_khoi_tao(
            duong_dan,
            cau_hinh,
            lambda c: c.duong_dan("external") / c.lay("nguon.ngay_le.tep"),
        )
        super().__init__(dd_thuc)
        self._cau_hinh = ch
        if ch is not None:
            cfg_nl = ch.lay("nguon.ngay_le")
            self.COT_BAT_BUOC = (cfg_nl["cot_ngay"], cfg_nl["cot_ten"])

    def _lay_cau_hinh(self) -> CauHinh:
        """Trả về đối tượng CauHinh hiện hành hoặc khởi tạo mặc định."""
        if self._cau_hinh is None:
            self._cau_hinh = CauHinh()
        return self._cau_hinh

    def doc(self) -> pd.DataFrame:
        """Đọc bảng ngày lễ từ tệp CSV có sẵn, không ghi tệp.

        Trả về:
            Bảng DataFrame gồm cột ngày và tên ngày lễ.

        Ngoại lệ:
            LoiDuLieu: khi tệp không tồn tại, lỗi định dạng hoặc bảng rỗng.
            ThieuCotError: khi tệp thiếu cột bắt buộc.
        """
        tep = (
            self.duong_dan / self._lay_cau_hinh().lay("nguon.ngay_le.tep")
            if self.duong_dan.is_dir()
            else self.duong_dan
        )
        return _doc_mot_tep_csv(tep, self.COT_BAT_BUOC)

    def tai_ve(self) -> Path:
        """Sinh tệp ngay_le_de.csv bằng thư viện holidays với ngôn ngữ cố định.

        Trả về:
            Đường dẫn tệp CSV ngày lễ đã sinh.
        """
        ch = self._lay_cau_hinh()
        cfg_nl = ch.lay("nguon.ngay_le")
        nam_bd = ch.ngay_bat_dau.year
        nam_kt = ch.ngay_ket_thuc.year

        ds_ngay_le = holidays.country_holidays(
            cfg_nl["quoc_gia"],
            years=range(nam_bd, nam_kt + 1),
            language=cfg_nl["ngon_ngu"],
        )
        dong = [
            {cfg_nl["cot_ngay"]: ngay.isoformat(), cfg_nl["cot_ten"]: ten}
            for ngay, ten in sorted(ds_ngay_le.items())
        ]
        df_le = pd.DataFrame(dong, columns=[cfg_nl["cot_ngay"], cfg_nl["cot_ten"]])
        tep_dich = (
            self.duong_dan / cfg_nl["tep"]
            if self.duong_dan.is_dir()
            else self.duong_dan
        )
        _ghi_csv_an_toan(df_le, tep_dich)
        logger.info("Đã sinh %d ngày lễ vào %s", len(df_le), tep_dich)
        return tep_dich