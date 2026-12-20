"""Biểu đồ phụ tải vẽ bằng Agg, dùng được trên máy không có màn hình."""

from pathlib import Path

import numpy as np
import pandas as pd
from matplotlib import dates as mdates
from matplotlib.axes import Axes
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from .cau_hinh import CauHinh
from .phan_tich import BoPhanTich

MUA = {"xuan": "Xuân", "he": "Hạ", "thu": "Thu", "dong": "Đông"}
NHIET = {"ret_dam": "Rét đậm", "mat": "Mát", "on_hoa": "Ôn hòa", "nong": "Nóng"}
XANH, CAM, LUC = "#205493", "#c95020", "#008473"


class BoVeBieuDo:
    """Ve va luu bieu do phu tai dien theo cau hinh cua du an.

    Tham so:
        cau_hinh: cau hinh cua du an.

    Tra ve:
        Doi tuong BoVeBieuDo.

    Ngoai le:
        Khong co.
    """

    def __init__(self, cau_hinh: CauHinh) -> None:
        """Luu cau hinh dung de phan tich du lieu va xuat anh.

        Tham so:
            cau_hinh: cau hinh cua du an.

        Tra ve:
            None.

        Ngoai le:
            Khong co.
        """
        self.cau_hinh = cau_hinh

    def ve_bieu_do(self, df: pd.DataFrame, thu_muc_ra: str | Path) -> list[Path]:
        """Phan tich du lieu theo gio, luu bieu do va tra ve duong dan cac anh.

        Tham so:
            df: bang phu tai da ghep theo gio UTC.
            thu_muc_ra: thu muc luu anh, se duoc tao neu chua co.

        Tra ve:
            Danh sach duong dan cua 11 anh da luu.

        Ngoai le:
            ThieuCotError: khi thieu cot bat buoc.
            LoiDuLieu: khi bang rong, moc UTC sai hoac trung, hay ky so sanh khong hop le.
            OSError: khi khong the tao thu muc hoac ghi tep.
        """
        cac_bang, _ = BoPhanTich(self.cau_hinh).phan_tich(df)
        return self.ve_tu_bang(cac_bang, thu_muc_ra, df)

    def ve_tu_bang(
        self, bang: dict[str, pd.DataFrame], thu_muc_ra: str | Path, df: pd.DataFrame | None = None
    ) -> list[Path]:
        """Ve tu cac bang tong hop va bo sung nam hinh neu co du lieu theo gio.

        Tham so:
            bang: tu dien cac bang tong hop tu BoPhanTich.phan_tich.
            thu_muc_ra: thu muc luu anh, se duoc tao neu chua co.
            df: bang theo gio tuy chon de ve them nam bieu do.

        Tra ve:
            Duong dan cua sau anh tong hop va nam anh bo sung neu co df.

        Ngoai le:
            KeyError: khi thieu cot hoac khoa du lieu can dung.
            OSError: khi khong the tao thu muc hoac ghi tep.
        """
        thu_muc = Path(thu_muc_ra)
        thu_muc.mkdir(parents=True, exist_ok=True)
        cau_hinh = self.cau_hinh.lay("bieu_do")
        kich_thuoc = (cau_hinh["rong_inch"], cau_hinh["cao_inch"])
        tep_anh = []

        # Mỗi tên ảnh tương ứng với một hàm vẽ và một bảng dữ liệu.
        bieu_do = [
            ("nhip_ngay", self._nhip_ngay, bang["nhip_ngay"]),
            ("gio_dinh", self._gio_dinh, bang["gio_dinh"]),
            ("chenh_lech_nhiet_do", self._chenh_lech, bang["chenh_lech_nhiet_do"]),
            ("dai_dich", self._dai_dich, bang["dai_dich"]),
            ("chenh_lech_gio_mua", self._ban_do_gio, bang["chenh_lech_gio_mua"]),
            ("phu_tai_theo_mua", self._theo_mua, bang["phu_tai_theo_mua"]),
        ]
        if df is not None:
            bieu_do.extend([
                ("nhiet_do_phu_tai", self._nhiet_do, df),
                ("phu_tai_du", self._phu_tai_du, df),
                ("xu_huong_thang", self._xu_huong, df),
                ("phan_bo_phu_tai", self._phan_bo, df),
                ("tuong_quan_thoi_tiet", self._tuong_quan, df),
            ])

        for ten, ham_ve, du_lieu in bieu_do:
            # Dựng khung, vẽ lên các ô, rồi lưu ảnh theo đuôi tệp.
            fig = Figure(figsize=kich_thuoc, layout="constrained")
            FigureCanvasAgg(fig)
            ham_ve(fig, du_lieu)
            tep = thu_muc / f"{ten}.{cau_hinh['dinh_dang']}"
            fig.savefig(tep, dpi=cau_hinh["dpi"])
            tep_anh.append(tep)
        return tep_anh

    def _nhip_ngay(self, hinh: Figure, bang: pd.DataFrame) -> None:
        """Ve phu tai trung binh theo gio cho tung loai ngay va nhom nhiet do.

        Tham so:
            hinh: doi tuong Figure dung de ve.
            bang: bang du lieu can xu ly.

        Tra ve:
            None.

        Ngoai le:
            KeyError: khi thieu cot hoac khoa du lieu can dung.
        """
        # Một hàng, ba ô dùng chung thang đo phụ tải.
        axs = hinh.subplots(1, 3, sharey=True)
        loai = {"lam_viec": "Ngày làm việc", "cuoi_tuan": "Cuối tuần", "le": "Ngày lễ"}
        for i, ma in enumerate(loai):
            ax = axs[i]
            nhom = bang[bang["loai_ngay"] == ma]

            # Mỗi đường là một nhóm nhiệt độ. Giờ thiếu giữ NaN để ngắt đường.
            for nhiet_do, du_lieu in nhom.groupby("nhom_nhiet_do", observed=True):
                phu_tai = du_lieu.set_index("gio")["phu_tai_mw"]
                duong = phu_tai.reindex(range(24))
                ten = NHIET.get(nhiet_do, nhiet_do)
                ax.plot(duong.index, duong, marker=".", label=ten)

            ax.set_title(loai[ma])
            ax.set_xlabel("Giờ địa phương (h)")
            ax.set_xticks([0, 6, 12, 18, 23])
            if ax.lines:
                ax.legend(fontsize="small")

        axs[0].set_ylabel("Phụ tải trung bình (MW)")
        hinh.suptitle("Nhịp tiêu thụ điện theo nhóm nhiệt độ")

    def _gio_dinh(self, hinh: Figure, bang: pd.DataFrame) -> None:
        """Ve gio dinh pho bien cua phu tai va phu tai du theo mua va nam.

        Tham so:
            hinh: doi tuong Figure dung de ve.
            bang: bang du lieu can xu ly.

        Tra ve:
            None.

        Ngoai le:
            KeyError: khi thieu cot hoac khoa du lieu can dung.
        """
        axs = hinh.subplots(2, 1, sharex=True)
        chi_so = {"phu_tai_mw": "Phụ tải", "phu_tai_du_mw": "Phụ tải dư"}
        theo_mua = bang[bang["pham_vi"] == "nam_mua_trong_nam"]
        for i, cot in enumerate(chi_so):
            ax = axs[i]
            du_lieu = theo_mua[theo_mua["chi_so"] == cot]
            for mua, nhom in du_lieu.groupby("mua_trong_nam", observed=True):
                ax.scatter(nhom["nam"], nhom["gio"], label=MUA.get(mua, mua))

            ax.set_title(chi_so[cot])
            ax.set_ylabel("Giờ đỉnh (h)")
            ax.set_ylim(-1, 24)
            if not du_lieu.empty:
                ax.legend(ncol=4)

        axs[1].set_xticks(sorted(theo_mua["nam"].unique()))
        axs[1].set_xlabel("Năm")
        hinh.suptitle("Giờ đạt đỉnh thường gặp nhất trong ngày theo mùa và năm")

    def _chenh_lech(self, hinh: Figure, bang: pd.DataFrame) -> None:
        """Ve chenh lech phu tai giua ngay lam viec va ngay nghi theo nhom nhiet do.

        Tham so:
            hinh: doi tuong Figure dung de ve.
            bang: bang du lieu can xu ly.

        Tra ve:
            None.

        Ngoai le:
            KeyError: khi thieu cot hoac khoa du lieu can dung.
        """
        ax = hinh.subplots()
        nhom = bang.dropna(subset=["chenh_lech_mw"])
        ten = nhom["nhom_nhiet_do"].replace(NHIET)
        ax.bar(ten, nhom["chenh_lech_mw"], color=XANH, label="Ngày làm việc trừ ngày nghỉ/lễ")
        ax.axhline(0, color="grey", linewidth=0.8)
        ax.set_title("Chênh lệch phụ tải theo nhóm nhiệt độ")
        ax.set_ylabel("Chênh lệch (MW)")
        ax.set_xlabel("Nhóm nhiệt độ")
        ax.legend()

    def _dai_dich(self, hinh: Figure, bang: pd.DataFrame) -> None:
        """So sanh phu tai ngay lam viec truoc va trong ky phong toa qua cac nam.

        Tham so:
            hinh: doi tuong Figure dung de ve.
            bang: bang du lieu can xu ly.

        Tra ve:
            None.

        Ngoai le:
            KeyError: khi thieu cot hoac khoa du lieu can dung.
        """
        ax = hinh.subplots()
        for nam, nhom in bang.groupby("nam"):
            ax.plot(nhom.trong.astype(int), nhom.phu_tai_mw, "o-", label=f"{nam}–{nam + 1}")
        dau, moc, cuoi = BoPhanTich.ky_so_sanh(self.cau_hinh.lay("phan_tich.dai_dich"))
        truoc = moc - pd.Timedelta(days=1)
        ax.set_title(f"Phụ tải ngày làm việc quanh đợt phong tỏa {moc:%d/%m/%Y}")
        ax.set_ylabel("Phụ tải trung bình (MW)")
        ax.set_xticks(
            [0, 1], [f"Trước · {dau:%d/%m} – {truoc:%d/%m}", f"Trong · {moc:%d/%m} – {cuoi:%d/%m}"]
        )
        ax.margins(x=0.24)
        if bang.empty:
            ax.text(
                0.5, 0.5, "Chưa có dữ liệu trong hai kỳ", ha="center", transform=ax.transAxes
            )
        else:
            ax.legend(title="Kỳ", loc="center left", bbox_to_anchor=(1, 0.5))

    @staticmethod
    def _truc(hinh: Figure, tieu_de: str, x: str, y: str) -> Axes:
        """Tao he truc voi tieu de, don vi va luoi ngang chung.

        Tham so:
            hinh: doi tuong Figure dung de ve.
            tieu_de: tieu de bieu do.
            x: nhan truc hoanh.
            y: nhan truc tung.

        Tra ve:
            He truc da dat tieu de, nhan va luoi.

        Ngoai le:
            Khong co.
        """
        ax = hinh.subplots()
        ax.set_xlabel(x)
        ax.set_ylabel(y)
        ax.set_title(tieu_de, loc="left", weight="bold", pad=14)
        ax.spines[["top", "right"]].set_visible(False)
        ax.set_axisbelow(True)
        ax.grid(axis="y", color="#e2e8f0")
        return ax

    def _ban_do_gio(self, hinh: Figure, bang: pd.DataFrame) -> None:
        """To mau muc chenh lech ngay lam viec tru ngay nghi theo mua va gio.

        Tham so:
            hinh: doi tuong Figure dung de ve.
            bang: bang du lieu can xu ly.

        Tra ve:
            None.

        Ngoai le:
            KeyError: khi thieu cot hoac khoa du lieu can dung.
        """
        luoi = bang.pivot(index="mua_trong_nam", columns="gio", values="chenh_lech_mw")
        luoi = luoi.reindex(index=list(MUA), columns=range(24)) / 1000
        ax = hinh.subplots()
        am = luoi.min().min() < 0
        bien = max(1, luoi.abs().max().max())
        anh = ax.imshow(
            luoi,
            aspect="auto",
            cmap="RdBu_r" if am else "YlGnBu",
            vmin=-bien if am else 0,
            vmax=bien,
            interpolation="nearest",
        )
        ax.set_xticks(range(24))
        ax.set_yticks(range(4), MUA.values())
        ax.set_xlabel("Giờ địa phương")
        ax.set_title(
            "Chênh lệch phụ tải theo mùa và giờ • Ngày làm việc trừ ngày nghỉ/lễ",
            weight="bold",
            pad=14,
        )
        for i, hang in enumerate(luoi.to_numpy()):
            for j, gia_tri in enumerate(hang):
                if np.isfinite(gia_tri):
                    mau = "white" if abs(gia_tri) > bien * 0.58 else "#12263a"
                    ax.text(
                        j, i, f"{gia_tri:.1f}", ha="center", va="center", color=mau, fontsize=8
                    )
        hinh.colorbar(
            anh,
            ax=ax,
            orientation="horizontal",
            label="Chênh lệch trung bình (GW)",
            shrink=0.72,
            aspect=40,
        )

    def _theo_mua(self, hinh: Figure, bang: pd.DataFrame) -> None:
        """So sanh phu tai trung binh cua cac gio co du lieu trong tung mua.

        Tham so:
            hinh: doi tuong Figure dung de ve.
            bang: bang du lieu can xu ly.

        Tra ve:
            None.

        Ngoai le:
            KeyError: khi thieu cot hoac khoa du lieu can dung.
        """
        ax = self._truc(hinh, "Phụ tải trung bình theo mùa", "Mùa", "Phụ tải (GW)")
        tai = bang.set_index("mua_trong_nam").phu_tai_mw.reindex(list(MUA)).dropna() / 1000
        ten_mua = [MUA[m] for m in tai.index]
        cot = ax.bar(ten_mua, tai, width=0.58, color=XANH)
        ax.set_ylim(bottom=0)
        ax.bar_label(cot, fmt="%.2f", padding=5)
        ax.margins(y=0.16)

    def _nhiet_do(self, hinh: Figure, df: pd.DataFrame) -> None:
        """Ve tung gio quan sat va trung binh theo khoang 1 C co it nhat 24 mau.

        Tham so:
            hinh: doi tuong Figure dung de ve.
            df: bang phu tai da ghep theo gio UTC.

        Tra ve:
            None.

        Ngoai le:
            KeyError: khi thieu cot hoac khoa du lieu can dung.
        """
        ax = self._truc(
            hinh,
            "Nhiệt độ và phụ tải điện theo giờ",
            "Nhiệt độ (°C) • Đường trung bình theo từng 1 °C với ít nhất 24 giờ quan sát",
            "Phụ tải (GW)",
        )
        for lam_viec, ten, mau in [(False, "Ngày nghỉ/lễ", CAM), (True, "Ngày làm việc", XANH)]:
            nhom = df.loc[df.loai_ngay.eq("lam_viec") == lam_viec]
            if nhom.empty:
                continue
            tai = nhom.phu_tai_mw / 1000
            ax.scatter(nhom.nhiet_do_c, tai, color=mau, s=5, alpha=0.08, linewidths=0)
            nhiet = tai.groupby(nhom.nhiet_do_c.round()).agg(["mean", "count"])
            tb = nhiet["mean"].where(nhiet["count"] >= 24)
            ax.plot(tb.index, tb, color=mau, label=ten, linewidth=2.5)
        ax.legend()

    def _phu_tai_du(self, hinh: Figure, df: pd.DataFrame) -> None:
        """So sanh phu tai, phu tai du va dien mat troi trung binh theo gio.

        Tham so:
            hinh: doi tuong Figure dung de ve.
            df: bang phu tai da ghep theo gio UTC.

        Tra ve:
            None.

        Ngoai le:
            KeyError: khi thieu cot hoac khoa du lieu can dung.
        """
        ax = self._truc(
            hinh,
            "Phụ tải và sản lượng điện mặt trời trong ngày",
            "Giờ địa phương",
            "Công suất trung bình (GW)",
        )
        for cot, ten, mau in [
            ("phu_tai_mw", "Phụ tải", XANH),
            ("phu_tai_du_mw", "Phụ tải dư", CAM),
            ("dien_mat_troi_mw", "Điện mặt trời", LUC),
        ]:
            if cot in df:
                tb = df.groupby("gio")[cot].mean().reindex(range(24)) / 1000
                ax.plot(tb.index, tb, ".-", color=mau, label=ten, linewidth=2)
        ax.set_xticks(range(24))
        ax.margins(y=0.18)
        ax.legend(ncol=3, loc="upper center")

    def _xu_huong(self, hinh: Figure, df: pd.DataFrame) -> None:
        """Tinh trung binh theo thang dia phuong va de trong thang thieu du lieu.

        Tham so:
            hinh: doi tuong Figure dung de ve.
            df: bang phu tai da ghep theo gio UTC.

        Tra ve:
            None.

        Ngoai le:
            KeyError: khi thieu cot hoac khoa du lieu can dung.
        """
        gio = pd.to_datetime(df.thoi_diem_utc, utc=True)
        gio = gio.dt.tz_convert(self.cau_hinh.lay("thoi_gian.mui_gio_hien_thi"))
        tai = df.phu_tai_mw.set_axis(gio.dt.tz_localize(None)).resample("MS").mean() / 1000
        ax = self._truc(
            hinh, "Xu hướng phụ tải trung bình theo tháng", "Tháng quan sát", "Phụ tải (GW)"
        )
        ax.plot(tai.index, tai, ".-", color=XANH, linewidth=2)
        if len(tai) >= 24:
            ax.xaxis.set_major_locator(mdates.YearLocator())
            ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
            ax.xaxis.grid(True, color="#e2e8f0")
        else:
            ax.set_xticks(tai.index[::3], tai.index[::3].strftime("%m/%Y"))

    def _phan_bo(self, hinh: Figure, df: pd.DataFrame) -> None:
        """Ve trung vi, cac tu phan vi va ngoai le cua phu tai theo nhom nhiet do.

        Tham so:
            hinh: doi tuong Figure dung de ve.
            df: bang phu tai da ghep theo gio UTC.

        Tra ve:
            None.

        Ngoai le:
            KeyError: khi thieu cot hoac khoa du lieu can dung.
        """
        ax = self._truc(
            hinh,
            "Phân bố phụ tải theo nhóm nhiệt độ",
            "Nhóm nhiệt độ và số giờ quan sát",
            "Phụ tải (GW)",
        )
        mau = []
        nhan = []
        for ma, ten in NHIET.items():
            nhom = df[df["nhom_nhiet_do"] == ma]
            phu_tai = nhom["phu_tai_mw"].dropna() / 1000
            if not phu_tai.empty:
                mau.append(phu_tai)
                nhan.append(f"{ten}\n{len(phu_tai):,} giờ")

        if mau:
            ax.boxplot(
                mau,
                patch_artist=True,
                widths=0.48,
                boxprops=dict(facecolor="#bedbf3", edgecolor=XANH),
                medianprops=dict(color=CAM, linewidth=2.5),
                flierprops=dict(markersize=3, alpha=0.25),
            )
            ax.set_xticks(range(1, len(mau) + 1), nhan)

    def _tuong_quan(self, hinh: Figure, df: pd.DataFrame) -> None:
        """Tinh tuong quan Pearson theo cap va de trong he so khong xac dinh.

        Tham so:
            hinh: doi tuong Figure dung de ve.
            df: bang phu tai da ghep theo gio UTC.

        Tra ve:
            None.

        Ngoai le:
            KeyError: khi thieu cot hoac khoa du lieu can dung.
        """
        cot = {
            "phu_tai_mw": "Phụ tải",
            "nhiet_do_c": "Nhiệt độ",
            "do_am_pct": "Độ ẩm",
            "luong_mua_mm": "Lượng mưa",
            "may_che_phu_pct": "Mây che phủ",
            "buc_xa_wm2": "Bức xạ",
            "toc_do_gio_10m_kmh": "Tốc độ gió",
        }
        cac_cot = [k for k in cot if k in df]
        du_lieu = df[cac_cot].rename(columns=cot)
        he_so = du_lieu.corr(method="pearson", min_periods=2)
        ax = hinh.subplots()
        anh = ax.imshow(he_so, cmap="RdBu_r", vmin=-1, vmax=1)
        ax.set_xticks(range(len(he_so)), he_so.columns, rotation=25, ha="right")
        ax.set_yticks(range(len(he_so)), he_so.columns)
        ax.set_title("Tương quan giữa thời tiết và phụ tải theo giờ", weight="bold", pad=14)
        for (i, j), r in np.ndenumerate(he_so.to_numpy()):
            if np.isfinite(r):
                ax.text(
                    j,
                    i,
                    f"{r:.2f}",
                    ha="center",
                    va="center",
                    color="white" if abs(r) > 0.55 else "#12263a",
                )
        hinh.colorbar(anh, ax=ax, label="Hệ số Pearson", shrink=0.85)
