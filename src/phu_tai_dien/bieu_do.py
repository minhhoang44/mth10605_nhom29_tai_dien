"""Biểu đồ phụ tải vẽ bằng Agg, dùng được trên máy không có màn hình."""

from pathlib import Path

import pandas as pd
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from .cau_hinh import CauHinh
from .phan_tich import BoPhanTich


class BoVeBieuDo:
    def __init__(self, cau_hinh: CauHinh):
        """Lưu cấu hình dùng để phân tích dữ liệu và xuất ảnh."""
        self.cau_hinh = cau_hinh

    def ve_bieu_do(self, df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
        """Phân tích dữ liệu theo giờ, lưu biểu đồ và trả về đường dẫn các ảnh."""
        cac_bang, _ = BoPhanTich(self.cau_hinh).phan_tich(df)
        return self.ve_tu_bang(cac_bang, thu_muc_ra)

    def ve_tu_bang(self, bang, thu_muc_ra):
        """Vẽ bốn biểu đồ từ các bảng phân tích và trả về danh sách tệp đã lưu."""
        thu_muc = Path(thu_muc_ra)
        thu_muc.mkdir(parents=True, exist_ok=True)
        cau_hinh = self.cau_hinh.lay("bieu_do")
        tep_anh = []
        for ten, ham in [("nhip_ngay", self._nhip_ngay), ("gio_dinh", self._gio_dinh),
                         ("chenh_lech_nhiet_do", self._chenh_lech), ("dai_dich", self._dai_dich)]:
            hinh = Figure(figsize=(cau_hinh["rong_inch"], cau_hinh["cao_inch"]), layout="constrained")
            FigureCanvasAgg(hinh)
            ham(hinh, bang[ten])
            tep = thu_muc / f"{ten}.{cau_hinh['dinh_dang']}"
            hinh.savefig(tep, dpi=cau_hinh["dpi"])
            tep_anh.append(tep)
        return tep_anh

    def _nhip_ngay(self, hinh, bang):
        """Vẽ phụ tải trung bình theo giờ cho từng loại ngày và nhóm nhiệt độ."""
        loai = {"lam_viec": "Ngày làm việc", "cuoi_tuan": "Cuối tuần", "le": "Ngày lễ"}
        for truc, (ma, ten) in zip(hinh.subplots(1, 3, sharey=True), loai.items()):
            nhom = bang.loc[bang.loai_ngay.eq(ma)]
            for nhiet_do, du_lieu in nhom.groupby("nhom_nhiet_do", observed=True):
                duong = du_lieu.set_index("gio").phu_tai_mw.reindex(range(24))
                truc.plot(duong.index, duong, ".-", label=nhiet_do)
            truc.set(title=ten, xlabel="Giờ địa phương (h)", xticks=[0, 6, 12, 18, 23])
            if not nhom.empty:
                truc.legend(fontsize="small")
        hinh.axes[0].set_ylabel("Phụ tải trung bình (MW)")
        hinh.suptitle("Nhịp tiêu thụ điện theo nhóm nhiệt độ")

    def _gio_dinh(self, hinh, bang):
        """Vẽ giờ đỉnh phổ biến của phụ tải và phụ tải dư theo mùa và năm."""
        for truc, cot, ten in zip(hinh.subplots(2, 1, sharex=True),
                                  ["phu_tai_mw", "phu_tai_du_mw"], ["Phụ tải", "Phụ tải dư"]):
            du_lieu = bang.loc[bang.chi_so.eq(cot) & bang.pham_vi.eq("nam_mua_trong_nam")]
            for mua, nhom in du_lieu.groupby("mua_trong_nam", observed=True):
                truc.scatter(nhom.nam, nhom.gio, label=mua)
            truc.set(title=ten, ylabel="Giờ đỉnh (h)", ylim=(-1, 24))
            if not du_lieu.empty:
                truc.legend(ncol=4)
                truc.set_xticks(sorted(du_lieu.nam.unique()))
        hinh.axes[-1].set_xlabel("Năm")
        hinh.suptitle("Giờ đạt đỉnh thường gặp nhất trong ngày theo mùa và năm")

    def _chenh_lech(self, hinh, bang):
        """Vẽ chênh lệch phụ tải giữa ngày làm việc và ngày nghỉ theo nhóm nhiệt độ."""
        truc = hinh.subplots()
        nhom = bang.dropna(subset=["chenh_lech_mw"])
        truc.bar(nhom.nhom_nhiet_do, nhom.chenh_lech_mw, label="Ngày làm việc trừ ngày nghỉ/lễ")
        truc.axhline(0, color="grey", linewidth=0.8)
        truc.set(title="Chênh lệch phụ tải theo nhóm nhiệt độ", ylabel="Chênh lệch (MW)",
                 xlabel="Nhóm nhiệt độ")
        truc.legend()

    def _dai_dich(self, hinh, bang):
        """So sánh phụ tải ngày làm việc trước và trong kỳ phong tỏa qua các năm."""
        truc = hinh.subplots()
        for nam, nhom in bang.groupby("nam"):
            truc.plot(nhom.trong.astype(int), nhom.phu_tai_mw, "o-", label=str(nam))
        truc.set(title="Phụ tải ngày làm việc trong hai kỳ so sánh",
                 ylabel="Phụ tải trung bình (MW)", xlabel="Kỳ so sánh")
        truc.set_xticks([0, 1], ["Trước phong tỏa", "Cùng kỳ phong tỏa"])
        if bang.empty:
            truc.text(0.5, 0.5, "Chưa có dữ liệu trong hai kỳ", ha="center", transform=truc.transAxes)
        else:
            truc.legend(title="Năm")
