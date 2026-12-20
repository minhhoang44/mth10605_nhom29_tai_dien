import json
import logging
import os
import subprocess
import sys
from datetime import date
from pathlib import Path

import pandas as pd
import pytest
import yaml

import chay
from src import phu_tai_dien as goi
from src.phu_tai_dien.cau_hinh import CauHinh
from src.phu_tai_dien.lop_co_so import ThieuCotError


def bang_gio() -> pd.DataFrame:
    """Tạo bảng bốn giờ mẫu cho ngày làm việc và cuối tuần."""
    return pd.DataFrame(
        {
            "thoi_diem_utc": pd.to_datetime(
                ["2024-01-05 09:00", "2024-01-05 17:00", "2024-01-06 09:00", "2024-01-06 17:00"],
                utc=True,
            ),
            "gio": [10, 18, 10, 18],
            "nam": 2024,
            "mua_trong_nam": "dong",
            "loai_ngay": ["lam_viec"] * 2 + ["cuoi_tuan", "cuoi_tuan"],
            "nhom_nhiet_do": "ret_dam",
            "nhiet_do_c": -2,
            "phu_tai_mw": [110, 130, 90, 100],
            "phu_tai_du_mw": [6, -4, 8, 8],
        }
    )


def test_tinh_tay_va_lap_lai() -> None:
    """Đối chiếu chỉ số với kết quả tính tay và kiểm tra tính ổn định khi đảo thứ tự dòng."""
    df = bang_gio()
    assert goi.tong_hop(df, ["gio"]).phu_tai_mw.tolist() == [100, 115]
    assert goi.tong_hop(df, []).iloc[0, 0] == 107.5
    kq = goi.tra_loi_cau_hoi(df)
    assert kq["chenh_lech_chung_mw"] == 25
    assert any("+25.0 MW" in cau for cau in kq["ket_luan"])
    assert kq["chenh_lech_nhiet_do"][0]["chenh_lech_mw"] == 25
    dinh = {d["chi_so"]: d["gio"] for d in kq["gio_dinh"] if d["pham_vi"] == "nam"}
    assert dinh == {"phu_tai_du_mw": 10, "phu_tai_mw": 18}
    assert kq["thong_ke_dai_dich"]["did_hdd_mw"] is None
    assert kq == goi.tra_loi_cau_hoi(df.iloc[::-1])
    pd.testing.assert_frame_equal(df, bang_gio())


def test_thieu_cot() -> None:
    """Kiểm tra phép tổng hợp báo đúng tên cột phụ tải bị thiếu."""
    with pytest.raises(ThieuCotError, match="phu_tai_mw"):
        goi.tong_hop(pd.DataFrame({"gio": [3]}), ["gio"])


def test_did_co_kiem_soat_hdd() -> None:
    """Kiểm tra mô hình khôi phục mức giảm 20 MW sau khi kiểm soát nhu cầu sưởi."""
    cac_dong = []
    for nam in [2020, 2023, 2024, 2025]:
        for trong in [False, True]:
            for thu in [1, 2, 3]:
                hdd = thu + 4 * (trong and nam == 2020)
                tai = 100 + nam - 2020 + 2 * hdd + 5 * trong - 20 * (trong and nam == 2020)
                ngay = date(nam + 1, 1, thu + 1) if trong else date(nam, 12, thu)
                cac_dong.append(
                    {
                        "thoi_diem_utc": ngay,
                        "gio": 1,
                        "nam": ngay.year,
                        "mua_trong_nam": "dong",
                        "loai_ngay": "lam_viec",
                        "nhom_nhiet_do": "on_hoa",
                        "phu_tai_mw": tai,
                        "phu_tai_du_mw": tai,
                        "nhiet_do_c": 18 - hdd,
                    }
                )
    kq = goi.tra_loi_cau_hoi(pd.DataFrame(cac_dong))["thong_ke_dai_dich"]
    assert kq["did_hdd_mw"] == pytest.approx(-20)
    assert kq["ty_le_trong_tren_truoc_pct"]["2020"] == pytest.approx(100 * 97 / 104)


def test_ky_phong_toa_qua_nam_moi() -> None:
    """Kiểm tra ranh giới giờ Đức, ngày lễ và năm gán cho đầu tháng một."""
    df = pd.DataFrame(
        {
            "ngay": pd.to_datetime(
                [
                    "2020-11-19",
                    "2020-11-20",
                    "2020-12-15",
                    "2020-12-16",
                    "2020-12-25",
                    "2021-01-08",
                    "2021-01-10",
                    "2021-01-11",
                ]
            ).tz_localize("Europe/Berlin"),
            "loai_ngay": ["lam_viec"] * 4 + ["le", "lam_viec", "cuoi_tuan", "lam_viec"],
            "phu_tai_mw": [999, 100, 120, 80, 999, 90, 999, 999],
            "nhiet_do_c": 5,
        }
    )
    bang, thong_ke = chay.BoPhanTich(CauHinh())._dai_dich(df)
    assert bang.nam.tolist() == [2020, 2020]
    assert bang.phu_tai_mw.tolist() == [110, 85]
    assert thong_ke["ky_trong"] == ["2020-12-16", "2021-01-10"]
    assert thong_ke["did_hdd_mw"] is None


