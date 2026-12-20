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
5. Phụ tải ngày làm việc thay đổi bao nhiêu trong đợt phong tỏa từ 16/12/2020 so với cùng kỳ các năm đối chứng?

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
Cần Python 3.12 trở lên và Git.

```bash
# 1. Lay ma nguon
git clone https://github.com/minhhoang44/mth10605_nhom29_tai_dien.git
cd mth10605_nhom29_tai_dien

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

### Dashboard Streamlit

Sau khi cài thư viện từ `requirements.txt` và có bảng sạch
`data/processed/phu_tai_theo_gio.csv`, chạy từ thư mục gốc trong PowerShell.

```powershell
.\.venv\Scripts\python.exe -m streamlit run app.py --server.address 127.0.0.1 --server.port 8502
```

Mở http://127.0.0.1:8502 và giữ terminal chạy. Dùng Ctrl+C để dừng.
Chọn năm, mùa, loại ngày và nhiệt độ ở thanh bên. Danh sách trống lấy tất cả.
Trang Dữ liệu xuất CSV theo bộ lọc. Trang COVID-19 cần đủ các kỳ và năm
đối chứng để ước lượng chênh lệch kép. Dashboard chỉ đọc bảng sạch.
Thanh cong thoat ma 0; loi thi in thong bao ro tep/cot roi thoat ma khac 0.
Nhat ky chi tiet nam o `ket_qua/nhat_ky.log`.

Neu khong co mang, chep san du lieu tho vao `data/raw/` va `data/external/`
roi chay buoc 4. Thu muc `data/` khong duoc dua len GitHub (da loai trong `.gitignore`).

## Cấu trúc thư mục
```
.
|-- README.md              # Tổng quan và hướng dẫn chạy
|-- PHAN_CONG.md           # Phân công từng thành viên
|-- tu_dien_du_lieu.md     # Mô tả các cột và đơn vị đo
|-- requirements.txt       # Thư viện và phiên bản
|-- cau_hinh.yaml          # Đường dẫn, ngưỡng, trọng số 16 bang và seed
|-- chay.py                # Chạy các giai đoạn xử lý từ dòng lệnh
|-- app.py                 # Dashboard Streamlit
|-- .streamlit/
|   `-- config.toml        # Cấu hình Streamlit
|-- pytest.ini             # Cấu hình kiểm thử
|-- .gitignore
|-- data/                  # Dữ liệu cục bộ, không lưu trên GitHub
|   |-- raw/               # Phụ tải và thời tiết theo năm
|   |-- external/          # Lịch ngày lễ
|   |-- interim/           # Dữ liệu trung gian
|   `-- processed/         # Dữ liệu sạch cho phân tích và dashboard
|-- src/phu_tai_dien/
|   |-- __init__.py        # Sáu hàm công khai
|   |-- cau_hinh.py        # Đọc và kiểm tra cấu hình
|   |-- lop_co_so.py       # Lớp trừu tượng và ngoại lệ
|   |-- nap.py             # Nạp dữ liệu
|   |-- lam_sach.py        # Làm sạch và ghép bảng
|   |-- phan_tich.py       # Tổng hợp và phân tích
|   `-- bieu_do.py         # Vẽ biểu đồ
|-- tests/
|   |-- du_lieu_mau/       # 7 tệp CSV mẫu
|   |-- conftest.py        # Dữ liệu dùng chung cho kiểm thử
|   |-- test_nap.py
|   |-- test_lam_sach.py
|   |-- test_phan_tich.py
|   |-- test_bieu_do.py
|   `-- test_dashboard.py
|-- notebooks/
|   `-- 1.0-khao-sat-ban-dau.ipynb
|-- ket_qua/               # Kết quả tạo khi chạy, không lưu trên GitHub
|   |-- hinh/              # 11 biểu đồ PNG
|   |-- bang/              # 6 bảng CSV
|   |-- tom_tat.json
|   `-- nhat_ky.log
`-- tai_lieu/
    |-- BAO_CAO.pdf
    `-- SLIDE.pdf
