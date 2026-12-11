"""Thống kê mô tả trên giờ địa phương và so sánh các tuần làm việc."""

import json

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieu, NguonDuLieu


class BoPhanTich:
    def __init__(self, cau_hinh=None):
        self.cau_hinh = cau_hinh or CauHinh()

    @staticmethod
    def tong_hop(df, theo):
        NguonDuLieu.kiem_tra_cot(df, [*theo, "phu_tai_mw"])
        if not theo:
            return pd.DataFrame({"phu_tai_mw": [df.phu_tai_mw.mean()]})
        return df.groupby(theo, observed=True, as_index=False)["phu_tai_mw"].mean()

    @staticmethod
    def chenh_lech(df, theo):
        ngay = df.assign(nhom_ngay=np.where(df.loai_ngay.eq("lam_viec"), "lam_viec", "nghi_le"))
        bang = ngay.pivot_table(index=theo, columns="nhom_ngay", values="phu_tai_mw",
                                observed=True).reindex(columns=["lam_viec", "nghi_le"])
        return bang.assign(chenh_lech_mw=bang.lam_viec - bang.nghi_le).reset_index()

    def gio_dinh(self, df, theo):
        """Giờ xuất hiện nhiều nhất trong các đỉnh ngày, khi hòa chọn giờ sớm."""
        x = df.sort_values("thoi_diem_utc").reset_index(drop=True)
        ngay = x.thoi_diem_dia_phuong.dt.date
        ket_qua = []
        for cot in self.cau_hinh.lay("phan_tich.cot_dinh"):
            dinh = x.loc[x.groupby(ngay)[cot].idxmax(), [*theo, "gio"]]
            dem = dinh.value_counts([*theo, "gio"]).rename("so_ngay").reset_index()
            top = dem.sort_values(["so_ngay", "gio"], ascending=[False, True]).drop_duplicates(theo)
            ket_qua.append(top.assign(chi_so=cot))
        return pd.concat(ket_qua, ignore_index=True).sort_values([*theo, "chi_so"])

    def dai_dich(self, df):
        cfg = self.cau_hinh.lay("phan_tich.dai_dich")
        nam_dich = pd.Timestamp(cfg["ngay_phong_toa"]).year
        nam_chon = [nam_dich, *cfg["nam_doi_chung"]]
        ngay = df.loc[df.loai_ngay.eq("lam_viec")]
        ngay = ngay.groupby(ngay.thoi_diem_dia_phuong.dt.normalize())[
            ["phu_tai_mw", "nhiet_do_c"]].mean()
        iso = ngay.index.isocalendar()
        truoc = iso.week.between(*cfg["tuan_truoc"])
        trong = iso.week.between(*cfg["tuan_trong"])
        ngay = ngay.assign(nam=iso.year, sau=trong, hdd=(cfg["nhiet_do_co_so_hdd"] - ngay.nhiet_do_c).clip(lower=0))
        ngay = ngay.loc[iso.year.isin(nam_chon) & (truoc | trong)]
        bang = ngay.pivot_table(index="nam", columns="sau", values="phu_tai_mw").reindex(columns=[False, True])
        bang.columns = ["truoc_mw", "trong_mw"]
        bang["thay_doi_pct"] = 100 * (bang.trong_mw / bang.truoc_mw - 1)
        did = None
        if set(bang.dropna().index) == set(nam_chon):
            # Hồi quy trên ngày làm việc, hiệu ứng cố định theo năm và HDD theo ngày.
            nam = pd.get_dummies(ngay.nam, drop_first=True, dtype=float)
            nen = np.column_stack([np.ones(len(ngay)), nam, ngay.sau, ngay.hdd])
            tuong_tac = ngay.sau & ngay.nam.eq(nam_dich)
            mo_hinh = np.column_stack([nen, tuong_tac]).astype(float)
            if np.linalg.matrix_rank(mo_hinh) > np.linalg.matrix_rank(nen):
                did = float(np.linalg.lstsq(mo_hinh, ngay.phu_tai_mw, rcond=None)[0][-1])
        return bang.reset_index(), did

    def phan_tich(self, df):
        cot = ["thoi_diem_dia_phuong", "thoi_diem_utc", "phu_tai_mw", "nhiet_do_c",
               "gio", "nam", "mua_trong_nam", "loai_ngay", "nhom_nhiet_do",
               *self.cau_hinh.lay("phan_tich.cot_dinh")]
        NguonDuLieu.kiem_tra_cot(df, cot)
        if df.empty:
            raise LoiDuLieu("Không có giờ chung để phân tích")
        dai_dich, did = self.dai_dich(df)
        bang = {
            "nhip_ngay": self.tong_hop(df, ["gio", "nhom_nhiet_do", "loai_ngay"]),
            "theo_mua": self.tong_hop(df, ["mua_trong_nam"]),
            "chenh_theo_nhiet": self.chenh_lech(df, ["nhom_nhiet_do"]),
            "chenh_theo_gio_mua": self.chenh_lech(df, ["gio", "mua_trong_nam"]),
            "dinh_theo_nam": self.gio_dinh(df, ["nam"]),
            "dinh_theo_mua": self.gio_dinh(df, ["mua_trong_nam"]),
            "dinh_theo_nam_mua": self.gio_dinh(df, ["nam", "mua_trong_nam"]),
            "dai_dich": dai_dich,
        }
        lam_viec = df.loai_ngay.eq("lam_viec")
        chenh = df.loc[lam_viec, "phu_tai_mw"].mean() - df.loc[~lam_viec, "phu_tai_mw"].mean()
        tom_tat = {k: json.loads(v.to_json(orient="records")) for k, v in bang.items()}
        tom_tat.update(so_gio=len(df), chenh_lam_viec_nghi_mw=float(chenh) if pd.notna(chenh) else None,
                       did_hdd_mw=did)
        ket_luan = []
        if pd.notna(chenh):
            ket_luan.append(f"Phụ tải ngày làm việc trừ ngày nghỉ/lễ trung bình bằng {chenh:,.0f} MW.")
        if did is not None:
            ket_luan.append(f"Chênh lệch trong chênh lệch sau điều chỉnh HDD bằng {did:,.0f} MW.")
        tom_tat["ket_luan"] = ket_luan
        return bang, tom_tat


def tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
    return BoPhanTich.tong_hop(df, theo)


def tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]:
    return BoPhanTich().phan_tich(df)[1]
