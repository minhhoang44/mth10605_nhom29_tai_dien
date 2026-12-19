"""Ngoại lệ và lớp trừu tượng dùng chung khi nạp dữ liệu."""

from abc import ABC, abstractmethod
from pathlib import Path

import pandas as pd


class LoiDuLieu(Exception):
    """Loi cau hinh hoac du lieu dau vao cua chuong trinh.

    Tham so:
        *args: cac doi so mo ta loi truyen cho Exception.

    Tra ve:
        Doi tuong LoiDuLieu.

    Ngoai le:
        Khong co.
    """


class ThieuCotError(LoiDuLieu):
    """Bao ten cot bat buoc bi thieu va duong dan tep neu co.

    Tham so:
        cot: ten cot bat buoc bi thieu.
        duong_dan: duong dan nguon tuy chon de dua vao thong bao loi.

    Tra ve:
        Doi tuong ThieuCotError.

    Ngoai le:
        Khong co.
    """

    def __init__(self, cot: str, duong_dan: str | Path | None = None) -> None:
        """Ghi nhan ten cot bi thieu va duong dan nguon neu co.

        Tham so:
            cot: ten cot bat buoc bi thieu.
            duong_dan: duong dan nguon tuy chon de dua vao thong bao loi.

        Tra ve:
            None.

        Ngoai le:
            Khong co.
        """
        self.cot = cot
        thong_bao = f"Thiếu cột bắt buộc {cot!r}"
        if duong_dan is not None:
            thong_bao = f"{duong_dan}: {thong_bao}"
        super().__init__(thong_bao)


class NguonDuLieu(ABC):
    """Quy dinh cach doc va kiem tra cot cho cac nguon du lieu.

    Tham so:
        duong_dan: duong dan den tep hoac thu muc nguon.

    Tra ve:
        Doi tuong lop con da cai dat phuong thuc doc.

    Ngoai le:
        TypeError: khi khoi tao truc tiep lop truu tuong.
    """

    COT_BAT_BUOC = ()

    def __init__(self, duong_dan: str | Path) -> None:
        """Luu duong dan nguon va khoi tao so dong da nap bang khong.

        Tham so:
            duong_dan: duong dan den tep hoac thu muc nguon.

        Tra ve:
            None.

        Ngoai le:
            Khong co.
        """
        self._duong_dan = Path(duong_dan)
        self._so_dong = 0

    @property
    def duong_dan(self) -> Path:
        """Duong dan ma nguon du lieu dung de doc tep.

        Tham so:
            Khong co.

        Tra ve:
            Duong dan den nguon du lieu.

        Ngoai le:
            Khong co.
        """
        return self._duong_dan

    @abstractmethod
    def doc(self) -> pd.DataFrame:
        """Doc du lieu co san.

        Tham so:
            Khong co.

        Tra ve:
            Bang du lieu tho doc tu nguon.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc.
            LoiDuLieu: khi khong doc duoc CSV, bang rong hoac nguon khong dong nhat.
        """

    def nap(self) -> pd.DataFrame:
        """Doc bang, kiem tra cot bat buoc va ghi nho so dong da nap.

        Tham so:
            Khong co.

        Tra ve:
            Bang du lieu da kiem tra cac cot bat buoc.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc.
            LoiDuLieu: khi khong doc duoc CSV, bang rong hoac nguon khong dong nhat.
        """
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
        """Bao loi o cot bat buoc dau tien khong co trong bang.

        Tham so:
            df: bang can kiem tra.
            cot_bat_buoc: danh sach cot bat buoc.
            duong_dan: duong dan nguon tuy chon de dua vao thong bao loi.

        Tra ve:
            None.

        Ngoai le:
            ThieuCotError: khi mot cot trong cot_bat_buoc khong co trong df.
        """
        for cot in cot_bat_buoc:
            if cot not in df.columns:
                raise ThieuCotError(cot, duong_dan)

    def __len__(self) -> int:
        """Tra so dong cua lan nap thanh cong gan nhat, ban dau la 0.

        Tham so:
            Khong co.

        Tra ve:
            So dong da nap thanh cong gan nhat, ban dau la 0.

        Ngoai le:
            Khong co.
        """
        return self._so_dong

    def __repr__(self) -> str:
        """Tra ve chuoi gom ten lop nguon va duong dan du lieu.

        Tham so:
            Khong co.

        Tra ve:
            Chuoi gom ten lop va duong dan nguon.

        Ngoai le:
            Khong co.
        """
        ten_lop = type(self).__name__
        return f"{ten_lop}({str(self.duong_dan)!r})"
