"""Xuất hình PNG trong môi trường ngoại tuyến, kể cả máy không có màn hình."""

from pathlib import Path

import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from .phan_tich import BoPhanTich

NHAN = {"ret_dam": "Rét đậm", "mat": "Mát", "on_hoa": "Ôn hòa", "nong": "Nóng",
        "dong": "Đông", "xuan": "Xuân", "he": "Hè", "thu": "Thu",
        "phu_tai_mw": "Phụ tải", "phu_tai_du_mw": "Phụ tải dư"}


class BoVeBieuDo:
    def __init__(self, cau_hinh=None):
        self.phan_tich = BoPhanTich(cau_hinh)
        self.cfg = self.phan_tich.cau_hinh.lay("bieu_do")

    def ve(self, df, thu_muc_ra, bang=None):
        if bang is None:
            bang, _ = self.phan_tich.phan_tich(df)
        thu_muc_ra = Path(thu_muc_ra)
        thu_muc_ra.mkdir(parents=True, exist_ok=True)
        tep = []

        def tao():
            hinh = Figure(figsize=(self.cfg["rong_inch"], self.cfg["cao_inch"]), layout="constrained")
            FigureCanvasAgg(hinh)
            return hinh

        def luu(hinh, ten):
            dich = thu_muc_ra / f"{ten}.{self.cfg['dinh_dang']}"
            hinh.savefig(dich, dpi=self.cfg["dpi"])
            tep.append(dich)

        hinh = tao()
        for truc, nghi in zip(hinh.subplots(1, 2, sharey=True), [False, True]):
            ngay = df.loc[df.loai_ngay.ne("lam_viec") == nghi]
            for ten, nhom in ngay.groupby("nhom_nhiet_do", observed=True):
                tb = nhom.groupby("gio").phu_tai_mw.mean()
                truc.plot(tb.index, tb.values, label=NHAN.get(ten, ten))
            truc.set(title="Ngày nghỉ/lễ" if nghi else "Ngày làm việc", xlabel="Giờ địa phương",
                     ylabel="Phụ tải trung bình (MW)", xlim=(0, 23))
            if truc.lines:
                truc.legend()
        hinh.suptitle("Nhịp tiêu thụ điện theo nhóm nhiệt độ")
        luu(hinh, "nhip_ngay")

        hinh = tao()
        for truc, cot, ten in zip(hinh.subplots(1, 2, sharey=True), ["nam", "mua_trong_nam"], ["Năm", "Mùa"]):
            dinh = bang["dinh_theo_nam" if cot == "nam" else "dinh_theo_mua"]
            for chi_so, nhom in dinh.groupby("chi_so"):
                truc.plot([NHAN.get(x, str(x)) for x in nhom[cot]], nhom.gio, "o-", label=NHAN[chi_so])
            truc.set(xlabel=ten, ylabel="Giờ địa phương", ylim=(-0.5, 23.5))
            truc.legend()
        hinh.suptitle("Giờ đỉnh ngày xuất hiện thường xuyên nhất")
        luu(hinh, "gio_dinh")

        hinh = tao()
        truc = hinh.subplots()
        chenh = bang["chenh_theo_nhiet"].dropna()
        truc.bar([NHAN.get(x, x) for x in chenh.nhom_nhiet_do], chenh.chenh_lech_mw,
                 label="Ngày làm việc trừ ngày nghỉ/lễ")
        truc.set(title="Chênh lệch phụ tải theo nhóm nhiệt độ", xlabel="Nhóm nhiệt độ", ylabel="Chênh lệch (MW)")
        truc.legend()
        luu(hinh, "chenh_lech")

        hinh = tao()
        truc = hinh.subplots()
        dich = bang["dai_dich"]
        for cot, ten in [("truoc_mw", "Trước"), ("trong_mw", "Trong kỳ so sánh")]:
            truc.plot(dich.nam.astype(str), dich[cot], "o-", label=ten)
        truc.set(title="Phụ tải ngày làm việc trong hai kỳ so sánh", xlabel="Năm", ylabel="Phụ tải trung bình (MW)")
        truc.legend()
        luu(hinh, "dai_dich")
        return tep


def ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
    return BoVeBieuDo().ve(df, thu_muc_ra)
