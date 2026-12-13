"""Ngoại lệ và lớp trừu tượng dùng chung khi nạp dữ liệu."""

from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class LoiDuLieu(Exception):
    """Lỗi cấu hình hoặc dữ liệu đầu vào của chương trình."""


class ThieuCotError(LoiDuLieu):
    """Báo tên cột bắt buộc bị thiếu và đường dẫn tệp nếu có."""

    def __init__(self, cot: str, duong_dan: str | Path | None = None) -> None:
        """Ghi nhận tên cột bị thiếu và đường dẫn nguồn nếu có."""
        self.cot = cot
        thong_bao = f"Thiếu cột bắt buộc {cot!r}"
        if duong_dan is not None:
            thong_bao = f"{duong_dan}: {thong_bao}"
        super().__init__(thong_bao)


class NguonDuLieu(ABC):
    """Quy định cách đọc và kiểm tra cột cho các nguồn dữ liệu."""

    COT_BAT_BUOC = ()

    def __init__(self, duong_dan: str | Path) -> None:
        """Lưu đường dẫn nguồn và khởi tạo số dòng đã nạp bằng không."""
        self._duong_dan = Path(duong_dan)
        self._so_dong = 0

    @property
    def duong_dan(self) -> Path:
        """Đường dẫn mà nguồn dữ liệu dùng để đọc tệp."""
        return self._duong_dan

    @abstractmethod
    def doc(self) -> pd.DataFrame:
        """Đọc dữ liệu có sẵn. Mỗi lớp con cài cách đọc của nguồn mình."""

    def nap(self) -> pd.DataFrame:
        """Đọc bảng, kiểm tra cột bắt buộc và ghi nhớ số dòng đã nạp."""
        try:
            df = self.doc()
        except FileNotFoundError as loi:
            duong_dan = loi.filename or self.duong_dan
            raise LoiDuLieu(f"Không tìm thấy tệp {duong_dan}") from loi

        self.kiem_tra_cot(df, self.COT_BAT_BUOC, self.duong_dan)
        self._so_dong = len(df)
        return df

    @staticmethod
    def kiem_tra_cot(
        df: pd.DataFrame,
        cot_bat_buoc: tuple[str, ...] | list[str],
        duong_dan: str | Path | None = None,
    ) -> None:
        """Báo lỗi ở cột bắt buộc đầu tiên không có trong bảng."""
        for cot in cot_bat_buoc:
            if cot not in df.columns:
                raise ThieuCotError(cot, duong_dan)

    def __len__(self) -> int:
        """Trả số dòng của lần nạp thành công gần nhất, ban đầu là 0."""
        return self._so_dong

    def __repr__(self) -> str:
        """Trả về chuỗi gồm tên lớp nguồn và đường dẫn dữ liệu."""
        ten_lop = type(self).__name__
        return f"{ten_lop}({str(self.duong_dan)!r})"
