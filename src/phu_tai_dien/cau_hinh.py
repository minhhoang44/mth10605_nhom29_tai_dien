"""Đọc và kiểm tra cấu hình dùng chung của đồ án."""

from datetime import date
from pathlib import Path

import yaml

from .lop_co_so import LoiDuLieu


class CauHinh:
    """Đọc YAML và cung cấp các tham số dùng chung cho những lớp khác."""

    THU_MUC_GOC = Path(__file__).resolve().parents[2]

    def __init__(self, duong_dan: str | Path = "cau_hinh.yaml") -> None:
        """Đọc tệp cấu hình và kiểm tra các giá trị bắt buộc."""
        self.tep = self.THU_MUC_GOC / duong_dan
        self._du_lieu = self._doc_yaml()

        self.ngay_bat_dau = self._lay_ngay("thoi_gian.bat_dau")
        self.ngay_ket_thuc = self._lay_ngay("thoi_gian.ket_thuc")
        if self.ngay_bat_dau > self.ngay_ket_thuc:
            self._bao_loi("thoi_gian.ket_thuc phải từ thoi_gian.bat_dau trở đi")

        self._kiem_tra_nhom()
        self._kiem_tra_vung()

        self.seed = self.lay("ngau_nhien.seed")
        if type(self.seed) is not int or self.seed < 0:
            self._bao_loi("ngau_nhien.seed phải là số nguyên không âm")

    def lay(self, khoa: str):
        """Lấy giá trị theo khóa có dấu chấm, như `lam_sach.noi_suy_toi_da_gio`."""
        gia_tri = self._du_lieu
        cac_khoa_da_doc = []
        for khoa_con in khoa.split("."):
            cac_khoa_da_doc.append(khoa_con)
            duong_dan_khoa = ".".join(cac_khoa_da_doc)
            gia_tri = self._lay_khoa(gia_tri, khoa_con, duong_dan_khoa)
        return gia_tri

    def duong_dan(self, ten: str) -> Path:
        """Đọc đường dẫn tương đối trong YAML và ghép với thư mục gốc dự án."""
        khoa = f"duong_dan.{ten}"
        gia_tri = self.lay(khoa)
        if not isinstance(gia_tri, str) or not gia_tri.strip():
            self._bao_loi(f"{khoa} phải là đường dẫn tương đối có giá trị")
        duong_dan = Path(gia_tri)
        if duong_dan.anchor:
            self._bao_loi(f"{khoa} phải là đường dẫn tương đối")
        return self.THU_MUC_GOC / duong_dan

    @property
    def vung(self) -> list[dict]:
        """Trả danh sách vùng với tọa độ và trọng số dân số từ YAML."""
        return self.lay("vung")

    def _doc_yaml(self) -> dict:
        """Đọc YAML và kiểm tra dữ liệu cấp cao nhất là một bảng khóa–giá trị."""
        try:
            with self.tep.open(encoding="utf-8") as tep:
                du_lieu = yaml.safe_load(tep)
        except (OSError, ValueError, yaml.YAMLError) as loi:
            raise LoiDuLieu(f"Không đọc được cấu hình {self.tep}: {loi}") from loi

        if not isinstance(du_lieu, dict):
            self._bao_loi("Cấu hình phải là một bảng khóa–giá trị YAML")
        return du_lieu

    def _lay_ngay(self, khoa: str) -> date:
        """Đọc giá trị ngày theo khóa và báo lỗi nếu ngày không hợp lệ."""
        gia_tri = self.lay(khoa)
        if type(gia_tri) is date:
            return gia_tri
        thong_bao = f"{khoa} phải là ngày hợp lệ dạng YYYY-MM-DD"
        if not isinstance(gia_tri, str):
            self._bao_loi(thong_bao)

        try:
            ngay = date.fromisoformat(gia_tri)
        except ValueError as loi:
            raise LoiDuLieu(f"{self.tep}: {thong_bao}") from loi

        if ngay.isoformat() != gia_tri:
            self._bao_loi(thong_bao)
        return ngay

    def _kiem_tra_nhom(self) -> None:
        """Kiểm tra mã nhóm và ba mã số sinh viên phân biệt."""
        so_nhom = self.lay("nhom.so_nhom")
        self._lay_ma_hop_le("nhom.so_nhom", so_nhom, {"NN"})
        thanh_vien = self.lay("nhom.thanh_vien")
        if not isinstance(thanh_vien, list) or len(thanh_vien) != 3:
            self._bao_loi("nhom.thanh_vien phải có đủ ba MSSV")

        mssv_mau = {"MSSV1", "MSSV2", "MSSV3"}
        mssv_da_gap = set()
        for vi_tri, mssv in enumerate(thanh_vien):
            khoa = f"nhom.thanh_vien[{vi_tri}]"
            ma = self._lay_ma_hop_le(khoa, mssv, mssv_mau)
            mssv_da_gap.add(ma)

        if len(mssv_da_gap) != len(thanh_vien):
            self._bao_loi("nhom.thanh_vien phải gồm ba MSSV khác nhau")

    def _lay_ma_hop_le(self, khoa: str, gia_tri, ma_mau: set[str]) -> str:
        """Trả về mã đã bỏ khoảng trắng hai đầu và từ chối mã rỗng hoặc mã mẫu."""
        thong_bao = f"Cần điền giá trị thật cho {khoa}"
        if type(gia_tri) not in (str, int):
            self._bao_loi(thong_bao)

        ma = str(gia_tri).strip()
        ma_in_hoa = ma.upper()
        if not ma or ma_in_hoa == "TODO" or ma_in_hoa in ma_mau:
            self._bao_loi(thong_bao)
        return ma

    def _kiem_tra_vung(self) -> None:
        """Kiểm tra danh sách vùng và trọng số dân số dương, hữu hạn của từng vùng."""
        danh_sach = self.vung
        if not isinstance(danh_sach, list) or not danh_sach:
            self._bao_loi("vung phải là danh sách vùng có dữ liệu")
        for vi_tri, vung in enumerate(danh_sach):
            khoa = f"vung[{vi_tri}].dan_so_trieu"
            trong_so = self._lay_khoa(vung, "dan_so_trieu", khoa)
            if type(trong_so) not in (int, float) or not 0 < trong_so < float("inf"):
                self._bao_loi(f"{khoa} phải là số dương hữu hạn")

    def _lay_khoa(self, bang, khoa: str, duong_dan_khoa: str):
        """Lấy giá trị theo khóa hoặc báo lỗi kèm đường dẫn đầy đủ của khóa."""
        if not isinstance(bang, dict):
            self._bao_loi(f"Cần bảng khóa–giá trị để đọc {duong_dan_khoa}")
        if khoa not in bang:
            self._bao_loi(f"Thiếu khóa {duong_dan_khoa}")
        return bang[khoa]

    def _bao_loi(self, thong_bao: str):
        """Phát sinh LoiDuLieu kèm đường dẫn tệp cấu hình và mô tả lỗi."""
        raise LoiDuLieu(f"{self.tep}: {thong_bao}")
