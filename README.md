# Nhip tieu thu dien va su dich chuyen dinh phu tai theo gio tai Duc, 2020-2026

Do an cuoi ky MTH10605 - Python cho Khoa hoc Du lieu. Chuong trinh Python huong doi
tuong, nap du lieu tho tu hai nguon doc lap (phu tai dien va thoi tiet), ghep theo
khoa gio, lam sach, tong hop va ve bieu do de tra loi mot cau hoi phan tich.

## Cau hoi phan tich
Nhiet do ngoai troi bien dong manh (mua dong ret dam so voi mua he) lam thay doi
muc phu tai dien trung binh theo gio va muc chenh lech giua ngay lam viec va
ngay nghi/le tai Duc giai doan 2020-2026 nhu the nao? Gio dinh phu tai dich
chuyen ra sao giua cac nam va cac mua?

Cac phan cua cau tra loi:
1. Phu tai trung binh theo gio trong ngay, theo nhom nhiet do (ret dam, mat, on hoa, nong).
2. Chenh lech phu tai giua ngay lam viec va ngay nghi/le, theo gio va theo mua.
3. Gio dinh phu tai (gio co phu tai cao nhat trong ngay) theo nam va theo mua.
4. Gio dinh cua phu tai du (phu tai tru dien gio va dien mat troi): dich chuyen ve toi khi dien mat troi tang?
5. Giai doan dai dich (phong toa dau tien tu 22/3/2020): phu tai ngay lam viec giam bao nhieu so voi cac nam doi chung.

## Nguon du lieu
| Nguon | Loai | Duong dan | Noi luu | Vai tro |
|---|---|---|---|---|
| Phu tai dien Duc (Energy-Charts) | REST API | https://api.energy-charts.info/public_power | data/raw/ | Bang phu tai toan quoc, moc 15 phut: Load, Residual load, Solar, Wind, ty le tai tao |
| Thoi tiet theo gio (Open-Meteo Archive) | REST API | https://archive-api.open-meteo.com/v1/archive | data/raw/ | Bang thoi tiet cho 16 vung (bang dai): nhiet do, nhiet do cam nhan, may, buc xa, nang, gio... |
| Ngay le toan quoc cua Duc | CSV (ngay_le_de.csv) sinh bang thu vien python-holidays (giay phep MIT) | https://pypi.org/project/holidays/ | data/external/ | Bang tra cuu: ngay, ten ngay le |

- Hai bang phu tai va thoi tiet co luoc do cot khac nhau va duoc ghep bang `join`
  theo khoa **gio (UTC)**; thieu mot trong hai thi khong tra loi duoc cau hoi.
- Thoi tiet lay tai 16 diem (mot thanh pho lon cho moi bang, khai bao trong `cau_hinh.yaml`).
  Nhiet do ca nuoc la **trung binh co trong so dan so cua 16 bang**.
- Phu tai la phu tai toan quoc, khong tach theo vung.
- Bang ngay le chi chua le toan quoc, khong co le rieng tung bang.
- Khoang thoi gian: 2020-01-01 den 2026-11-30 (nam 2026 chua tron nam).

## Cach chay
Yeu cau: Python 3.11 tro len, Git.

```bash
# 1. Mo terminal trong thu muc chua chay.py va cau_hinh.yaml.

# 2. Tao moi truong ao va cai thu vien
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Lay du lieu tho (can mang, chi lam mot lan)
python chay.py --giai-doan nap --cau-hinh cau_hinh.yaml
# Du lieu tai ve luu vao data/raw/ (moi nam mot tep, da co thi bo qua).
# ngay_le_de.csv duoc sinh vao data/external/ bang thu vien holidays.

# 4. Chay toan bo (khong can mang, duoi 5 phut)
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml

# 5. Kiem thu (khong can mang va khong can data/)
pytest -q
```

Cac giai doan chay rieng: `nap`, `lam-sach`, `phan-tich`, `bieu-do`, `tat-ca`.
Thanh cong thoat ma 0; loi thi in thong bao ro tep/cot roi thoat ma khac 0.
Nhat ky chi tiet nam o `ket_qua/nhat_ky.log`.

