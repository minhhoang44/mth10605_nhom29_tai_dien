"""Dashboard tương tác cho dữ liệu phụ tải theo giờ của nhóm 29."""

from math import ceil, floor
from pathlib import Path
from typing import Any

import pandas as pd
import plotly.express as px
import streamlit as st
from plotly.graph_objects import Figure

from src.phu_tai_dien.bieu_do import MUA, NHIET
from src.phu_tai_dien.cau_hinh import CauHinh
from src.phu_tai_dien.phan_tich import BoPhanTich

NGAY = {"lam_viec": "Ngày làm việc", "cuoi_tuan": "Cuối tuần", "le": "Ngày lễ"}
MAU = ["#087e78", "#ec803c", "#4266be", "#995ca2", "#799b32"]
TRANG = [
    "Tổng quan",
    "Phụ tải",
    "Nhiệt độ",
    "Năng lượng tái tạo",
    "COVID-19",
    "Dữ liệu",
    "Giới thiệu",
]
NHAN = {
    "gio": "Giờ địa phương",
    "nam": "Năm",
    "mua_trong_nam": "Mùa",
    "nhiet_do_c": "Nhiệt độ (°C)",
    "nhom_nhiet_do": "Nhóm nhiệt độ",
    "loai_ngay": "Loại ngày",
    "GW": "Phụ tải (GW)",
    "thang": "Tháng",
}


def doc_bang(tep: Path, sua_luc: int, mui_gio: str) -> pd.DataFrame:
    """Doc lai CSV khi tep thay doi va chuyen gio UTC sang gio Duc.

    Tham so:
        tep: duong dan tep CSV.
        sua_luc: thoi diem sua tep dung de lam moi bo nho dem.
        mui_gio: mui gio dia phuong dung de tinh ngay.

    Tra ve:
        Bang theo gio co them ngay dia phuong va phu tai tinh bang GW.

    Ngoai le:
        OSError: khi khong doc duoc tep.
        ValueError: khi du lieu CSV hoac thoi gian khong hop le.
    """
    # Streamlit dung sua_luc trong khoa bo nho dem truoc khi goi ham.
    del sua_luc
    df = pd.read_csv(tep)
    df["ngay"] = pd.to_datetime(df.thoi_diem_utc, utc=True).dt.tz_convert(mui_gio).dt.normalize()
    df["GW"] = df.phu_tai_mw / 1000
    return df


def dat_lai() -> None:
    """Xoa lua chon loc va giu nguyen trang dang xem.

    Tham so:
        Khong co.

    Tra ve:
        None.

    Ngoai le:
        Khong co.
    """
    for khoa in ("nam", "mua", "ngay", "nhiet"):
        st.session_state.pop(khoa, None)


