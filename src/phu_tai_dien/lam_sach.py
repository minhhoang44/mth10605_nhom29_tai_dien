"""Làm sạch từng nguồn và tạo bảng phụ tải, thời tiết, lịch theo giờ."""

import logging

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieu, NguonDuLieu

UTC = "thoi_diem_utc"
MIEN_THOI_TIET = {
    "nhiet_do_c": (-40, 50),
    "nhiet_do_cam_nhan_c": (-50, 55),
    "do_am_pct": (0, 100),
    "luong_mua_mm": (0, None),
    "may_che_phu_pct": (0, 100),
    "buc_xa_wm2": (0, None),
    "thoi_gian_nang_giay": (0, 3600),
    "toc_do_gio_10m_kmh": (0, None),
    "toc_do_gio_100m_kmh": (0, None),
}


class BoLamSach:
    """Chuan hoa mot bang tho.

    Tham so:
        cau_hinh: cau hinh tuy chon, neu bo qua se doc cau_hinh.yaml.

    Tra ve:
        Doi tuong BoLamSach.

    Ngoai le:
        LoiDuLieu: khi cau hinh bi thieu hoac khong hop le.
    """

    def __init__(self, cau_hinh: CauHinh | None = None) -> None:
        """Khoi tao bo lam sach voi cau hinh duoc cung cap hoac cau hinh mac dinh.

        Tham so:
            cau_hinh: cau hinh tuy chon, neu bo qua se doc cau_hinh.yaml.

        Tra ve:
            None.

        Ngoai le:
            LoiDuLieu: khi cau hinh bi thieu hoac khong hop le.
        """
        self.cau_hinh = cau_hinh or CauHinh()

    def lam_sach(self, df: pd.DataFrame, nguon: str | None = None) -> pd.DataFrame:
        """Lam sach bang theo nguon va luu thong ke xu ly trong thuoc tinh attrs cua ket qua.

        Tham so:
            df: bang tho cua mot nguon phu tai, thoi tiet hoac ngay le.
            nguon: phu_tai, thoi_tiet hoac ngay_le, mac dinh tu nhan dien theo ten cot.

        Tra ve:
            Bang da chuan hoa kem thong ke trong attrs["thong_ke_lam_sach"].

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc.
            LoiDuLieu: khi cau hinh, moc thoi gian hoac ma bang khong hop le.
        """
        if nguon is None:
            if "time" in df or "bang" in df or "temperature_2m" in df:
                nguon = "thoi_tiet"
            elif "ngay" in df or "ten_ngay_le" in df:
                nguon = "ngay_le"
            else:
                nguon = "phu_tai"

        # Chỉ giữ các cột dùng trong dự án. Ví dụ: Load được đổi thành phu_tai_mw.
        ten_cot_moi = self.cau_hinh.lay(f"anh_xa_cot.{nguon}")
        cot_can_lay = list(ten_cot_moi)
        if nguon == "thoi_tiet":
            cot_can_lay.append("bang")
        NguonDuLieu.kiem_tra_cot(df, cot_can_lay, nguon)
        bang = df[cot_can_lay].copy().reset_index(drop=True)
        bang = bang.rename(columns=ten_cot_moi)
        thong_ke = {
            "gia_tri_thieu": 0,
            "ban_ghi_trung": 0,
            "kieu_sai": 0,
            "danh_muc_chuan_hoa": sum(cu != moi for cu, moi in ten_cot_moi.items()),
        }

        cot_moc = "ngay" if nguon == "ngay_le" else UTC
        thoi_gian_goc = bang[cot_moc]
        thoi_gian = pd.to_datetime(thoi_gian_goc, utc=True, errors="coerce", format="mixed")
        so_moc_loi = thoi_gian.isna().sum()
        if so_moc_loi > 0:
            raise LoiDuLieu(f"{nguon}: {so_moc_loi} giá trị {cot_moc} không hợp lệ")
        bang[cot_moc] = thoi_gian.dt.date if nguon == "ngay_le" else thoi_gian

        khoa = [cot_moc]
        if nguon == "thoi_tiet":
            ma_goc = bang["bang"]
            ma_bang = ma_goc.astype("string").str.strip().str.upper()
            ma_hop_le = [vung["ma"] for vung in self.cau_hinh.vung]
            if not ma_bang.isin(ma_hop_le).all():
                raise LoiDuLieu("thoi_tiet: mã bang thiếu hoặc ngoài danh sách cấu hình")
            thong_ke["danh_muc_chuan_hoa"] += int((ma_bang != ma_goc).sum())
            bang["bang"] = ma_bang
            # Hai bang có thể cùng đo lúc 08:00. Khóa phải gồm cả giờ và mã bang.
            khoa.append("bang")

        # Một dòng cần đổi kiểu ở nhiều cột cũng chỉ tính một lần.
        can_doi_gio = not pd.api.types.is_datetime64_any_dtype(thoi_gian_goc)
        dong_can_doi_kieu = pd.Series(can_doi_gio, index=bang.index)
        cot_so = []
        if nguon != "ngay_le":
            cot_so = [cot for cot in bang if cot not in khoa]
            for cot in cot_so:
                if not pd.api.types.is_numeric_dtype(bang[cot]):
                    dong_can_doi_kieu.loc[bang[cot].notna()] = True
                bang[cot] = pd.to_numeric(bang[cot], errors="coerce").astype(float)
        thong_ke["kieu_sai"] = int(dong_can_doi_kieu.sum())

        cach_giu = self.cau_hinh.lay("lam_sach.cach_xu_ly_trung")
        dong_trung = bang.duplicated(khoa, keep=cach_giu)
        thong_ke["ban_ghi_trung"] = int(dong_trung.sum())
        bang = bang.loc[~dong_trung].sort_values(khoa)

        if nguon != "ngay_le":
            so_phut = 15 if nguon == "phu_tai" else 60
            buoc = pd.Timedelta(minutes=so_phut)
            moc_dung_luoi = bang[UTC].dt.floor(buoc)
            if (bang[UTC] != moc_dung_luoi).any():
                raise LoiDuLieu(f"{nguon}: thời điểm lệch lưới {buoc}")

            if nguon == "phu_tai":
                bang = self._xu_ly_chuoi(bang, cot_so, buoc, thong_ke)
            elif not bang.empty:
                # Nội suy riêng từng bang để tránh dùng nhiệt độ bang này điền cho bang khác.
                cac_bang_sach = []
                for ma, du_lieu_bang in bang.groupby("bang"):
                    sach = self._xu_ly_chuoi(du_lieu_bang, cot_so, buoc, thong_ke)
                    sach["bang"] = ma
                    cac_bang_sach.append(sach)
                bang = pd.concat(cac_bang_sach).sort_values(khoa)

        bang = bang.reset_index(drop=True)
        bang.attrs["thong_ke_lam_sach"] = thong_ke
        return bang

    def _xu_ly_chuoi(
        self, bang: pd.DataFrame, cot_so: list[str], buoc: pd.Timedelta, thong_ke: dict[str, int]
    ) -> pd.DataFrame:
        """Xu ly chuoi phu tai ca nuoc hoac chuoi thoi tiet cua mot bang.

        Tham so:
            bang: bang du lieu can xu ly.
            cot_so: cac cot so can lam sach.
            buoc: khoang thoi gian giua hai moc lien tiep.
            thong_ke: tu dien duoc cap nhat so dong thieu.

        Tra ve:
            Bang da xu ly gia tri bat thuong va noi suy cac khoang thieu ngan.

        Ngoai le:
            Khong co.
        """
        # Nếu mất hẳn dòng 08:15, asfreq tạo lại mốc đó với các ô trống.
        du_lieu = bang.set_index(UTC)[cot_so].asfreq(buoc)
        du_lieu = du_lieu.replace([np.inf, -np.inf], np.nan)
        if "phu_tai_mw" in du_lieu:
            quy_tac = self.cau_hinh.lay("lam_sach.bat_thuong")
            cot = quy_tac["cot"]
            tai_toi_thieu = self.cau_hinh.lay("lam_sach.phu_tai_toi_thieu")
            tai = du_lieu[cot].where(du_lieu[cot] > tai_toi_thieu)

            # So từng số đo với trung vị của các mốc xung quanh nó.
            trung_vi = tai.rolling(quy_tac["cua_so_diem"], center=True).median()
            do_lech = (tai - trung_vi).abs()
            muc_cho_phep = trung_vi * quy_tac["nguong_phan_tram"] / 100
            bat_thuong = do_lech > muc_cho_phep
            du_lieu[cot] = tai.mask(bat_thuong)
            logging.getLogger(__name__).info(
                "Phụ tải lệch trung vị trượt: %d mốc", bat_thuong.sum()
            )
        else:
            for cot, (can_duoi, can_tren) in MIEN_THOI_TIET.items():
                du_lieu.loc[du_lieu[cot] < can_duoi, cot] = np.nan
                if can_tren is not None:
                    du_lieu.loc[du_lieu[cot] > can_tren, cot] = np.nan
            la_ban_ngay = du_lieu["ty_le_ban_ngay"]
            du_lieu["ty_le_ban_ngay"] = la_ban_ngay.where(la_ban_ngay.isin([0, 1]))

        dong_thieu = du_lieu.isna().any(axis=1)
        thong_ke["gia_tri_thieu"] += int(dong_thieu.sum())
        gio_toi_da = self.cau_hinh.lay("lam_sach.noi_suy_toi_da_gio")
        # Ba giờ tương ứng với 12 mốc phụ tải hoặc 3 mốc thời tiết.
        so_moc_toi_da = pd.Timedelta(hours=gio_toi_da) // buoc
        for cot in cot_so:
            chuoi = du_lieu[cot]
            thieu = chuoi.isna()
            if not thieu.any():
                continue

            # Ví dụ [10, NaN, NaN, 16] có mã nhóm [1, 1, 1, 2].
            # Nhóm đầu có hai mốc thiếu. Chỉ điền khi cả đoạn đủ ngắn.
            ma_nhom = chuoi.notna().cumsum()
            so_moc_thieu = thieu.groupby(ma_nhom).transform("sum")
            can_dien = thieu & (so_moc_thieu <= so_moc_toi_da)
            noi_suy = chuoi.interpolate(method="time", limit_area="inside")
            du_lieu.loc[can_dien, cot] = noi_suy.loc[can_dien]

        sach = du_lieu.dropna()
        logging.getLogger(__name__).info(
            "Loại %d dòng còn thiếu sau nội suy", len(du_lieu) - len(sach)
        )
        return sach.reset_index()


