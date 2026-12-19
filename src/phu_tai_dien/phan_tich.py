"""Phân tích bảng phụ tải theo giờ địa phương của Đức."""

import json
from collections.abc import Sequence
from typing import Any

import numpy as np
import pandas as pd

from .cau_hinh import CauHinh
from .lop_co_so import LoiDuLieu, NguonDuLieu


class BoPhanTich:
    """Tong hop phu tai theo gio va so sanh cac ky truoc va trong phong toa.

    Tham so:
        cau_hinh: cau hinh cua du an.

    Tra ve:
        Doi tuong BoPhanTich.

    Ngoai le:
        Khong co.
    """

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Luu cau hinh dung cho cac phep phan tich phu tai.

        Tham so:
            cau_hinh: cau hinh cua du an.

        Tra ve:
            None.

        Ngoai le:
            Khong co.
        """
        self.cau_hinh = cau_hinh

    def tong_hop(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Tinh phu tai trung binh theo nhom voi trong so bang nhau cho moi gio.

        Tham so:
            df: bang phu tai da ghep theo gio UTC.
            theo: danh sach ten cot dung de nhom, de trong de tinh tren toan bang.

        Tra ve:
            Bang phu_tai_mw trung binh cua tung nhom hoac mot dong trung binh toan bang.

        Ngoai le:
            ThieuCotError: khi df thieu phu_tai_mw hoac mot cot trong theo.
        """
        NguonDuLieu.kiem_tra_cot(df, [*theo, "phu_tai_mw"])
        if not theo:
            return df[["phu_tai_mw"]].mean().to_frame().T
        return df.groupby(theo, observed=True, as_index=False).agg(
            phu_tai_mw=("phu_tai_mw", "mean")
        )

    def _chenh_lech(self, df: pd.DataFrame, theo: list[str]) -> pd.DataFrame:
        """Tinh phu tai trung binh ngay lam viec tru ngay nghi va le theo tung nhom.

        Tham so:
            df: bang phu tai da ghep theo gio UTC.
            theo: danh sach ten cot dung de nhom, de trong de tinh tren toan bang.

        Tra ve:
            Bang trung binh hai nhom ngay va muc chenh lech tinh bang MW.

        Ngoai le:
            ThieuCotError: khi thieu cot nhom, nhom_ngay hoac phu_tai_mw.
        """
        trung_binh = self.tong_hop(df, [*theo, "nhom_ngay"])
        bang = trung_binh.pivot(index=theo, columns="nhom_ngay", values="phu_tai_mw")
        bang = bang.reindex(columns=["lam_viec", "nghi_le"])
        bang["chenh_lech_mw"] = bang["lam_viec"] - bang["nghi_le"]
        return bang.reset_index()

    def _gio_dinh(self, df: pd.DataFrame, cac_cot: Sequence[str]) -> pd.DataFrame:
        """Tim gio dat dinh pho bien nhat theo nam, mua va tung mua trong nam.

        Tham so:
            df: bang phu tai da ghep theo gio UTC.
            cac_cot: cac chi so can tim gio dinh.

        Tra ve:
            Bang gio dinh pho bien, giu ca cac gio dong hang.

        Ngoai le:
            KeyError: khi thieu cot hoac khoa du lieu can dung.
        """
        # Đồng đỉnh trong ngày lấy thời điểm sớm nhất. Khi hai giờ có cùng
        # số ngày đạt đỉnh, giữ cả hai để thể hiện đúng phân bố.
        ket_qua = []
        for cot in cac_cot:
            hop_le = df.dropna(subset=[cot])
            dinh = hop_le.loc[hop_le.groupby("ngay")[cot].idxmax()]
            for theo in (["nam"], ["mua_trong_nam"], ["nam", "mua_trong_nam"]):
                dem = dinh.groupby([*theo, "gio"], observed=True).size().rename("so_ngay")
                nhieu_nhat = dem.groupby(level=theo).transform("max")
                bang = dem[dem == nhieu_nhat].reset_index()
                ket_qua.append(bang.assign(chi_so=cot, pham_vi="_".join(theo)))
        return pd.concat(ket_qua, ignore_index=True)

    @staticmethod
    def ky_so_sanh(quy_tac: dict[str, Any]) -> tuple[pd.Timestamp, pd.Timestamp, pd.Timestamp]:
        """Tra ve ba moc bao gom ca ngay cuoi, voi hai ky dai bang nhau.

        Tham so:
            quy_tac: cau hinh ngay phong toa va ngay ket thuc ky so sanh.

        Tra ve:
            Ngay dau ky truoc, ngay phong toa va ngay cuoi ky sau, tinh ca hai dau.

        Ngoai le:
            LoiDuLieu: khi ky ket thuc truoc ngay phong toa.
            ValueError: khi ngay khong hop le.
        """
        moc = pd.Timestamp(quy_tac["ngay_phong_toa"])
        cuoi = pd.Timestamp(quy_tac["ket_thuc_ky"])
        if cuoi < moc:
            raise LoiDuLieu("Ngày kết thúc kỳ phải từ ngày phong tỏa trở đi")
        return moc - (cuoi - moc) - pd.Timedelta(days=1), moc, cuoi

    def _dai_dich(self, df: pd.DataFrame) -> tuple[pd.DataFrame, dict[str, Any]]:
        """So sanh phu tai giua hai ky va uoc luong tac dong co kiem soat nhu cau suoi.

        Tham so:
            df: bang phu tai da ghep theo gio UTC.

        Tra ve:
            Cap gom bang so sanh theo nam va tu dien thong ke hoi quy.

        Ngoai le:
            LoiDuLieu: khi ky ket thuc truoc ngay phong toa.
        """
        quy_tac = self.cau_hinh.lay("phan_tich.dai_dich")
        dau, moc, cuoi = self.ky_so_sanh(quy_tac)
        nam_dich = moc.year
        cac_nam = [nam_dich, *quy_tac["nam_doi_chung"]]
        # Một quan sát cho mỗi ngày làm việc. HDD dùng nhiệt độ ngày và
        # nhiệt độ cơ sở 18 °C nếu cấu hình không chỉ định giá trị khác.
        co_so = quy_tac.get("nhiet_do_co_so_hdd_c", 18.0)
        ngay = (
            df.loc[df["loai_ngay"].eq("lam_viec")]
            .groupby("ngay")[["phu_tai_mw", "nhiet_do_c"]]
            .mean()
            .dropna()
        )
        # Giữ ngày lịch tại Đức. Tháng 1 thuộc kỳ bắt đầu từ tháng 12 năm trước.
        ngay.index = ngay.index.tz_localize(None)
        cac_ky = []
        for nam in cac_nam:
            dich = pd.DateOffset(years=nam - nam_dich)
            ky = ngay.loc[dau + dich : cuoi + dich]
            cac_ky.append(ky.assign(nam=nam, trong=ky.index >= moc + dich))
        ngay = pd.concat(cac_ky)
        ngay["hdd"] = (co_so - ngay.nhiet_do_c).clip(lower=0)
        bang = (
            ngay.groupby(["nam", "trong"])
            .agg(phu_tai_mw=("phu_tai_mw", "mean"), so_ngay=("phu_tai_mw", "size"))
            .reset_index()
        )
        muc = bang.pivot(index="nam", columns="trong", values="phu_tai_mw")
        muc = muc.reindex(index=cac_nam, columns=[False, True])
        ty_le = (100 * muc[True] / muc[False].replace(0, np.nan)).dropna()
        thong_ke = {
            "nhiet_do_co_so_hdd_c": co_so,
            "did_hdd_mw": None,
            "ky_truoc": [str(dau.date()), str((moc - pd.Timedelta(days=1)).date())],
            "ky_trong": [str(moc.date()), str(cuoi.date())],
            "thay_doi_pct": {str(k): v - 100 for k, v in ty_le.items()},
            "ty_le_trong_tren_truoc_pct": {str(k): v for k, v in ty_le.items()},
        }
        if muc.isna().any().any():
            thong_ke["ghi_chu"] = "Thiếu ngày làm việc trong một kỳ hoặc năm so sánh."
            return bang, thong_ke
        # Hiệu ứng cố định theo năm, hiệu ứng kỳ và tương tác năm dịch × kỳ.
        thiet_ke = pd.get_dummies(ngay.nam, dtype=float)
        thiet_ke["trong"] = ngay.trong.astype(float)
        if ngay.hdd.nunique() > 1:
            thiet_ke["hdd"] = ngay.hdd
        tuong_tac = (ngay.nam.eq(nam_dich) & ngay.trong).astype(float)
        hang = np.linalg.matrix_rank(thiet_ke.to_numpy(dtype=float))
        thiet_ke["tuong_tac"] = tuong_tac
        he_so, _, hang_moi, _ = np.linalg.lstsq(
            thiet_ke.to_numpy(dtype=float), ngay.phu_tai_mw, rcond=None
        )
        if hang_moi > hang:
            thong_ke["did_hdd_mw"] = float(he_so[-1])
        else:
            thong_ke["ghi_chu"] = "Không tách được tương tác năm dịch và kỳ so sánh."
        return bang, thong_ke

    def phan_tich(self, df: pd.DataFrame) -> tuple[dict[str, pd.DataFrame], dict[str, Any]]:
        """Kiem tra du lieu theo gio roi tra ve cac bang phan tich va ban tom tat.

        Tham so:
            df: bang phu tai da ghep theo gio UTC.

        Tra ve:
            Cap gom tu dien sau bang tong hop va tu dien tom tat ket qua.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc.
            LoiDuLieu: khi bang rong, moc UTC sai hoac trung, hay ky so sanh khong hop le.
        """
        cac_cot = self.cau_hinh.lay("phan_tich.cot_dinh")
        NguonDuLieu.kiem_tra_cot(
            df,
            [
                "thoi_diem_utc",
                "gio",
                "nam",
                "nhom_nhiet_do",
                "nhiet_do_c",
                "mua_trong_nam",
                "loai_ngay",
                *cac_cot,
            ],
        )
        if df.empty:
            raise LoiDuLieu("Bảng phụ tải theo giờ rỗng")
        utc = pd.to_datetime(df.thoi_diem_utc, utc=True, errors="coerce")
        if utc.isna().any() or utc.duplicated().any():
            raise LoiDuLieu("thoi_diem_utc phải có giá trị hợp lệ và duy nhất cho mỗi giờ")
        gio = utc.dt.tz_convert(self.cau_hinh.lay("thoi_gian.mui_gio_hien_thi"))
        bang = df.assign(
            ngay=gio.dt.normalize(),
            thoi_diem_utc=utc,
            nhom_ngay=df.loai_ngay.replace({"le": "nghi_le", "cuoi_tuan": "nghi_le"}),
        )
        bang = bang.sort_values("thoi_diem_utc").reset_index(drop=True)
        dai_dich, thong_ke = self._dai_dich(bang)
        cac_bang = {
            "nhip_ngay": self.tong_hop(bang, ["gio", "nhom_nhiet_do", "loai_ngay"]),
            "phu_tai_theo_mua": self.tong_hop(bang, ["mua_trong_nam"]),
            "chenh_lech_nhiet_do": self._chenh_lech(bang, ["nhom_nhiet_do"]),
            "chenh_lech_gio_mua": self._chenh_lech(bang, ["gio", "mua_trong_nam"]),
            "gio_dinh": self._gio_dinh(bang, cac_cot),
            "dai_dich": dai_dich,
        }
        tb = bang.groupby("nhom_ngay").phu_tai_mw.mean()
        chenh = tb.get("lam_viec", np.nan) - tb.get("nghi_le", np.nan)
        tom_tat = {
            ten: json.loads(b.to_json(orient="records", double_precision=12))
            for ten, b in cac_bang.items()
        }
        tom_tat.update(
            so_dong_sach=len(bang),
            thong_ke_dai_dich=thong_ke,
            chenh_lech_chung_mw=float(chenh) if pd.notna(chenh) else None,
        )
        tom_tat["ket_luan"] = self._ket_luan(cac_bang, thong_ke)
        return cac_bang, tom_tat

    @staticmethod
    def _ket_luan(bang: dict[str, pd.DataFrame], thong_ke: dict[str, Any]) -> list[str]:
        """Dien giai ket qua phan tich va thong ke dai dich.

        Tham so:
            bang: tu dien cac bang tong hop tu BoPhanTich.phan_tich.
            thong_ke: thong ke ve anh huong cua dai dich.

        Tra ve:
            Danh sach cau dien giai ket qua phan tich.

        Ngoai le:
            KeyError: khi thieu cot hoac khoa du lieu can dung.
        """
        cau = []
        ten_nhom = {"ret_dam": "rét đậm", "mat": "mát", "on_hoa": "ôn hòa", "nong": "nóng"}
        nhip = bang["nhip_ngay"].query("loai_ngay == 'lam_viec'")
        for nhom, du_lieu in nhip.groupby("nhom_nhiet_do", observed=True):
            muc = du_lieu.phu_tai_mw.max()
            cac_gio = du_lieu.loc[du_lieu.phu_tai_mw.eq(muc), "gio"]
            if not cac_gio.empty:
                gio = ", ".join(str(int(g)) for g in cac_gio)
                cau.append(
                    f"Vào ngày làm việc thuộc nhóm {ten_nhom.get(nhom, nhom)}, "
                    f"phụ tải trung bình cao nhất ở giờ {gio} ({muc:.1f} MW)."
                )
        for dong in bang["chenh_lech_nhiet_do"].dropna().itertuples():
            nhom = ten_nhom.get(dong.nhom_nhiet_do, dong.nhom_nhiet_do)
            cau.append(
                f"Ở nhóm {nhom}, phụ tải ngày làm việc trừ ngày nghỉ/lễ "
                f"trung bình là {dong.chenh_lech_mw:+.1f} MW."
            )
        theo_nam = bang["gio_dinh"].query("pham_vi == 'nam'")
        for (chi_so, nam), nhom in theo_nam.groupby(["chi_so", "nam"]):
            ten = {"phu_tai_mw": "phụ tải", "phu_tai_du_mw": "phụ tải dư"}.get(chi_so, chi_so)
            gio = ", ".join(str(int(g)) for g in nhom.gio)
            cau.append(
                f"Năm {int(nam)}, giờ đỉnh {ten} thường gặp nhất là {gio} h "
                f"({int(nhom.so_ngay.iloc[0])} ngày cho mỗi giờ nêu trên)."
            )
        did = thong_ke["did_hdd_mw"]
        if did is not None:
            cau.append(
                f"Chênh lệch kép về phụ tải ngày làm việc sau khi tính đến "
                f"độ lạnh là {did:+.1f} MW."
            )
        else:
            cau.append(thong_ke["ghi_chu"])
        return cau

    def tra_loi_cau_hoi(self, df: pd.DataFrame) -> dict[str, object]:
        """Tra ve phan tom tat ket qua phan tich phu tai theo gio.

        Tham so:
            df: bang phu tai da ghep theo gio UTC.

        Tra ve:
            Tu dien gom so dong, cac bang ket qua, thong ke dai dich va ket luan.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc.
            LoiDuLieu: khi bang rong, moc UTC sai hoac trung, hay ky so sanh khong hop le.
        """
        return self.phan_tich(df)[1]