def loc(df: pd.DataFrame, quy_tac: dict[str, Any] | None = None) -> pd.DataFrame:
    """Loc theo nam, mua, loai ngay va nhiet do, bo qua danh sach trong.

    Tham so:
        df: bang phu tai da ghep theo gio UTC.
        quy_tac: quy tac tuy chon de loc ngay lam viec theo ky phong toa.

    Tra ve:
        Cac dong thoa man bo loc tren thanh ben.

    Ngoai le:
        LoiDuLieu: khi ky ket thuc truoc ngay phong toa.
    """
    with st.sidebar:
        st.divider()
        st.subheader("Bộ lọc")
        a, b = floor(df.nhiet_do_c.min()), ceil(df.nhiet_do_c.max())
        cot_nam = "nam"
        if quy_tac:
            dau, moc, cuoi = BoPhanTich.ky_so_sanh(quy_tac)
            df = df.loc[df.loai_ngay.eq("lam_viec")].copy()
            ngay = df.ngay.dt.tz_localize(None)
            df["nam_ky"] = pd.NA
            for nam_ky in [moc.year, *quy_tac["nam_doi_chung"]]:
                dich = pd.DateOffset(years=nam_ky - moc.year)
                df.loc[ngay.between(dau + dich, cuoi + dich), "nam_ky"] = nam_ky
            df = df.dropna(subset=["nam_ky"])
            cot_nam = "nam_ky"
        nam = st.multiselect(
            "Năm bắt đầu kỳ" if quy_tac else "Năm",
            sorted(df[cot_nam].unique().tolist()),
            key="nam",
            placeholder="Tất cả các năm",
        )
        mua = st.multiselect(
            "Mùa", list(MUA), format_func=MUA.get, key="mua", placeholder="Cả bốn mùa"
        )
        ngay = st.multiselect(
            "Loại ngày", list(NGAY), format_func=NGAY.get, key="ngay", placeholder="Tất cả các ngày"
        )
        khoang = st.slider("Nhiệt độ (°C)", a, max(a + 1, b), (a, max(a + 1, b)), key="nhiet")
        st.button("Đặt lại bộ lọc", on_click=dat_lai, width="stretch")
    chon = df.nhiet_do_c.between(*khoang)
    for cot, gia_tri in [(cot_nam, nam), ("mua_trong_nam", mua), ("loai_ngay", ngay)]:
        if gia_tri:
            chon &= df[cot].isin(gia_tri)
    return df.loc[chon]


def ve(hinh: Figure, cao: int = 360) -> None:
    """Thong nhat bo cuc, chu giai va cong cu tai anh Plotly.

    Tham so:
        hinh: bieu do Plotly can hien thi.
        cao: chieu cao bieu do tinh bang pixel.

    Tra ve:
        None.

    Ngoai le:
        Khong co.
    """
    co_chu_giai = any(duong.showlegend for duong in hinh.data)
    co_tieu_de_nhom = bool(hinh.layout.annotations)
    le_tren = 16 + 36 * co_chu_giai + 24 * co_tieu_de_nhom
    hinh.update_layout(
        height=cao,
        margin=dict(l=68, r=24, t=le_tren, b=64),
        legend=dict(
            orientation="h", y=1.13 if co_tieu_de_nhom else 1.02, yanchor="bottom", title_text=""
        ),
        colorway=MAU,
        hoverlabel=dict(font_size=14),
        separators=",.",
    )
    hinh.update_xaxes(automargin=True, title_standoff=10)
    hinh.update_yaxes(automargin=True, title_standoff=10, gridcolor="#dfe8ec")
    st.plotly_chart(
        hinh,
        theme=None,
        width="stretch",
        config={"displaylogo": False, "toImageButtonOptions": {"scale": 2}},
    )


def tong_quan(df: pd.DataFrame) -> None:
    """Hien thi chi so va xu huong thang, mua trong tap gio da chon.

    Tham so:
        df: bang phu tai da ghep theo gio UTC.

    Tra ve:
        None.

    Ngoai le:
        KeyError: khi thieu cot hoac khoa du lieu can dung.
    """
    gio = df.groupby("gio").GW.mean().idxmax()
    for o, (ten, so) in zip(
        st.columns(4),
        [
            ("Phụ tải trung bình", f"{df.GW.mean():.2f} GW"),
            ("Phụ tải lớn nhất", f"{df.GW.max():.2f} GW"),
            ("Nhiệt độ trung bình", f"{df.nhiet_do_c.mean():.1f} °C"),
            ("Giờ có trung bình cao nhất", f"{gio:02d}h"),
        ],
        strict=True,
    ):
        o.metric(ten, so, border=True)
    trai, phai = st.columns([2, 1])
    with trai.container(border=True):
        st.subheader("Xu hướng theo tháng")
        tb = (
            df.GW.set_axis(df.ngay.dt.tz_localize(None))
            .resample("MS")
            .mean()
            .rename_axis("thang")
            .reset_index()
        )
        hinh = px.line(tb, x="thang", y="GW", markers=True, labels=NHAN)
        hinh.update_traces(
            line_color=MAU[0], hovertemplate="%{x|%m/%Y} · %{y:.2f} GW<extra></extra>"
        )
        hinh.update_xaxes(tickformat="%m/%Y" if len(tb) < 24 else "%Y", nticks=7)
        ve(hinh, 300)
    with phai.container(border=True):
        st.subheader("Trung bình theo mùa")
        tb = df.groupby("mua_trong_nam").GW.mean().reindex(list(MUA)).dropna().reset_index()
        tb["mua_trong_nam"] = tb.mua_trong_nam.map(MUA)
        hinh = px.bar(tb, x="mua_trong_nam", y="GW", labels=NHAN, text_auto=".1f")
        hinh.update_traces(marker_color=MAU[0])
        ve(hinh, 300)
    st.caption(
        f"Phụ tải thấp nhất {df.GW.min():.2f} GW · "
        f"Tỷ lệ tái tạo trung bình {df.ty_le_tai_tao_pct.mean():.1f}% "
        "· Mỗi giờ có trọng số như nhau. Khoảng trống biểu thị tháng không có dữ liệu được chọn."
    )