Neu khong co mang, chep san du lieu tho vao `data/raw/` va `data/external/`
roi chay buoc 4. Thu muc `data/` khong duoc dua len GitHub (da loai trong `.gitignore`).

## Cau truc thu muc
```
.
|-- README.md             # tep nay
|-- PHAN_CONG.md          # phan cong va so commit tung thanh vien
|-- requirements.txt      # phu thuoc ghim phien ban
|-- cau_hinh.yaml         # duong dan, nguong, 16 vung va trong so, seed
|-- chay.py               # diem vao duy nhat cua chuong trinh
|-- .gitignore
|-- data/
|   |-- raw/              # du lieu goc, chi doc
|   |-- external/         # bang tra cuu (ngay le)
|   |-- interim/          # du lieu trung gian, sinh tu ma
|   `-- processed/        # du lieu sach cho phan tich
|-- src/phu_tai_dien/
|   |-- __init__.py       # xuat 6 ham cong khai
|   |-- cau_hinh.py       # doc va kiem tra cau_hinh.yaml
|   |-- lop_co_so.py      # lop truu tuong va ngoai le rieng
|   |-- nap.py            # nap du lieu
|   |-- lam_sach.py       # lam sach va hop nhat
|   |-- phan_tich.py      # tong hop, tra loi cau hoi
|   `-- bieu_do.py        # ve bieu do
|-- tests/
|   |-- du_lieu_mau/      # tep nho dung cho kiem thu
|   `-- test_nap.py, test_lam_sach.py, test_phan_tich.py, test_bieu_do.py
|-- notebooks/
|   `-- 1.0-khao-sat-ban-dau.ipynb
|-- ket_qua/              # sinh ra khi chay (hinh/, bang/, tom_tat.json, nhat_ky.log)
`-- tai_lieu/             # BAO_CAO.pdf, SLIDE.pdf
```

Luong du lieu mot chieu: `raw/external` -> `processed` -> `ket_qua`.
Xoa `interim/`, `processed/`, `ket_qua/` roi chay lai se tao lai toan bo.

## Danh sach lop
| Lop | Tep | Trach nhiem |
|---|---|---|
| CauHinh | src/phu_tai_dien/cau_hinh.py | Doc cau_hinh.yaml, kiem tra gia tri va cung cap duong dan, nguong, seed, danh sach vung cho cac lop khac. |
| LoiDuLieu | src/phu_tai_dien/lop_co_so.py | Ngoai le goc cua chuong trinh, ke thua Exception. |
| ThieuCotError | src/phu_tai_dien/lop_co_so.py | Ngoai le bao mot cot bat buoc khong co trong bang (ke thua LoiDuLieu). |
| NguonDuLieu | src/phu_tai_dien/lop_co_so.py | Lop truu tuong (abc): `doc()` tra DataFrame, `nap()` kiem tra cot bat buoc, `__len__`, `__repr__`. |
| NguonEnergyCharts | src/phu_tai_dien/nap.py | Goi API phu tai theo nam, dem cache CSV vao data/raw/ va doc lai theo ten cot. |
| NguonOpenMeteo | src/phu_tai_dien/nap.py | Goi API thoi tiet cho 16 vung trong mot yeu cau, luu bang dai (cot `bang`) va doc lai. |
| NguonNgayLe | src/phu_tai_dien/nap.py | Sinh ngay_le_de.csv bang python-holidays (co dinh ngon ngu) va doc lai. |
| BoLamSach | src/phu_tai_dien/lam_sach.py | Lam sach tung bang: ep kieu, doi ten cot, xu ly thieu, trung, bat thuong; dem so dong bi xu ly. |
| BoGhepBang | src/phu_tai_dien/lam_sach.py | Tinh nhiet do trung binh co trong so cua 16 vung, gop phu tai ve gio, ghep voi ngay le; kiem tra so dong truoc va sau khi ghep. |
| BoPhanTich | src/phu_tai_dien/phan_tich.py | Tong hop phu tai theo gio, nhom nhiet do, loai ngay, giai doan dai dich va tra loi cau hoi. |
| BoVeBieuDo | src/phu_tai_dien/bieu_do.py | Ve cac bieu do va luu thanh tep png vao thu muc dau ra. |

- Quan he ke thua: `NguonEnergyCharts`, `NguonOpenMeteo`, `NguonNgayLe` ke thua `NguonDuLieu`.
- Quan he chua: `BoGhepBang` chua cac bang tu `NguonDuLieu`; `BoPhanTich` va `BoVeBieuDo` nhan `CauHinh`.
- Phuong thuc dac biet cai de: `__repr__`, `__len__`. `@property` nam trong `NguonDuLieu` va
  `NguonOpenMeteo`; `@staticmethod` nam trong `NguonDuLieu` va `NguonOpenMeteo`.
- Sau ham cong khai cua goi `phu_tai_dien`: `nap_du_lieu`, `lam_sach`, `thong_ke_lam_sach`,
  `tong_hop`, `tra_loi_cau_hoi`, `ve_bieu_do`.



## Quyet dinh lam sach du lieu
| Khuyet tat | Cach xu ly | Ly do chon |
|---|---|---|
| Kieu du lieu sai: cot thoi gian la chuoi, hai nguon hai dinh dang (co va khong co mui gio) | Ep ve datetime UTC; gia tri khong ep duoc thi dung va bao loi ro | Phep ghep theo khoa gio va gop theo gio can dung kieu thoi gian |
| Gia tri thieu: cot Nuclear thieu 24.964 o nam 2023; cot lech luoc do giua cac nam (Nuclear, Fossil coal-derived gas) | Chon cot theo ten, loai cot khong dung; thieu o cot dung thi noi suy tuyen tinh toi da 3 gio, dai hon thi loai dong | Cot nay khong phuc vu cau hoi; khoang thieu ngan khong lam lech dang duong tai |
| Danh muc/ten cot chua chuan (khoang trang, dau `/`, chu hoa; hai nguon dat ten khac nhau) | Doi ten theo `anh_xa_cot` trong cau_hinh.yaml sang snake_case khong dau, co don vi | Ten thong nhat de ghep bang va doc ma de dang |
| Ban ghi trung | Khu trung theo (thoi_diem_utc, bang), giu ban ghi dau tien, dem so dong bi loai | Mot thoi diem va mot vung chi co mot gia tri. Trong du lieu that bang 0, duoc chung minh bang tep mau co chu y |
| Gia tri do bat thuong cuc bo: 3 cum tut cua Load (2020-03-29 00:45, 2026-03-28 00:00, 2026-10-29 18:15-19:00 UTC) | So sanh voi trung vi truot 9 diem, lech tren 8% thi coi la thieu roi noi suy | Z-score toan cuc khong bat duoc; day la loi do nghi van, ghi ro la gia dinh |
| Load am hoac bang khong | Coi la loi do (chi ap dung cho Load) | Phu tai luoi khong the am hoac khong |
| Residual load am, ty le tai tao tren 100% | Giu nguyen | Hop le: dien gio va mat troi co the vuot phu tai |
| Doi gio mua he (ngay 23 hoac 25 gio) | Ghep theo gio UTC, chi doi sang Europe/Berlin sau khi ghep | Tranh gio bi trung hoac mat khi doi gio |
| Phu tai moc 15 phut, thoi tiet moc 1 gio | Gop phu tai ve gio bang trung binh | Cung muc gio de ghep |
| 16 vung, nhiet do moi vung | Trung binh co trong so dan so; thieu mot vung o mot gio thi chia lai trong so | Phu tai la toan quoc, noi dan cu nhieu anh huong nhieu hon |
| Khoa khong khop khi ghep | Ghep `inner` theo thoi_diem_utc, dem so gio khong co cap, ghi nhat ky | Khong de phep ghep am tham mat du lieu |
| 12 ngay le roi vao cuoi tuan | Phan loai uu tien "le" | Co quy tac ro rang, co kiem thu |

So dong that truoc/sau tung buoc ghi o `ket_qua/tom_tat.json` va `ket_qua/nhat_ky.log`.
Chỉ gộp giờ có đủ 4 mốc phụ tải sau nội suy. Một giờ đầu và một giờ cuối không khớp giữa hai nguồn do biên năm của phụ tải dùng ngày Đức, còn thời tiết dùng ngày UTC.

## Ket qua chinh
Cac con so duoi day lay tu `ket_qua/tom_tat.json` sau khi chay `--giai-doan tat-ca`
va phai trung voi bao cao va slide.

| Chi so | Gia tri |
|---|---|
| Số dòng thô → số giờ sau ghép | 242.496 dòng phụ tải, 969.984 dòng thời tiết và 63 ngày lễ → 60.623 giờ |
| Phụ tải trung bình mùa đông / mùa hè | 59.182 / 50.454 MW |
| Phụ tải ngày làm việc trừ ngày nghỉ/lễ | 9.970 MW, riêng nhóm rét đậm 8.825 MW và nhóm nóng 10.900 MW |
| Giờ đỉnh phụ tải phổ biến nhất | 11 giờ ở từng năm. Theo mùa là 18 giờ vào mùa đông và 11 giờ ở ba mùa còn lại |
| Giờ đỉnh phụ tải dư phổ biến nhất | 19 giờ năm 2020, 2023 và 20 giờ các năm còn lại |
| Thay đổi giữa hai kỳ trong năm | −15,10% năm 2020 và −6,50%, −5,87%, −8,95% lần lượt trong 2023–2025 |
| Chênh lệch trong chênh lệch có điều chỉnh HDD | −5.461 MW |

Mỗi ngày chọn mốc phụ tải lớn nhất theo giờ Đức, rồi lấy giờ xuất hiện nhiều nhất trong từng nhóm. Khi hòa, chọn giờ sớm hơn. Hồi quy DiD dùng phụ tải trung bình ngày làm việc, hiệu ứng cố định theo năm, chỉ báo kỳ, tương tác năm dịch × kỳ và HDD = max(18 − nhiệt độ trung bình ngày, 0). Hệ số tương tác là ước lượng quan sát, còn phụ thuộc giả định xu hướng song song.

Bieu do nam trong `ket_qua/hinh/`, bang nam trong `ket_qua/bang/`.

Gioi han:
- Nam 2026 chua tron nam (den 2026-11-30).
- Ngay le chi la le toan quoc, khong co le rieng tung bang.
- Thoi tiet chi lay tai 1 thanh pho moi bang; trong so la dan so, khong phai trong so theo tai.
  Dan so bang la so xap xi (TODO: ghi nguon).
- Phu tai la toan quoc, khong tach theo vung.
- Giai doan dai dich khong co nam 2019 lam moc; dung cac nam 2023-2025 lam doi chung va so sanh
  trong cung mot nam (tuan 8-11 so voi tuan 14-17).

## Moi truong
- Python 3.11 trở lên. Đã chạy bằng Python 3.14.10.
- Hệ điều hành đã kiểm thử: Linux.
- Thu vien: xem `requirements.txt` (ghim `==`), gom ca `holidays`
- Seed ngau nhien: khai bao trong `cau_hinh.yaml`

## Dùng trong Python

Từ thư mục gốc, đặt `PYTHONPATH=src` khi chạy mã nhập gói `phu_tai_dien`.
Notebook trong `notebooks/` tự thiết lập đường dẫn. Có thể mở bằng Jupyter hoặc VS Code với kernel dùng cùng môi trường Python.

- `data/processed/phu_tai_theo_gio.csv` chứa bảng phân tích 24 cột. Tệp JSON cùng tên ghi số dòng thô và thống kê làm sạch.
- `ket_qua/bang/` chứa tám bảng kết quả dùng để đối chiếu từng con số.
- Báo cáo và slide nằm trong `tai_lieu/`. Lược đồ cột nằm trong `tu_dien_du_lieu.md` ở thư mục gốc.
