"""Mô-đun nạp dữ liệu thô từ Energy-Charts, Open-Meteo và thư viện holidays."""

from __future__ import annotations

from collections.abc import Sequence
import logging
from pathlib import Path

import holidays
import pandas as pd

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
        cot_ngay, cot_ten = cfg["cot_ngay"], cfg["cot_ten"]
        dong = [{cot_ngay: d.isoformat(), cot_ten: ten} for d, ten in sorted(ds_le.items())]
        tep_dich = self.duong_dan / cfg["tep"] if self.duong_dan.is_dir() else self.duong_dan
        _luu_csv_an_toan(pd.DataFrame(dong, columns=[cot_ngay, cot_ten]), tep_dich)
        logger.info("Đã sinh %d ngày lễ vào %s", len(dong), tep_dich)
        return tep_dich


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
    return (thu_muc / ch.lay(khoa_tep) if khoa_tep else thu_muc), ch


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