def phu_tai(bang: dict[str, pd.DataFrame]) -> None:
    """So sanh nhip ngay, gio dinh pho bien va chenh lech ngay nghi.

    Tham so:
        bang: tu dien cac bang tong hop tu BoPhanTich.phan_tich.

    Tra ve:
        None.

    Ngoai le:
        KeyError: khi thieu cot hoac khoa du lieu can dung.
    """
    st.subheader("Nhịp phụ tải theo nhóm nhiệt độ")
    nhip = bang["nhip_ngay"].copy()
    nhip["GW"] = nhip.phu_tai_mw / 1000
    nhip["loai_ngay"] = nhip.loai_ngay.map(NGAY)
    nhip["nhom_nhiet_do"] = nhip.nhom_nhiet_do.map(NHIET)
    ve(
        px.line(
            nhip.sort_values("gio"),
            x="gio",
            y="GW",
            color="nhom_nhiet_do",
            facet_col="loai_ngay",
            markers=True,
            labels=NHAN,
            color_discrete_sequence=MAU,
        )
    )
    st.subheader("Giờ đỉnh thường gặp nhất theo năm và mùa")
    dinh = bang["gio_dinh"].query("pham_vi == 'nam_mua_trong_nam'").copy()
    dinh["mua_trong_nam"] = dinh.mua_trong_nam.map(MUA)
    dinh["Chỉ số"] = dinh.chi_so.map({"phu_tai_mw": "Phụ tải", "phu_tai_du_mw": "Phụ tải dư"})
    dinh["nam"] = dinh.nam.astype(str)
    hinh = px.scatter(
        dinh,
        x="nam",
        y="gio",
        color="mua_trong_nam",
        facet_col="Chỉ số",
        size="so_ngay",
        labels={**NHAN, "so_ngay": "Số ngày"},
        color_discrete_sequence=MAU,
    )
    hinh.update_yaxes(range=[-1, 24], dtick=3)
    ve(hinh)
    st.caption(
        "Mỗi ngày lấy giờ đạt đỉnh đầu tiên trong các giờ đã lọc. Kích thước điểm biểu thị số ngày."
    )
    st.subheader("Ngày làm việc trừ ngày nghỉ/lễ theo giờ (GW)")
    luoi = bang["chenh_lech_gio_mua"].pivot(
        index="mua_trong_nam", columns="gio", values="chenh_lech_mw"
    )
    luoi = luoi.reindex(index=list(MUA), columns=range(24)).dropna(how="all").rename(index=MUA)
    if luoi.empty:
        st.info("Chọn cả ngày làm việc và ngày nghỉ/lễ trong cùng mùa để so sánh.")
    else:
        hinh = px.imshow(
            luoi / 1000,
            aspect="auto",
            text_auto=".1f",
            color_continuous_scale="Teal",
            labels={"x": "Giờ địa phương", "y": "Mùa", "color": "GW"},
        )
        hinh.update_xaxes(dtick=1)
        ve(hinh, 280)