class BoGhepBang:
    """Nhan ba bang tho va tra mot dong cho moi gio UTC co du du lieu.

    Tham so:
        cau_hinh: cau hinh tuy chon, neu bo qua se doc cau_hinh.yaml.

    Tra ve:
        Doi tuong BoGhepBang.

    Ngoai le:
        LoiDuLieu: khi cau hinh bi thieu hoac khong hop le.
    """

    def __init__(self, cau_hinh: CauHinh | None = None) -> None:
        """Dung chung cau hinh cho buoc lam sach va buoc ghep bang.

        Tham so:
            cau_hinh: cau hinh tuy chon, neu bo qua se doc cau_hinh.yaml.

        Tra ve:
            None.

        Ngoai le:
            LoiDuLieu: khi cau hinh bi thieu hoac khong hop le.
        """
        self.bo_lam_sach = BoLamSach(cau_hinh)
        self.cau_hinh = self.bo_lam_sach.cau_hinh

    def ghep(
        self, phu_tai: pd.DataFrame, thoi_tiet: pd.DataFrame, ngay_le: pd.DataFrame
    ) -> pd.DataFrame:
        """Lam sach ba nguon va ghep phu tai, thoi tiet va lich theo tung gio UTC.

        Tham so:
            phu_tai: bang phu tai tho theo tung khoang 15 phut.
            thoi_tiet: bang thoi tiet tho theo gio cua tung bang.
            ngay_le: bang ngay le toan quoc.

        Tra ve:
            Bang theo gio UTC kem thong tin lich, nhom nhiet do va thong ke lam sach.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc.
            LoiDuLieu: khi cau hinh, moc thoi gian hoac ma bang khong hop le.
        """
        tai = self.bo_lam_sach.lam_sach(phu_tai, "phu_tai")
        tiet = self.bo_lam_sach.lam_sach(thoi_tiet, "thoi_tiet")
        lich = self.bo_lam_sach.lam_sach(ngay_le, "ngay_le")

        # Bốn số đo lúc 08:00, 08:15, 08:30, 08:45 tạo thành giá trị cho giờ 08:00.
        nhom_gio = tai.set_index(UTC).resample("h")
        du_bon_moc = nhom_gio.size() == 4
        tai_gio = nhom_gio.mean().loc[du_bon_moc]
        tiet_gio = self._thoi_tiet_theo_gio(tiet)

        cach_ghep = self.cau_hinh.lay("lam_sach.cach_ghep")
        bang = tai_gio.join(tiet_gio, how=cach_ghep, validate="1:1")
        gio_khong_co_cap = tai_gio.index.symmetric_difference(tiet_gio.index)
        logging.getLogger(__name__).info(
            "Phụ tải %d giờ, thời tiết %d giờ, không có cặp %d giờ, sau ghép %d giờ",
            len(tai_gio),
            len(tiet_gio),
            len(gio_khong_co_cap),
            len(bang),
        )
        bang = bang.reset_index()
        self._them_thong_tin_lich(bang, lich)

        # pd.cut xếp nhiệt độ vào nhóm theo cận trên, ví dụ 10 °C thuộc nhóm mát.
        nhom_nhiet = self.cau_hinh.lay("phan_tich.nhom_nhiet_do")
        cac_bien = [-np.inf] + [nhom["den"] for nhom in nhom_nhiet[:-1]] + [np.inf]
        ten_nhom = [nhom["ten"] for nhom in nhom_nhiet]
        phan_loai = pd.cut(bang["nhiet_do_c"], bins=cac_bien, labels=ten_nhom)
        bang["nhom_nhiet_do"] = phan_loai.astype("string")

        tong_thong_ke = tai.attrs["thong_ke_lam_sach"].copy()
        for nguon in (tiet, lich):
            for chi_tieu, so_luong in nguon.attrs["thong_ke_lam_sach"].items():
                tong_thong_ke[chi_tieu] += so_luong
        bang.attrs["thong_ke_lam_sach"] = tong_thong_ke
        return bang

    def _thoi_tiet_theo_gio(self, tiet: pd.DataFrame) -> pd.DataFrame:
        """Tinh trung binh thoi tiet ca nuoc, co tinh den dan so tung bang.

        Tham so:
            tiet: bang thoi tiet da lam sach theo tung bang.

        Tra ve:
            Bang thoi tiet trung binh co trong so theo tung gio UTC.

        Ngoai le:
            KeyError: khi thieu cot hoac khoa du lieu can dung.
        """
        dan_so = {vung["ma"]: vung["dan_so_trieu"] for vung in self.cau_hinh.vung}
        trong_so = tiet["bang"].map(dan_so)
        gio = tiet[UTC]
        so_do = tiet.drop(columns=["bang", UTC])

        # Tử số là tổng (số đo × dân số). Mẫu số chỉ tính các bang có mặt ở giờ đó.
        so_do_nhan_dan_so = so_do.mul(trong_so, axis=0)
        tong_theo_gio = so_do_nhan_dan_so.groupby(gio).sum()
        dan_so_theo_gio = trong_so.groupby(gio).sum()
        return tong_theo_gio.div(dan_so_theo_gio, axis=0)

    def _them_thong_tin_lich(self, bang: pd.DataFrame, lich: pd.DataFrame) -> None:
        """Bo sung nam, gio, mua va loai ngay truc tiep vao bang da ghep.

        Tham so:
            bang: bang du lieu can xu ly.
            lich: bang ngay le da lam sach.

        Tra ve:
            None.

        Ngoai le:
            KeyError: khi thieu cot hoac khoa du lieu can dung.
        """
        # Ghép theo UTC, nhưng tra ngày lễ theo lịch Đức vì hai nơi có thể khác ngày.
        mui_gio = self.cau_hinh.lay("thoi_gian.mui_gio_hien_thi")
        dia_phuong = bang[UTC].dt.tz_convert(mui_gio)
        bang.insert(1, "thoi_diem_dia_phuong", dia_phuong)
        bang["nam"] = dia_phuong.dt.year
        bang["gio"] = dia_phuong.dt.hour

        mua_theo_thang = {}
        for ten_mua, cac_thang in self.cau_hinh.lay("phan_tich.mua").items():
            for thang in cac_thang:
                mua_theo_thang[thang] = ten_mua
        bang["mua_trong_nam"] = dia_phuong.dt.month.map(mua_theo_thang)

        bang["la_ngay_le"] = dia_phuong.dt.date.isin(lich["ngay"])
        ngay_nghi = self.cau_hinh.lay("phan_tich.ngay_nghi_trong_tuan")
        cuoi_tuan = dia_phuong.dt.day_of_week.isin(ngay_nghi)
        bang["loai_ngay"] = "lam_viec"
        bang.loc[cuoi_tuan, "loai_ngay"] = "cuoi_tuan"
        # Gán sau cùng để một ngày lễ rơi vào thứ Bảy vẫn mang nhãn "le".
        bang.loc[bang["la_ngay_le"], "loai_ngay"] = "le"