```

Luong du lieu mot chieu: `raw/external` -> `processed` -> `ket_qua`.
Chay lai `tat-ca` tu du lieu tho de tao lai `data/processed/` va `ket_qua/`.

## Danh sach lop
| Lop | Tep | Trach nhiem |
|---|---|---|
| CauHinh | src/phu_tai_dien/cau_hinh.py | Doc cau_hinh.yaml, kiem tra gia tri va cung cap duong dan, nguong, seed, danh sach vung cho cac lop khac. |
| LoiDuLieu | src/phu_tai_dien/lop_co_so.py | Ngoai le goc cua chuong trinh, ke thua Exception. |
| ThieuCotError | src/phu_tai_dien/lop_co_so.py | Ngoai le bao mot cot bat buoc khong co trong bang (ke thua LoiDuLieu). |
| NguonDuLieu | src/phu_tai_dien/lop_co_so.py | Lop truu tuong (abc): `doc()` tra DataFrame, `nap()` kiem tra cot bat buoc, `__len__`, `__repr__`. |
| _NguonTheoNam | src/phu_tai_dien/nap.py | Cung cấp quy trình chung để đọc CSV, kiểm tra dữ liệu đã lưu và tải dữ liệu theo từng năm cho hai nguồn phụ tải và thời tiết. |
| NguonCSV | src/phu_tai_dien/nap.py | Nhận diện nguồn theo tên cột, kiểm tra các cột bắt buộc và đọc một tệp CSV hoặc thư mục chứa các tệp cùng nguồn. |
| NguonEnergyCharts | src/phu_tai_dien/nap.py | Goi API phu tai theo nam, dem cache CSV vao data/raw/ va doc lai theo ten cot. |
| NguonOpenMeteo | src/phu_tai_dien/nap.py | Goi API thoi tiet cho 16 vung trong mot yeu cau, luu bang dai (cot `bang`) va doc lai. |
| NguonNgayLe | src/phu_tai_dien/nap.py | Sinh ngay_le_de.csv bang python-holidays (co dinh ngon ngu) va doc lai. |
| BoLamSach | src/phu_tai_dien/lam_sach.py | Lam sach tung bang: ep kieu, doi ten cot, xu ly thieu, trung, bat thuong; dem so dong bi xu ly. |
| BoGhepBang | src/phu_tai_dien/lam_sach.py | Tinh nhiet do trung binh co trong so cua 16 vung, gop phu tai ve gio, ghep voi ngay le; kiem tra so dong truoc va sau khi ghep. |
| BoPhanTich | src/phu_tai_dien/phan_tich.py | Tong hop phu tai theo gio, nhom nhiet do, loai ngay, giai doan dai dich va tra loi cau hoi. |
| BoVeBieuDo | src/phu_tai_dien/bieu_do.py | Ve cac bieu do va luu thanh tep png vao thu muc dau ra. |

- `_NguonTheoNam`, `NguonCSV` và `NguonNgayLe` kế thừa trực tiếp từ `NguonDuLieu`. Hai lớp `NguonEnergyCharts` và `NguonOpenMeteo` kế thừa từ `_NguonTheoNam`.
- Quan he chua: `BoGhepBang` chua cac bang tu `NguonDuLieu`; `BoPhanTich` va `BoVeBieuDo` nhan `CauHinh`.
- Phuong thuc dac biet cai de: `__repr__`, `__len__`. `@property` nam trong `NguonDuLieu` va
  `NguonOpenMeteo`; `@staticmethod` nam trong `NguonDuLieu` va `NguonOpenMeteo`.
- Sau ham cong khai cua goi `phu_tai_dien`: `nap_du_lieu`, `lam_sach`, `thong_ke_lam_sach`,
  `tong_hop`, `tra_loi_cau_hoi`, `ve_bieu_do`.

Bang nay phai khop voi ma that khi nop bai.

## Quyet dinh lam sach du lieu
| Khuyet tat | Cach xu ly | Ly do chon |
|---|---|---|
| Kieu du lieu sai: cot thoi gian la chuoi, hai nguon hai dinh dang (co va khong co mui gio) | Ep ve datetime UTC; gia tri khong ep duoc thi dung va bao loi ro | Phep ghep theo khoa gio va gop theo gio can dung kieu thoi gian |
| Gia tri thieu: cot Nuclear thieu 24.964 o nam 2023; cot lech luoc do giua cac nam (Nuclear, Fossil coal-derived gas) | Chon cot theo ten, loai cot khong dung; thieu o cot dung thi noi suy tuyen tinh toi da 3 gio, dai hon thi loai dong | Cot nay khong phuc vu cau hoi; khoang thieu ngan khong lam lech dang duong tai |
| Danh muc/ten cot chua chuan (khoang trang, dau `/`, chu hoa; hai nguon dat ten khac nhau) | Doi ten theo `anh_xa_cot` trong cau_hinh.yaml sang snake_case khong dau, co don vi | Ten thong nhat de ghep bang va doc ma de dang |
| Ban ghi trung | Khu trung theo (thoi_diem_utc, bang), giu ban ghi dau tien, dem so dong bi loai | Mot thoi diem va mot vung chi co mot gia tri. Trong du lieu that bang 0, duoc chung minh bang tep mau co chu y |
| Phụ tải `Load` có 12 mốc bất thường thuộc 8 cụm. Ví dụ, cụm ngày 29/10/2026 kéo dài từ 18:15 đến 19:00 UTC. | So sanh voi trung vi truot 9 diem, lech tren 8% thi coi la thieu roi noi suy | Z-score toan cuc khong bat duoc; day la loi do nghi van, ghi ro la gia dinh |
| Load am hoac bang khong | Coi la loi do (chi ap dung cho Load) | Phu tai luoi khong the am hoac khong |
| Residual load am, ty le tai tao tren 100% | Giu nguyen | Hop le: dien gio va mat troi co the vuot phu tai |
| Doi gio mua he (ngay 23 hoac 25 gio) | Ghep theo gio UTC, chi doi sang Europe/Berlin sau khi ghep | Tranh gio bi trung hoac mat khi doi gio |
| Phu tai moc 15 phut, thoi tiet moc 1 gio | Gop phu tai ve gio bang trung binh | Cung muc gio de ghep |
| 16 vung, nhiet do moi vung | Trung binh co trong so dan so; thieu mot vung o mot gio thi chia lai trong so | Phu tai la toan quoc, noi dan cu nhieu anh huong nhieu hon |
| Khoa khong khop khi ghep | Ghep `inner` theo thoi_diem_utc, dem so gio khong co cap, ghi nhat ky | Khong de phep ghep am tham mat du lieu |
| 12 ngay le roi vao cuoi tuan | Phan loai uu tien "le" | Co quy tac ro rang, co kiem thu |

So dong that truoc/sau tung buoc ghi o `ket_qua/tom_tat.json` va `ket_qua/nhat_ky.log`.
Trong phần làm sạch của Hải, mỗi giờ chỉ được tính trung bình khi có đủ bốn mốc phụ tải 15 phút sau nội suy. Bảng phụ tải theo giờ sau đó được ghép với bảng thời tiết theo giờ UTC.

Với bộ CSV dùng cho báo cáo, `tat-ca` cho 60.623 giờ sau ghép, từ 01:00 ngày
01/01/2020 đến 23:00 ngày 30/11/2026 theo giờ Berlin. Giờ đầu tiên của ngày
01/01/2020 không có dữ liệu thời tiết tương ứng.

## Ket qua chinh
Kết quả COVID-19 được tính lại từ bảng sạch bằng `python chay.py --giai-doan phan-tich`.
Trong `ket_qua/tom_tat.json`, khóa `ket_qua` chứa mức thay đổi từng năm
(`thay_doi_<năm>_pct`) và chênh lệch đã điều chỉnh theo độ lạnh (`did_hdd_mw`).
Gia tri MW duoc lam tron den so nguyen, muc thay doi phan tram den hai chu so thap phan.

| Chi so | Gia tri |
|---|---|
| So dong tho / so dong sach | 242.496 dong phu tai, 969.984 dong thoi tiet, 63 dong ngay le / 60.623 gio sau ghep |
| Phu tai trung binh mua dong / mua he (MW) | 59.182 / 50.454 |
| Chenh lech ngay lam viec - ngay nghi/le (MW) | 9.970; nhom ret dam: 8.814; nhom nong: 10.899 |
| Gio dinh Load theo nam / theo mua | 11 gio o tung nam; 18 gio mua dong, 11 gio o ba mua con lai |
| Gio dinh Residual load theo nam | 19 gio nam 2020; 19 va 20 gio dong hang nam 2023 (69 ngay moi gio); 20 gio o cac nam con lai |
| Mức thay đổi phụ tải trung bình ngày làm việc | 2020–2021 giảm 11,36%, 2023–2024 giảm 7,71%, 2024–2025 giảm 8,87%, 2025–2026 giảm 6,42% |
| Chênh lệch kép điều chỉnh theo độ lạnh (HDD) | −1.986 MW |

Theo [quyết định ngày 13/12/2020 của Đức, mục 5](https://www.bundesregierung.de/resource/blob/997532/1827366/69441fb68435a7199b3d3a89bff2c0e6/2020-12-13-beschluss-mpk-data.pdf#page=3),
nhóm lấy thời hạn ban đầu từ 16/12/2020 đến hết 10/01/2021 và 26 ngày liền trước
(20/11–15/12). Mỗi ngày làm việc có trọng số bằng nhau. Kỳ trước có 18 ngày làm việc
(64.844 MW), kỳ trong có 16 ngày (57.479 MW). Cột `nam` trong `dai_dich.csv` chỉ
năm bắt đầu kỳ. Trên trang COVID-19, chọn 2020 sẽ bao gồm cả đầu tháng 1/2021.

Bieu do nam trong `ket_qua/hinh/`, bang nam trong `ket_qua/bang/`.

Chạy `python chay.py --giai-doan bieu-do` từ bảng sạch để xuất 11 hình.
Ngoài bốn hình về nhịp ngày, giờ đỉnh, chênh lệch theo nhiệt độ và đại dịch,
chương trình tạo thêm bảy hình sau. Các hình mới dùng GW (1 GW = 1.000 MW).

| Tên ảnh | Nội dung |
|---|---|
| `chenh_lech_gio_mua.png` | Phụ tải ngày làm việc trừ ngày nghỉ/lễ theo 24 giờ và bốn mùa |
| `nhiet_do_phu_tai.png` | Quan sát theo giờ và trung bình theo từng độ C, tách hai nhóm ngày |
| `phu_tai_du.png` | Phụ tải, phụ tải dư và điện mặt trời trung bình theo giờ địa phương |
| `phu_tai_theo_mua.png` | Phụ tải trung bình theo mùa |
| `xu_huong_thang.png` | Phụ tải trung bình theo tháng địa phương có dữ liệu |
| `phan_bo_phu_tai.png` | Biểu đồ hộp theo nhóm nhiệt độ và số giờ quan sát |
| `tuong_quan_thoi_tiet.png` | Hệ số Pearson giữa phụ tải và các biến thời tiết, ô trống khi không xác định |

Gioi han:
- Nam 2026 chua tron nam (den 2026-11-30).
- Ngay le chi la le toan quoc, khong co le rieng tung bang.
- Thoi tiet chi lay tai 1 thanh pho moi bang; trong so la dan so, khong phai trong so theo tai.
  Trọng số `vung[].dan_so_trieu` trong [cau_hinh.yaml](cau_hinh.yaml) dùng [dân số từng bang ngày 31/12/2024 theo Destatis](https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bevoelkerung/Bevoelkerungsstand/tabelle-geschlechtseintrag-2024.html), tính bằng triệu người và giữ cố định cho giai đoạn 2020–2026.
- Phu tai la toan quoc, khong tach theo vung.
- Dùng cùng ngày tháng trong các kỳ bắt đầu năm 2023, 2024, 2025 làm đối chứng.
  Đã loại cuối tuần và ngày lễ toàn quốc. Lịch nghỉ riêng của doanh nghiệp quanh Giáng sinh
  và năm mới có thể khác nhau giữa các năm. DiD cần giả định xu hướng song song.

## Moi truong
- Các thư viện trong `requirements.txt` yêu cầu Python 3.12 trở lên.
- Nhóm đã chạy phân tích và vẽ biểu đồ bằng Python 3.14.5 trên Windows.
- Thu vien: xem `requirements.txt` (ghim `==`), gom ca `holidays`
- Seed ngau nhien: khai bao trong `cau_hinh.yaml`

## Dung trong Python

Tu thu muc goc, chay `$env:PYTHONPATH = "src"` (PowerShell) hoac `export PYTHONPATH=src` (Bash) truoc khi dung `import phu_tai_dien`.
Notebook khảo sát trong `notebooks/` tự thiết lập đường dẫn. Mở bằng Jupyter hoặc VS Code và chọn kernel của môi trường dự án.

- `data/processed/phu_tai_theo_gio.csv` có 24 cột. Tệp `phu_tai_theo_gio.json` cùng thư mục ghi số dòng thô và thống kê làm sạch.
- Giai đoạn phân tích tạo 6 bảng CSV trong `ket_qua/bang/`.
- Báo cáo và slide nằm trong `tai_lieu/`. Từ điển dữ liệu nằm ở `tu_dien_du_lieu.md` tại thư mục gốc.
