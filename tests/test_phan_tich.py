import pandas as pd
import pytest

from phu_tai_dien import tong_hop
from phu_tai_dien.phan_tich import BoPhanTich


def test_tong_hop_va_dinh(sach):
    sach["loai_ngay"] = ["lam_viec"] * 3 + ["le"] * 3
    sach["phu_tai_mw"] = [10, 40, 10, 5, 5, 5]
    pt = BoPhanTich()
    assert tong_hop(sach, ["loai_ngay"]).set_index("loai_ngay").loc["lam_viec", "phu_tai_mw"] == 20
    assert pt.chenh_lech(sach, ["nam"]).chenh_lech_mw.item() == 15
    assert pt.gio_dinh(sach, ["nam"]).set_index("chi_so").loc["phu_tai_mw", "gio"] == 1


def test_did_co_hdd():
    dong = []
    for nam in [2020, 2023, 2024, 2025]:
        for tuan in [8, 14]:
            for thu in [1, 2, 3]:
                moc = pd.Timestamp.fromisocalendar(nam, tuan, thu).tz_localize("Europe/Berlin")
                hdd = thu + int(tuan == 8)
                tai = 100 + hdd * 3 + (nam - 2020) - 7 * (tuan == 14) - 12 * (nam == 2020 and tuan == 14)
                dong.append((moc, "lam_viec", tai, 18 - hdd))
    df = pd.DataFrame(dong, columns=["thoi_diem_dia_phuong", "loai_ngay", "phu_tai_mw", "nhiet_do_c"])
    _, did = BoPhanTich().dai_dich(df)
    assert did == pytest.approx(-12)