def nhiet_do(df: pd.DataFrame, bang: dict[str, pd.DataFrame]) -> None:
    """Khao sat nhiet do, phan bo phu tai va tuong quan thoi tiet.

    Tham so:
        df: bang phu tai da ghep theo gio UTC.
        bang: tu dien cac bang tong hop tu BoPhanTich.phan_tich.

    Tra ve:
        None.

    Ngoai le:
        KeyError: khi thieu cot hoac khoa du lieu can dung.
    """
    st.subheader("Nhiệt độ và phụ tải theo giờ")
    nhom = df.loai_ngay.eq("lam_viec").map({True: "Ngày làm việc", False: "Ngày nghỉ/lễ"})
    hinh = px.scatter(
        df,
        x="nhiet_do_c",
        y="GW",
        color=nhom,
        opacity=0.16,
        labels=NHAN,
        color_discrete_sequence=MAU,
        render_mode="webgl",
    )
    hinh.update_traces(marker_size=4)
    for duong in list(hinh.data):
        tb = df.loc[nhom.eq(duong.name)].groupby(df.nhiet_do_c.round()).GW.agg(["mean", "count"])
        hinh.add_scatter(
            x=tb.index,
            y=tb["mean"].where(tb["count"] >= 24),
            mode="lines",
            line_color=duong.marker.color,
            legendgroup=duong.legendgroup,
            name=duong.name,
            showlegend=False,
        )
    ve(hinh)
    st.caption("Đường trung bình theo từng độ C chỉ hiển thị khi có ít nhất 24 giờ quan sát.")
    a, b = st.columns(2)
    with a:
        st.subheader("Phân bố phụ tải")
        ve(
            px.box(
                df,
                x=df.nhom_nhiet_do.map(NHIET),
                y="GW",
                labels=NHAN,
                category_orders={"nhom_nhiet_do": list(NHIET.values())},
                color_discrete_sequence=MAU,
            )
        )
    with b:
        st.subheader("Ngày làm việc trừ ngày nghỉ/lễ")
        chenh = bang["chenh_lech_nhiet_do"].dropna()
        if chenh.empty:
            st.info("Cần cả hai loại ngày trong cùng nhóm nhiệt độ.")
        else:
            ve(
                px.bar(
                    chenh,
                    x=chenh.nhom_nhiet_do.map(NHIET),
                    y=chenh.chenh_lech_mw / 1000,
                    labels={**NHAN, "y": "Chênh lệch (GW)", "chenh_lech_mw": "Chênh lệch (GW)"},
                    category_orders={"nhom_nhiet_do": list(NHIET.values())},
                    color_discrete_sequence=MAU,
                    text_auto=".2f",
                )
            )
    st.subheader("Tương quan thời tiết và phụ tải")
    cot = {
        "phu_tai_mw": "Phụ tải",
        "nhiet_do_c": "Nhiệt độ",
        "do_am_pct": "Độ ẩm",
        "luong_mua_mm": "Lượng mưa",
        "may_che_phu_pct": "Mây che phủ",
        "buc_xa_wm2": "Bức xạ",
        "toc_do_gio_10m_kmh": "Gió",
    }
    ve(
        px.imshow(
            df[list(cot)].rename(columns=cot).corr(),
            text_auto=".2f",
            aspect="auto",
            color_continuous_scale="RdBu_r",
            zmin=-1,
            zmax=1,
            labels={"color": "Pearson"},
        ),
        440,
    )
    st.caption("Ô trống là hệ số không xác định. Tương quan không chứng minh quan hệ nhân quả.")