def lam_sach(df: pd.DataFrame) -> pd.DataFrame:
    """Lam sach mot bang tho trong bo nho, tu nhan dien nguon theo ten cot.

    Tham so:
        df: bang tho cua mot nguon phu tai, thoi tiet hoac ngay le.

    Tra ve:
        Bang da chuan hoa kem thong ke trong attrs["thong_ke_lam_sach"].

    Ngoai le:
        ThieuCotError: khi thieu cot bat buoc.
        LoiDuLieu: khi cau hinh, moc thoi gian hoac ma bang khong hop le.
    """
    return BoLamSach().lam_sach(df)


def thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]:
    """Dem dong thieu, dong trung, dong can ep kieu va so ten/ma chuan hoa.

    Tham so:
        truoc: bang tho dung de tinh lai neu ket qua chua luu thong ke.
        sau: bang sau khi lam sach, co the chua thong ke trong attrs.

    Tra ve:
        Tu dien dem gia tri thieu, ban ghi trung, loi kieu va danh muc da chuan hoa.

    Ngoai le:
        ThieuCotError: khi thieu cot bat buoc.
        LoiDuLieu: khi cau hinh, moc thoi gian hoac ma bang khong hop le.
    """
    if "thong_ke_lam_sach" in sau.attrs:
        return dict(sau.attrs["thong_ke_lam_sach"])
    return dict(lam_sach(truoc).attrs["thong_ke_lam_sach"])