def test_cac_giai_doan_offline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """So sánh các tệp đầu ra khi chạy toàn bộ và chạy từng giai đoạn trên dữ liệu giả."""
    ch = CauHinh()
    monkeypatch.setattr(ch, "duong_dan", lambda ten: tmp_path / ch.lay(f"duong_dan.{ten}"))
    # Giả lập đúng ranh giới bàn giao để không cần mạng hoặc sửa mã A/B.
    monkeypatch.setattr(goi, "nap_du_lieu", lambda _tep: pd.DataFrame({"x": [1]}))

    class GhepMau:
        """Mo phong bo ghep du lieu cho kiem thu ngoai tuyen.

        Tham so:
            ch: cau hinh truyen vao bo ghep.

        Tra ve:
            Doi tuong GhepMau.

        Ngoai le:
            Khong co.
        """

        def __init__(self, ch: CauHinh) -> None:
            """Nhan cau hinh theo cung cach voi bo ghep that.

            Tham so:
                ch: cau hinh cua lan chay kiem thu.

            Tra ve:
                None.

            Ngoai le:
                Khong co.
            """

        def ghep(
            self, phu_tai: pd.DataFrame, thoi_tiet: pd.DataFrame, ngay_le: pd.DataFrame
        ) -> pd.DataFrame:
            """Kiem tra kich thuoc ba nguon va tao bang gio mau.

            Tham so:
                phu_tai: bang phu tai mau.
                thoi_tiet: bang thoi tiet mau.
                ngay_le: bang ngay le mau.

            Tra ve:
                Bang bon gio kem thong ke lam sach bang khong.

            Ngoai le:
                AssertionError: khi so dong ba nguon khac lan luot 7, 7 va 1.
            """
            assert len(phu_tai) == len(thoi_tiet) == 7
            assert len(ngay_le) == 1
            bang = bang_gio()
            bang.attrs["thong_ke_lam_sach"] = {
                k: 0 for k in ("gia_tri_thieu", "ban_ghi_trung", "kieu_sai", "danh_muc_chuan_hoa")
            }
            return bang

    monkeypatch.setattr(chay, "BoGhepBang", GhepMau)
    nhat_ky = logging.getLogger("test")
    chay.chay(ch, "tat-ca", nhat_ky)

    def ket_qua() -> dict[Path, bytes]:
        """So sánh mọi kết quả, trừ thời lượng thực tế của từng lần chạy."""
        tep = ch.duong_dan("tom_tat")
        du_lieu = json.loads(tep.read_text(encoding="utf-8"))
        assert set(du_lieu) == {
            "nhom", "thanh_vien", "cau_hoi", "nguon_du_lieu", "so_dong_tho",
            "so_dong_sach", "thong_ke_lam_sach", "ket_qua", "hinh", "bang",
            "seed", "phien_ban_python", "thoi_gian_chay_giay",
        }
        assert du_lieu.pop("thoi_gian_chay_giay") >= 0
        assert du_lieu["so_dong_tho"] == len(du_lieu["nguon_du_lieu"]) == 15
        assert du_lieu["ket_qua"]["chenh_lech_ret_dam_mw"] == 25
        assert len(du_lieu["hinh"]) == 11 and len(du_lieu["bang"]) == 6
        assert all((tmp_path / p).is_file() for p in du_lieu["hinh"] + du_lieu["bang"])
        tep_kq = {p: p.read_bytes() for p in ch.duong_dan("ket_qua").rglob("*") if p.is_file()}
        tep_kq[tep] = json.dumps(du_lieu).encode()
        return tep_kq

    lan_dau = ket_qua()
    assert len(list(ch.duong_dan("hinh").glob("*.png"))) == 11
    assert json.loads(ch.duong_dan("tom_tat").read_text(encoding="utf-8"))["so_dong_sach"] == 4
    chay.chay(ch, "tat-ca", nhat_ky)
    assert ket_qua() == lan_dau
    for buoc in ["lam-sach", "phan-tich", "bieu-do"]:
        chay.chay(ch, buoc, nhat_ky)
    assert ket_qua() == lan_dau


def test_cli_tu_bang_sach(tmp_path: Path) -> None:
    """Kiểm tra lệnh phân tích và vẽ biểu đồ từ bảng sạch có sẵn."""
    goc = CauHinh.THU_MUC_GOC
    mau = yaml.safe_load((goc / "cau_hinh.yaml").read_text(encoding="utf-8"))
    for ten, duong_dan in mau["duong_dan"].items():
        mau["duong_dan"][ten] = os.path.relpath(tmp_path / duong_dan, goc)
    tep = tmp_path / "cau_hinh.yaml"
    tep.write_text(yaml.safe_dump(mau), encoding="utf-8")
    ch = CauHinh(tep)
    ch.duong_dan("processed").mkdir(parents=True)
    bang_gio().to_csv(ch.duong_dan("processed") / "phu_tai_theo_gio.csv", index=False)
    for giai_doan in ["phan-tich", "bieu-do"]:
        lenh = [
            sys.executable,
            str(goc / "chay.py"),
            "--giai-doan",
            giai_doan,
            "--cau-hinh",
            str(tep),
        ]
        lan_chay = subprocess.run(lenh, cwd=tmp_path, capture_output=True, check=True)
        assert lan_chay.stdout.decode().splitlines() == [f"[xong] {giai_doan}"]
    assert ch.duong_dan("tom_tat").is_file()
    assert "Hoàn thành bieu-do" in ch.duong_dan("nhat_ky").read_text(encoding="utf-8")