def nang_luong(df: pd.DataFrame) -> None:
    """So sanh cac nguon dien voi phu tai trung binh tung gio.

    Tham so:
        df: bang phu tai da ghep theo gio UTC.

    Tra ve:
        None.

    Ngoai le:
        KeyError: khi thieu cot hoac khoa du lieu can dung.
    """
    st.subheader("Công suất trung bình trong ngày")
    tb = (
        df.groupby("gio")[
            [
                "phu_tai_mw",
                "phu_tai_du_mw",
                "dien_mat_troi_mw",
                "gio_tren_bo_mw",
                "gio_ngoai_khoi_mw",
            ]
        ]
        .mean()
        .reindex(range(24))
        / 1000
    )
    tb["Điện gió"] = tb.pop("gio_tren_bo_mw") + tb.pop("gio_ngoai_khoi_mw")
    tb.columns = ["Phụ tải", "Phụ tải dư", "Điện mặt trời", "Điện gió"]
    hinh = px.line(
        tb,
        markers=True,
        labels={"value": "Công suất (GW)", "gio": "Giờ địa phương"},
        color_discrete_sequence=MAU,
    )
    hinh.update_layout(hovermode="x unified")
    hinh.update_xaxes(dtick=1)
    ve(hinh, 460)
    st.caption(
        "Phụ tải dư bằng phụ tải trừ điện gió và điện mặt trời. "
        "Bấm tên trên chú giải để ẩn hoặc hiện đường."
    )


def dai_dich(bang: pd.DataFrame, thong_ke: dict[str, Any], quy_tac: dict[str, Any]) -> None:
    """Hien thi hai ky qua nam moi va ket qua hoi quy neu du du lieu.

    Tham so:
        bang: bang so sanh hai ky theo nam.
        thong_ke: thong ke ve anh huong cua dai dich.
        quy_tac: cau hinh ngay phong toa va ngay ket thuc ky so sanh.

    Tra ve:
        None.

    Ngoai le:
        LoiDuLieu: khi ky ket thuc truoc ngay phong toa.
    """
    st.subheader("Phụ tải ngày làm việc quanh kỳ phong tỏa")
    dau, moc, cuoi = BoPhanTich.ky_so_sanh(quy_tac)
    st.caption(
        f"Trước {dau:%d/%m/%Y} – {moc - pd.Timedelta(days=1):%d/%m/%Y} · "
        f"Trong {moc:%d/%m/%Y} – {cuoi:%d/%m/%Y}. So sánh cùng ngày tháng các năm "
        + ", ".join(map(str, quy_tac["nam_doi_chung"]))
        + ". Tháng 1 thuộc kỳ năm trước."
    )
    if not bang.empty:
        tb = bang.assign(GW=bang.phu_tai_mw / 1000, nam=bang.nam.astype(str))
        tb["Kỳ"] = tb.trong.map({False: "Trước", True: "Cùng kỳ phong tỏa"})
        ve(
            px.bar(
                tb,
                x="nam",
                y="GW",
                color="Kỳ",
                barmode="group",
                text_auto=".2f",
                hover_data=["so_ngay"],
                labels={**NHAN, "nam": "Năm bắt đầu kỳ", "so_ngay": "Số ngày"},
                color_discrete_sequence=MAU,
            )
        )
    if thong_ke["did_hdd_mw"] is None:
        st.info(thong_ke["ghi_chu"] + " Thử đặt lại bộ lọc.")
    else:
        st.metric(
            "Chênh lệch kép đã điều chỉnh theo độ lạnh", f"{thong_ke['did_hdd_mw'] / 1000:+.2f} GW"
        )
        st.caption(
            "Ước lượng trên các giờ được chọn. "
            "Lọc nhiệt độ có thể khiến một ngày chỉ còn một số giờ."
        )


