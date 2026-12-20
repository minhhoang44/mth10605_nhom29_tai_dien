# Nhịp tiêu thụ điện và sự dịch chuyển giờ đỉnh phụ tải tại Đức, 2020–2026

Đồ án cuối kỳ MTH10605 – Python cho Khoa học Dữ liệu, nhóm 29.

Nhóm ghép phụ tải điện toàn quốc với thời tiết của 16 bang và lịch nghỉ lễ.
Trong 60.623 giờ quan sát, phụ tải trung bình mùa đông cao hơn mùa hè **8,73 GW**.

## Cau hoi phan tich

Ở Đức, phụ tải trung bình theo giờ và chênh lệch giữa ngày làm việc với ngày nghỉ
thay đổi ra sao theo nhiệt độ? Giờ đỉnh của tổng phụ tải và phụ tải dư thay đổi
thế nào theo mùa và theo năm?

Nhóm cũng so sánh phụ tải trong đợt phong tỏa cuối năm 2020 với cùng kỳ của
ba năm đối chứng. Phụ tải dư là phần phụ tải còn lại sau khi trừ điện gió và điện mặt trời.

## Nguon du lieu

| Nguồn | Dữ liệu | Tệp dùng cho báo cáo |
|---|---|---|
| [Energy-Charts](https://api.energy-charts.info/public_power) | Phụ tải, phụ tải dư, điện gió, điện mặt trời và tỷ lệ tái tạo toàn quốc, mỗi 15 phút | `data/raw/energy_charts_de_<năm>.csv` · 242.496 dòng |
| [Open-Meteo Archive](https://archive-api.open-meteo.com/v1/archive) | Thời tiết theo giờ tại một thành phố đại diện cho mỗi bang | `data/raw/open_meteo_de_<năm>.csv` · 969.984 dòng |
| [python-holidays](https://pypi.org/project/holidays/) | Lịch nghỉ lễ toàn quốc của Đức do thư viện `holidays` tạo | `data/external/ngay_le_de.csv` · 63 dòng |

Mỗi nguồn API có 7 tệp, từ năm 2020 đến năm 2026. Kỳ khảo sát kết thúc ngày
30/11/2026. Chương trình ghép hai nguồn theo giờ UTC, sau đó dùng giờ Berlin
để xác định ngày làm việc, cuối tuần và ngày lễ.

## Cach chay

### Cài đặt

Nếu đã có mã nguồn, mở thư mục chứa `chay.py` và bỏ qua bước sao chép kho.

```bash
git clone https://github.com/minhhoang44/mth10605_nhom29_tai_dien.git
cd mth10605_nhom29_tai_dien
```

Trên Windows, chạy trong PowerShell.

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Trên Linux hoặc macOS, chạy trong Bash.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

### Chạy với dữ liệu trong bản nộp

Để tái hiện số liệu báo cáo, đặt 14 tệp CSV theo năm trong `data/raw/` và
`ngay_le_de.csv` trong `data/external/`. Hai thư mục này không có trên GitHub.
Từ thư mục gốc, chạy lệnh sau khi đã kích hoạt môi trường ảo.

```bash
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

Lệnh `tat-ca` chạy ngoại tuyến, thực hiện lần lượt các bước `lam-sach`,
`phan-tich` và `bieu-do`. Khi thành công, chương trình in `[xong] tat-ca`.
Xem số liệu trong `ket_qua/tom_tat.json` và nhật ký trong `ket_qua/nhat_ky.log`.

### Tải dữ liệu mới từ API

Nếu chưa có dữ liệu, chạy hai lệnh dưới đây trong một bản sao mới có kết nối mạng.

```bash
python chay.py --giai-doan nap --cau-hinh cau_hinh.yaml
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

Bước `nap` kiểm tra các cột bắt buộc và mốc thời gian trước khi dùng lại tệp.
Với dữ liệu điện, chương trình chấp nhận cả tệp chia năm theo UTC và tệp chia
năm theo giờ Berlin. Khi đã có đủ bộ CSV hợp lệ như trong bản nộp, chạy lại
`nap` sẽ giữ nguyên các tệp thô và không gọi API. Nếu phát hiện tệp không hợp lệ,
chương trình dừng và báo tên tệp để người dùng kiểm tra.

### Kiểm thử

Các bài kiểm thử dùng dữ liệu mẫu trong `tests/du_lieu_mau/` và chạy được
khi không có mạng hoặc thư mục `data/`.

```bash
python -m pytest -q
```

Nhóm đã chạy thành công **36/36 ca kiểm thử**, trong đó có **17 ca nạp dữ liệu**.
Tám ca kiểm tra việc dùng lại tệp điện đã lưu, kể cả ngày đổi giờ ở Berlin
và các trường hợp thiếu mốc, trùng mốc hoặc sai khoảng cách 15 phút.

### Dashboard Streamlit

Sau khi chạy `tat-ca`, mở dashboard từ thư mục gốc.

```bash
python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8502
```

Mở [dashboard](http://127.0.0.1:8502) và giữ cửa sổ dòng lệnh mở. Nhấn Ctrl+C
để dừng. Dashboard đọc `data/processed/phu_tai_theo_gio.csv`. Có thể lọc theo
năm, mùa, loại ngày và nhiệt độ, rồi xuất CSV ở trang Dữ liệu. Để trống bộ lọc
để xem tất cả. Trang COVID-19 cần đủ kỳ trước, kỳ trong và các năm đối chứng.

### Dùng trong Python

Từ thư mục gốc, chạy `$env:PYTHONPATH = "src"` trong PowerShell hoặc
`export PYTHONPATH=src` trong Bash trước khi dùng `import phu_tai_dien`.
Gói cung cấp sáu hàm công khai gồm `nap_du_lieu`, `lam_sach`, `thong_ke_lam_sach`,
`tong_hop`, `tra_loi_cau_hoi` và `ve_bieu_do`.

## Cau truc thu muc

```
.
|-- README.md              # Tổng quan và hướng dẫn chạy
|-- PHAN_CONG.md           # Phân công từng thành viên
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
|   |-- interim/           # Dành cho dữ liệu trung gian, hiện chưa sử dụng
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
    |-- SLIDE.pdf
    `-- tu_dien_du_lieu.md # Mô tả các cột và đơn vị đo
```

Chạy lại `tat-ca` để tạo lại `data/processed/` và `ket_qua/` từ dữ liệu gốc.
Bảng `phu_tai_theo_gio.csv` có 24 cột, được mô tả trong
[từ điển dữ liệu](tai_lieu/tu_dien_du_lieu.md). Tệp `phu_tai_theo_gio.json` cùng thư mục
ghi số dòng của từng nguồn và thống kê làm sạch.

## Danh sach lop

Các đường dẫn trong bảng tính từ `src/phu_tai_dien/`.

| Tên lớp | Tệp | Trách nhiệm |
|---|---|---|
| `CauHinh` | `cau_hinh.py` | Đọc và kiểm tra cấu hình, cung cấp đường dẫn, ngưỡng và thông tin các bang. |
| `LoiDuLieu` | `lop_co_so.py` | Biểu diễn lỗi dữ liệu chung của chương trình. |
| `ThieuCotError` | `lop_co_so.py` | Báo tên cột bắt buộc bị thiếu và đường dẫn tệp nếu có. |
| `NguonDuLieu` | `lop_co_so.py` | Định nghĩa giao diện đọc dữ liệu và kiểm tra cột bắt buộc. |
| `_NguonTheoNam` | `nap.py` | Tổ chức việc tải, kiểm tra và đọc lại các tệp CSV theo năm. |
| `NguonCSV` | `nap.py` | Nhận diện nguồn theo tên cột và đọc tệp hoặc thư mục CSV. |
| `NguonEnergyCharts` | `nap.py` | Chuyển phản hồi của Energy-Charts thành bảng điện theo mốc 15 phút. |
| `NguonOpenMeteo` | `nap.py` | Chuyển dữ liệu thời tiết thành bảng theo giờ và mã bang. |
| `NguonNgayLe` | `nap.py` | Tạo và đọc lịch nghỉ lễ toàn quốc. |
| `BoLamSach` | `lam_sach.py` | Chuẩn hóa từng bảng, xử lý giá trị thiếu, trùng và bất thường. |
| `BoGhepBang` | `lam_sach.py` | Tổng hợp điện và thời tiết theo giờ rồi ghép với lịch nghỉ lễ. |
| `BoPhanTich` | `phan_tich.py` | Tính phụ tải, chênh lệch giữa các nhóm ngày, giờ đỉnh và mức thay đổi trong kỳ phong tỏa. |
| `BoVeBieuDo` | `bieu_do.py` | Vẽ biểu đồ từ bảng dữ liệu và lưu ảnh PNG. |

`NguonCSV`, `NguonNgayLe` và `_NguonTheoNam` kế thừa `NguonDuLieu`.
`NguonEnergyCharts` và `NguonOpenMeteo` dùng chung quy trình tải của `_NguonTheoNam`.
`BoGhepBang` tạo và giữ một `BoLamSach` để xử lý từng nguồn trước khi ghép.

## Quyet dinh lam sach du lieu

| Khuyết tật hoặc đặc điểm | Cách xử lý | Lý do |
|---|---|---|
| Dấu thời gian có nhiều định dạng | Chuyển về UTC và báo lỗi nếu không đọc được mốc giờ. | Ghép đúng giờ khi Berlin đổi giờ mùa hè. |
| Cột Nuclear thiếu 24.964 ô năm 2023, số cột thay đổi theo năm | Chọn các cột cần dùng theo tên trong `anh_xa_cot`. | Phân tích không dùng sản lượng điện hạt nhân. |
| Tên cột và mã bang chưa thống nhất | Đổi tên cột theo cấu hình, bỏ khoảng trắng và viết hoa mã bang. | Tránh tách một bang thành nhiều nhóm. |
| Khóa trùng | Giữ bản ghi đầu tiên cho mỗi khóa, thêm mã bang vào khóa thời tiết. | Nhiều bang có thể có số đo cùng giờ. Bộ CSV báo cáo có 0 khóa trùng. |
| Phụ tải thấp bất thường hoặc lệch trên 8% so với trung vị trượt 9 mốc | Đánh dấu thiếu theo ngưỡng trong `cau_hinh.yaml`. Có 12 mốc lệch trung vị. | Hạn chế ảnh hưởng của số đo nghi lỗi đến trung bình giờ. |
| Khoảng thiếu trong chuỗi số đo | Nội suy tuyến tính tối đa 3 giờ nếu có đủ hai đầu, loại dòng còn thiếu. | Tránh ước lượng trên khoảng dài. |
| Phụ tải dư âm hoặc tỷ lệ tái tạo vượt 100% | Giữ nguyên. | Sản lượng điện tái tạo có thể vượt phụ tải. |
| Điện đo mỗi 15 phút, thời tiết đo mỗi giờ | Lấy trung bình bốn mốc điện sau nội suy cho mỗi giờ. | Đưa hai nguồn về cùng tần suất. |
| 16 bang có quy mô dân số khác nhau | Tính trung bình theo dân số và điều chỉnh trọng số khi thiếu bang. | Ước lượng thời tiết đại diện cho cả nước. |
| Hai nguồn lệch mốc đầu và cuối | Chỉ giữ giờ UTC có ở cả hai nguồn. | Mỗi nguồn có 60.624 giờ, trong đó 60.623 giờ khớp nhau. |
| Ngày lễ trùng cuối tuần | Ưu tiên phân loại ngày lễ. | Mỗi ngày chỉ thuộc một nhóm. |

Với bộ CSV báo cáo, bảng sau ghép bắt đầu lúc 01:00 ngày 01/01/2020 và kết thúc
lúc 23:00 ngày 30/11/2026 theo giờ Berlin. Giờ đầu ngày 01/01/2020 thiếu dữ liệu
thời tiết tương ứng.

## Ket qua chinh

Các chỉ số chính nằm trong `ket_qua/tom_tat.json`. Các bảng chi tiết nằm trong
`ket_qua/bang/`. Giá trị MW dưới đây được làm tròn đến số nguyên.

| Chỉ số | Kết quả |
|---|---|
| Phụ tải trung bình theo mùa | Đông 59.182 MW, xuân 53.080 MW, hè 50.454 MW, thu 54.699 MW |
| Phụ tải ngày làm việc cao hơn ngày nghỉ/lễ | Rét đậm 8.814 MW, mát 10.127 MW, ôn hòa 9.769 MW, nóng 10.899 MW |
| Đỉnh của đường phụ tải trung bình ngày làm việc rét đậm | 72,31 GW lúc 11 giờ |
| Giờ đỉnh phụ tải phổ biến nhất | 11 giờ ở từng năm. Khi tách theo mùa, mùa đông là 18 giờ và ba mùa còn lại là 11 giờ. |
| Giờ đỉnh phụ tải dư phổ biến nhất | 19 giờ năm 2020. Năm 2023, 19 giờ và 20 giờ cùng có 69 ngày. Các năm khác là 20 giờ. |
| Phụ tải trung bình ngày làm việc trong kỳ phong tỏa so với kỳ trước | Giảm 11,36% năm 2020–2021. Các kỳ đối chứng giảm 7,71% năm 2023–2024, 8,87% năm 2024–2025 và 6,42% năm 2025–2026. |
| Chênh lệch kép sau khi điều chỉnh theo độ lạnh | −1.986 MW |

Theo [quyết định ngày 13/12/2020 của Đức, mục 5](https://www.bundesregierung.de/resource/blob/997532/1827366/69441fb68435a7199b3d3a89bff2c0e6/2020-12-13-beschluss-mpk-data.pdf#page=3),
nhóm lấy thời hạn ban đầu từ 16/12/2020 đến hết 10/01/2021 và 26 ngày liền trước
(20/11–15/12). Mỗi ngày làm việc có trọng số bằng nhau. Kỳ trước có 18 ngày làm việc
(64.844 MW), kỳ trong có 16 ngày (57.479 MW). Cột `nam` trong `dai_dich.csv` chỉ
năm bắt đầu kỳ. Trên trang COVID-19, chọn 2020 sẽ bao gồm cả đầu tháng 1/2021.

### Biểu đồ trong `ket_qua/hinh/`

Chạy `python chay.py --giai-doan bieu-do` từ bảng sạch để xuất 11 hình.
Ngoài bốn hình về nhịp ngày, giờ đỉnh, chênh lệch theo nhiệt độ và đại dịch,
chương trình tạo thêm bảy hình sau. Các biểu đồ công suất dùng GW (1 GW = 1.000 MW).

| Tên ảnh | Nội dung |
|---|---|
| `chenh_lech_gio_mua.png` | Phụ tải ngày làm việc trừ ngày nghỉ/lễ theo 24 giờ và bốn mùa |
| `nhiet_do_phu_tai.png` | Quan sát theo giờ và trung bình theo từng độ C, tách hai nhóm ngày |
| `phu_tai_du.png` | Phụ tải, phụ tải dư và điện mặt trời trung bình theo giờ địa phương |
| `phu_tai_theo_mua.png` | Phụ tải trung bình theo mùa |
| `xu_huong_thang.png` | Phụ tải trung bình theo tháng địa phương có dữ liệu |
| `phan_bo_phu_tai.png` | Biểu đồ hộp theo nhóm nhiệt độ và số giờ quan sát |
| `tuong_quan_thoi_tiet.png` | Hệ số Pearson giữa phụ tải và các biến thời tiết, ô trống khi không xác định |

### Giới hạn của kết quả

- Năm 2026 chỉ có dữ liệu đến hết tháng 11. Lịch nghỉ chỉ gồm ngày lễ toàn quốc.
- Phụ tải được đo cho cả nước. Mỗi bang có một điểm đo thời tiết đại diện.
  Trọng số `vung[].dan_so_trieu` trong [cấu hình](cau_hinh.yaml) dùng
  [dân số từng bang ngày 31/12/2024 theo Destatis](https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bevoelkerung/Bevoelkerungsstand/tabelle-geschlechtseintrag-2024.html),
  tính bằng triệu người và giữ cố định trong suốt kỳ khảo sát.
- Phân tích phong tỏa so sánh cùng ngày tháng trong các kỳ bắt đầu năm 2023,
  2024 và 2025, sau khi loại cuối tuần và ngày lễ toàn quốc. Lịch nghỉ doanh nghiệp
  có thể khác nhau giữa các năm. Ước lượng chênh lệch kép dựa trên giả định
  xu hướng song song nên chưa đủ để khẳng định quan hệ nhân quả.

## Moi truong

- Nhóm đã chạy trên Windows với Python 3.14.5. Dự án yêu cầu Python 3.12 trở lên.
- Phiên bản các thư viện được ghim trong [requirements.txt](requirements.txt).
- Giá trị `ngau_nhien.seed` trong `cau_hinh.yaml` là `20262`.