def main() -> None:
    """Dieu huong cac trang va dung chung mot tap du lieu da loc.

    Tham so:
        Khong co.

    Tra ve:
        None.

    Ngoai le:
        LoiDuLieu: khi cau hinh hoac du lieu phan tich khong hop le.
        OSError: khi khong the doc tep du lieu.
    """
    st.set_page_config(page_title="Phụ tải điện Đức · Nhóm 29", page_icon="⚡", layout="wide")
    st.markdown(
        """<style>
    .block-container{padding-top:3.6rem;max-width:1500px}
    [data-testid="stSidebar"]>div:first-child{background:#edf5f5}
    [data-testid="stSidebarUserContent"]{padding-top:2rem}
    [data-testid="stMetricValue"]{color:#08746e;font-weight:650}
    h1,h2,h3{color:#11334a;letter-spacing:-.025em}
    h3{font-size:1.2rem!important}
    </style>""",
        unsafe_allow_html=True,
    )
    with st.sidebar:
        st.markdown("### ⚡ Điện Đức · Nhóm 29")
        trang = st.radio("Chuyên mục", TRANG, label_visibility="collapsed")
    st.caption("NHÓM 29   /   PHÂN TÍCH PHỤ TẢI ĐIỆN TẠI ĐỨC")
    st.title("Tổng quan phụ tải điện" if trang == TRANG[0] else trang)
    if trang == "Giới thiệu":
        st.write(
            "Khảo sát mối liên hệ giữa nhiệt độ, lịch làm việc, "
            "năng lượng tái tạo và phụ tải điện tại Đức."
        )
        st.markdown("""**Nguồn dữ liệu**
- Energy-Charts cung cấp công suất điện mỗi 15 phút.
- Open-Meteo cung cấp thời tiết theo giờ tại 16 bang. Nhiệt độ được tính theo trọng số dân số.
- Python Holidays cung cấp lịch ngày lễ toàn quốc.

**Thành viên**
- Thành · 24280104 · Thu thập dữ liệu
- Hải · 24280062 · Làm sạch và ghép bảng
- Hoàng · 24280065 · Phân tích, biểu đồ và tích hợp chương trình""")
        return
    ch = CauHinh()
    tep = ch.duong_dan("processed") / "phu_tai_theo_gio.csv"
    if not tep.is_file():
        st.warning(
            "Chưa có bảng sạch. Khi đã có dữ liệu thô, chạy python chay.py --giai-doan lam-sach."
        )
        return
    doc_co_dem = st.cache_data(show_spinner=False)(doc_bang)
    goc = doc_co_dem(tep, tep.stat().st_mtime_ns, ch.lay("thoi_gian.mui_gio_hien_thi"))
    df = loc(goc, ch.lay("phan_tich.dai_dich") if trang == "COVID-19" else None)
    if df.empty:
        st.info(
            "Không có giờ nào phù hợp. Trang COVID-19 chỉ dùng ngày làm việc trong hai kỳ."
            if trang == "COVID-19"
            else "Không có giờ nào phù hợp. Hãy đặt lại bộ lọc."
        )
        return
    so = f"{len(df):,}".replace(",", ".")
    st.caption(
        f"{df.ngay.min():%d/%m/%Y} – {df.ngay.max():%d/%m/%Y}   ·   "
        f"{so} giờ quan sát   ·   Giờ địa phương tại Đức"
    )
    if trang == "Tổng quan":
        tong_quan(df)
    elif trang == "Năng lượng tái tạo":
        nang_luong(df)
    elif trang == "Dữ liệu":
        du_lieu = df.drop(columns=["ngay", "GW"])
        st.download_button(
            "Tải CSV đã lọc",
            du_lieu.to_csv(index=False).encode("utf-8-sig"),
            "phu_tai_da_loc.csv",
            "text/csv",
            type="primary",
        )
        st.dataframe(du_lieu, hide_index=True, width="stretch")
    else:
        bang, tom_tat = BoPhanTich(ch).phan_tich(df)
        if trang == "Phụ tải":
            phu_tai(bang)
        elif trang == "Nhiệt độ":
            nhiet_do(df, bang)
        else:
            dai_dich(bang["dai_dich"], tom_tat["thong_ke_dai_dich"], ch.lay("phan_tich.dai_dich"))


if __name__ == "__main__":
    main()
