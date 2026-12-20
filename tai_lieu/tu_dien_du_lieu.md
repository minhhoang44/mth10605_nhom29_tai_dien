# Từ điển dữ liệu

Tài liệu này quy định ý nghĩa, kiểu, đơn vị, miền hợp lệ và ví dụ của từng cột dữ liệu trong đồ án.
Văn bản giải thích viết tiếng Việt có dấu. **Tên cột, tên biến, tên tệp dùng trong mã nguồn không dấu**
(đặt trong dấu `backtick`).

Trạng thái xác nhận: các mục ghi "đã xác nhận" được kiểm tra bằng dữ liệu thật (tệp Energy-Charts
2020–2026, mẫu Open-Meteo 16 vùng ngày 2024-01-01 đến 2024-01-03, mẫu Energy-Charts 2026-11-28 đến 2026-11-30).
Mục ghi "chưa xác nhận" phải kiểm tra lại sau khi tải toàn bộ dữ liệu mới.

## 1. Quy ước chung

| Nội dung | Quy định |
|---|---|
| Đặt tên cột | `snake_case`, không dấu, không khoảng trắng; hậu tố là đơn vị: `_mw`, `_c`, `_pct`, `_mm`, `_kmh`, `_wm2`, `_giay` |
| Thời gian | Khoá ghép là `thoi_diem_utc` (kiểu datetime có múi giờ UTC). Chỉ đổi sang giờ Đức (`Europe/Berlin`) sau khi ghép |
| Nhãn giờ | Nhãn là **thời điểm bắt đầu** của khoảng. Ví dụ giờ `2024-01-01 00:00 UTC` gồm 4 mốc 00:00, 00:15, 00:30, 00:45 |
| Giá trị thiếu | Biểu diễn bằng `NaN` (không dùng 0, -1 hay chuỗi rỗng để thay thế) |
| Đơn vị | Phụ tải và công suất: MW; nhiệt độ: °C; gió: km/h; bức xạ: W/m²; thời lượng nắng: giây; phần trăm: 0–100 |
| Dấu thập phân | Dấu chấm (`.`) trong tệp CSV và trong mã |
| Mã hoá tệp | UTF-8 |
| Ngày lễ | Tra cứu theo **ngày địa phương của Đức**, không theo ngày UTC |

## 2. Nguồn 1: Phụ tải điện Đức (Energy-Charts)

- Tệp: `data/raw/energy_charts_de_<nam>.csv`, mỗi năm một tệp (2020–2026), toàn quốc.
- Mốc 15 phút, giờ UTC. Tệp 2020 bắt đầu từ `2019-12-31 23:00` UTC (tức 00:00 giờ Đức), mỗi tệp cắt theo ngày giờ Đức.
- Đã có 241.824 dòng đến 2026-11-23; sau khi tải lại đến 2026-11-30 dự kiến 242.496 dòng (chưa xác nhận).
- Các tệp là CSV do mã tải tạo ra từ JSON của API; cột `timestamp_utc` được sinh từ `unix_seconds`.

### 2.1 Cột được dùng

| Cột thô | Cột chuẩn | Kiểu | Đơn vị | Miền hợp lệ | Ý nghĩa và chú thích |
|---|---|---|---|---|---|
| `timestamp_utc` | `thoi_diem_utc` | datetime (UTC) | - | 2019-12-31 23:00 đến 2026-11-30 22:45 | Thời điểm đầu mốc 15 phút. Lưu dạng chuỗi có hậu tố `+0000`, phải ép kiểu |
| `Load` | `phu_tai_mw` | float | MW | lớn hơn 1; quan sát 27.933 – 81.614 | Phụ tải lưới toàn quốc. Là đại lượng chính của đề tài |
| `Residual load` | `phu_tai_du_mw` | float | MW | có thể âm | Phụ tải trừ điện gió và điện mặt trời. Âm là hợp lệ (gió, mặt trời dư) |
| `Solar` | `dien_mat_troi_mw` | float | MW | từ 0 trở lên | Công suất điện mặt trời; bằng 0 vào ban đêm |
| `Wind onshore` | `gio_tren_bo_mw` | float | MW | từ 0 trở lên | Điện gió trên bờ |
| `Wind offshore` | `gio_ngoai_khoi_mw` | float | MW | từ 0 trở lên | Điện gió ngoài khơi |
| `Renewable share of load` | `ty_le_tai_tao_pct` | float | % | có thể vượt 100 | Tỷ lệ điện tái tạo so với phụ tải. Vượt 100% là hợp lệ (quan sát tối đa khoảng 152%) |

### 2.2 Cột không dùng (bỏ khi đọc)

`unix_seconds` (trùng với `timestamp_utc`, đã kiểm tra) và các cột nguồn phát khác: `Hydro pumped storage consumption`,
`Cross border electricity trading`, `Hydro Run-of-River`, `Biomass`, `Fossil brown coal / lignite`, `Fossil hard coal`,
`Fossil oil`, `Fossil coal-derived gas`, `Fossil gas`, `Geothermal`, `Hydro water reservoir`, `Hydro pumped storage`,
`Others`, `Waste`, `Renewable share of generation`, và `Nuclear` (chỉ có ở 2020–2023).
Hai cột `Hydro pumped storage consumption` và `Cross border electricity trading` có giá trị âm theo quy ước dấu
(tiêu thụ, xuất khẩu), hợp lệ.

### 2.3 Ví dụ bản ghi (đã xác nhận, tệp 2024)

| `timestamp_utc` | `Load` | `Residual load` | `Solar` | `Wind onshore` | `Wind offshore` | `Renewable share of load` |
|---|---|---|---|---|---|---|
| 2024-01-01 00:00:00+0000 | 39336.8 | 4643.1 | 0.0 | 29226.7 | 5467.0 | 106.0 |

Ví dụ trên cho thấy `Residual load` thấp và `ty_le_tai_tao_pct` vượt 100% lúc gió mạnh ban đêm.

### 2.4 Lưu ý

- Tập cột khác nhau giữa các năm (`Nuclear` chỉ 2020–2023, trong tệp 2023 thiếu 24.964 ô; `Fossil coal-derived gas` chỉ từ 2023).
  Phải **chọn cột theo tên** trước khi nối các tệp.
- JSON gốc của API có khoá `deprecated` (False) ở mức ngoài cùng, không phải cột dữ liệu.
- Có 3 cụm giá trị `Load` bất thường cục bộ (2020-03-29 00:45, 2026-03-28 00:00, 2026-10-29 18:15–19:00 UTC); xem mục 8.

## 3. Nguồn 2: Thời tiết theo giờ (Open-Meteo)

- Tệp: `data/raw/open_meteo_de_<nam>.csv`, mỗi năm một tệp (2020–2026).
- Bảng **dài**: mỗi dòng là một cặp (giờ, vùng), có thêm cột `bang` do mã tải thêm vào. 16 vùng, mốc 1 giờ.
- Giờ UTC (đã xác nhận: `timezone` là GMT, `utc_offset_seconds` là 0). Chuỗi `time` không có múi giờ, phải gán UTC thủ công.
- Dự kiến 16 × 60.624 = 969.984 dòng đến 2026-11-30 (chưa xác nhận).
- JSON trả về là danh sách 16 phần tử theo đúng thứ tự đã gửi; toạ độ thực tế nằm trên lưới, lệch tối đa khoảng 0,085 độ.

| Cột thô | Cột chuẩn | Kiểu | Đơn vị | Miền hợp lệ (đề xuất) | Ý nghĩa và chú thích |
|---|---|---|---|---|---|
| `time` | `thoi_diem_utc` | datetime (UTC) | - | 2020-01-01 00:00 đến 2026-11-30 23:00 | Giờ quan trắc, chuỗi ISO không có múi giờ |
| `bang` | `bang` | chuỗi | - | một trong 16 mã ở mục 5 | Mã bang do mã tải thêm vào, không có trong JSON gốc |
| `temperature_2m` | `nhiet_do_c` | float | °C | từ -40 đến 50 | Nhiệt độ không khí ở độ cao 2 m |
| `apparent_temperature` | `nhiet_do_cam_nhan_c` | float | °C | từ -50 đến 55 | Nhiệt độ cảm nhận (tính cả gió và độ ẩm) |
| `relative_humidity_2m` | `do_am_pct` | int | % | 0 – 100 | Độ ẩm tương đối |
| `precipitation` | `luong_mua_mm` | float | mm | từ 0 trở lên | Lượng mưa trong giờ |
| `cloud_cover` | `may_che_phu_pct` | int | % | 0 – 100 | Độ che phủ mây |
| `shortwave_radiation` | `buc_xa_wm2` | float | W/m² | từ 0 trở lên | Bức xạ sóng ngắn; bằng 0 ban đêm |
| `sunshine_duration` | `thoi_gian_nang_giay` | float | giây | 0 – 3600 | Thời gian có nắng trong giờ |
| `is_day` | `ty_le_ban_ngay` | int (0/1) | - | 0 hoặc 1 | 1 nếu là ban ngày. Sau khi lấy trung bình trọng số thành tỷ lệ dân số đang ở ban ngày |
| `wind_speed_10m` | `toc_do_gio_10m_kmh` | float | km/h | từ 0 trở lên | Tốc độ gió ở độ cao 10 m |
| `wind_speed_100m` | `toc_do_gio_100m_kmh` | float | km/h | từ 0 trở lên | Tốc độ gió ở độ cao 100 m (liên quan điện gió) |

### 3.1 Ví dụ bản ghi (đã xác nhận, mẫu 2024-01-01)

| `bang` | `time` | `temperature_2m` | `apparent_temperature` | `relative_humidity_2m` | `precipitation` | `cloud_cover` | `shortwave_radiation` | `sunshine_duration` | `is_day` | `wind_speed_10m` | `wind_speed_100m` |
|---|---|---|---|---|---|---|---|---|---|---|---|
| NW | 2024-01-01T00:00 | 7.2 | 2.9 | 78 | 0.0 | 89 | 0.0 | 0.0 | 0 | 19.1 | 32.9 |

### 3.2 Lưu ý

- Các giá trị quan sát trong mẫu 3 ngày: nhiệt độ 1,7 – 11,5 °C, độ ẩm 46 – 97%, gió 10 m từ 5,0 – 37,1 km/h.
  Dữ liệu thật dài hơn sẽ có miền rộng hơn.
- API không ổn định: thỉnh thoảng trả lỗi HTTP 500 hoặc nội dung rỗng; mã tải phải thử lại (xem `cau_hinh.yaml`, mục `goi_api`).

## 4. Nguồn 3: Ngày lễ toàn quốc

- Tệp: `data/external/ngay_le_de.csv`, 63 dòng (2020–2026), sinh bằng thư viện `holidays`
  (`country_holidays("DE", language="en_US")`), chỉ lễ toàn quốc, không có lễ riêng từng bang.
- Phải cố định `language="en_US"`: nếu không, tên ngày lễ có thể ra tiếng Đức tuỳ máy chạy.

| Cột | Kiểu | Miền hợp lệ | Ý nghĩa và chú thích |
|---|---|---|---|
| `ngay` | date (YYYY-MM-DD) | 2020-01-01 đến 2026-12-26 | Ngày lễ theo ngày địa phương của Đức |
| `ten_ngay_le` | chuỗi | 9 tên: New Year's Day, Good Friday, Easter Monday, Labor Day, Ascension Day, Pentecost Monday, German Unity Day, Christmas Day, Second Day of Christmas | Tên ngày lễ bằng tiếng Anh |

Ví dụ bản ghi: `ngay` = `2020-04-10`, `ten_ngay_le` = `Good Friday`.
Có 12 ngày lễ rơi vào cuối tuần (ví dụ `2021-12-25` là thứ Bảy, Christmas Day); xem quy tắc ở mục 7.

## 5. Mã vùng (cột `bang`)

Mỗi bang lấy một thành phố làm điểm đo. Trọng số cố định là [dân số bang ngày 31/12/2024 theo Destatis](https://www.destatis.de/DE/Themen/Gesellschaft-Umwelt/Bevoelkerung/Bevoelkerungsstand/tabelle-geschlechtseintrag-2024.html), tính bằng triệu người. Tổng 16 bang là 83.577.140 người.

| `bang` | Bang | Thành phố lấy mẫu (`thanh_pho`) | Dân số (triệu) |
|---|---|---|---|
| NW | Nordrhein-Westfalen | Koln | 18,034454 |
| BY | Bayern | Munchen | 13,248928 |
| BW | Baden-Württemberg | Stuttgart | 11,245898 |
| NI | Niedersachsen | Hannover | 8,004489 |
| HE | Hessen | Frankfurt | 6,280793 |
| RP | Rheinland-Pfalz | Mainz | 4,129569 |
| SN | Sachsen | Dresden | 4,042422 |
| BE | Berlin | Berlin | 3,685265 |
| SH | Schleswig-Holstein | Kiel | 2,959517 |
| BB | Brandenburg | Potsdam | 2,556747 |
| ST | Sachsen-Anhalt | Magdeburg | 2,135597 |
| TH | Thüringen | Erfurt | 2,100277 |
| HH | Hamburg | Hamburg | 1,862565 |
| MV | Mecklenburg-Vorpommern | Schwerin | 1,573597 |
| SL | Saarland | Saarbrucken | 1,012141 |
| HB | Bremen | Bremen | 0,704881 |

Nhiệt độ cả nước tại một giờ = tổng (nhiệt độ vùng × dân số vùng) chia tổng dân số các vùng có dữ liệu.
Nếu một vùng thiếu giá trị ở giờ đó thì trọng số được chia lại cho các vùng còn lại (không coi thiếu là 0).

## 6. Bảng sau làm sạch (`data/processed/`)

Mỗi dòng là một giờ. Phụ tải gộp từ 4 mốc 15 phút bằng **trung bình**; thời tiết 16 vùng gộp bằng **trung bình trọng số dân số**.

| Cột | Kiểu | Đơn vị | Ý nghĩa và cách tính |
|---|---|---|---|
| `thoi_diem_utc` | datetime (UTC) | - | Khoá ghép, nhãn giờ bắt đầu |
| `thoi_diem_dia_phuong` | datetime (Europe/Berlin) | - | Đổi từ UTC sau khi ghép (UTC+1 mùa đông, UTC+2 mùa hè) |
| `phu_tai_mw` | float | MW | Trung bình 4 mốc của `Load` |
| `phu_tai_du_mw` | float | MW | Trung bình 4 mốc của `Residual load` |
| `dien_mat_troi_mw` | float | MW | Trung bình 4 mốc của `Solar` |
| `gio_tren_bo_mw` | float | MW | Trung bình 4 mốc của `Wind onshore` |
| `gio_ngoai_khoi_mw` | float | MW | Trung bình 4 mốc của `Wind offshore` |
| `ty_le_tai_tao_pct` | float | % | Trung bình 4 mốc của `Renewable share of load` |
| `nhiet_do_c` | float | °C | Nhiệt độ trung bình trọng số 16 vùng |
| `nhiet_do_cam_nhan_c`, `do_am_pct`, `luong_mua_mm`, `may_che_phu_pct`, `buc_xa_wm2`, `thoi_gian_nang_giay`, `ty_le_ban_ngay`, `toc_do_gio_10m_kmh`, `toc_do_gio_100m_kmh` | float | như mục 3 | Trung bình trọng số 16 vùng (không làm tròn thành số nguyên) |
| `nam` | int | - | Năm theo giờ địa phương |
| `gio` | int (0–23) | - | Giờ theo giờ địa phương |
| `mua_trong_nam` | chuỗi | - | `dong`, `xuan`, `he`, `thu` (mục 7) |
| `la_ngay_le` | bool | - | `True` nếu ngày địa phương nằm trong `ngay_le_de.csv` |
| `loai_ngay` | chuỗi | - | `lam_viec`, `cuoi_tuan`, `le` (mục 7) |
| `nhom_nhiet_do` | chuỗi | - | `ret_dam`, `mat`, `on_hoa`, `nong` (mục 7) |

### 6.1 Ví dụ một dòng (tính từ dữ liệu thật, 2024-01-01 00:00 UTC)

Phụ tải lấy từ tệp Energy-Charts 2024 (trung bình 4 mốc 00:00–00:45), thời tiết tính từ mẫu 16 vùng với trọng số ở mục 5.

| Cột | Giá trị |
|---|---|
| `thoi_diem_utc` | 2024-01-01 00:00:00+00:00 |
| `thoi_diem_dia_phuong` | 2024-01-01 01:00:00+01:00 |
| `phu_tai_mw` | 38818.1 |
| `phu_tai_du_mw` | 4452.0 |
| `dien_mat_troi_mw` | 0.0 |
| `gio_tren_bo_mw` | 29017.4 |
| `gio_ngoai_khoi_mw` | 5348.8 |
| `ty_le_tai_tao_pct` | 106.6 |
| `nhiet_do_c` | 5.53 |
| `nhiet_do_cam_nhan_c` | 1.27 |
| `do_am_pct` | 80.2 |
| `luong_mua_mm` | 0.02 |
| `may_che_phu_pct` | 91.6 |
| `buc_xa_wm2` | 0.0 |
| `thoi_gian_nang_giay` | 0.0 |
| `ty_le_ban_ngay` | 0.0 |
| `toc_do_gio_10m_kmh` | 17.10 |
| `toc_do_gio_100m_kmh` | 31.43 |
| `nam` | 2024 |
| `gio` | 1 |
| `mua_trong_nam` | `dong` |
| `la_ngay_le` | `True` (New Year's Day) |
| `loai_ngay` | `le` |
| `nhom_nhiet_do` | `mat` (5,53 °C nằm trong khoảng lớn hơn 0 đến 10) |

So sánh để thấy tác dụng của trọng số tại giờ này: chỉ Berlin là 5,0 °C, chỉ Bayern là 3,2 °C, trung bình cộng đều 16 vùng là 5,61 °C,
trung bình trọng số dân số là 5,53 °C.

## 7. Giá trị phân loại

| Cột | Giá trị | Quy tắc |
|---|---|---|
| `mua_trong_nam` | `dong` | tháng 12, 1, 2 |
| | `xuan` | tháng 3, 4, 5 |
| | `he` | tháng 6, 7, 8 |
| | `thu` | tháng 9, 10, 11 |
| `nhom_nhiet_do` | `ret_dam` | `nhiet_do_c` nhỏ hơn hoặc bằng 0 |
| | `mat` | lớn hơn 0 đến 10 |
| | `on_hoa` | lớn hơn 10 đến 20 |
| | `nong` | lớn hơn 20 |
| `loai_ngay` | `le` | ngày địa phương nằm trong bảng ngày lễ (**ưu tiên cao nhất**, kể cả khi rơi vào cuối tuần) |
| | `cuoi_tuan` | thứ Bảy hoặc Chủ nhật, không phải ngày lễ |
| | `lam_viec` | còn lại (thứ Hai đến thứ Sáu, không phải ngày lễ) |

Ví dụ: `2021-12-25` là thứ Bảy và là Christmas Day nên `loai_ngay` = `le`.

## 8. Quy tắc kiểm tra hợp lệ (liên hệ với làm sạch)

| Quy tắc | Áp dụng cho | Xử lý khi vi phạm |
|---|---|---|
| `thoi_diem_utc` ép được về datetime UTC | cả hai nguồn | Dừng, báo `LoiDuLieu` kèm số giá trị lỗi |
| Không trùng cặp (`thoi_diem_utc`, `bang`) | thời tiết | Giữ bản ghi đầu tiên, đếm số dòng bị loại |
| `phu_tai_mw` lớn hơn 1 | chỉ `Load` | Coi là lỗi đo, chuyển thành `NaN` rồi nội suy |
| Độ lệch so với trung vị trượt 9 điểm không vượt 8% | `Load` mốc 15 phút (trước khi gộp giờ) | Chuyển thành `NaN` rồi nội suy (3 cụm đã biết ở mục 2.4) |
| Nội suy tuyến tính tối đa 3 giờ liên tiếp | các cột dùng | Thiếu dài hơn thì loại dòng, ghi nhật ký |
| Miền hợp lệ của từng cột thời tiết (mục 3) | thời tiết | Ngoài miền thì coi là `NaN` |
| `ThieuCotError` khi thiếu cột bắt buộc | mọi nguồn | Dừng, báo tên cột và tên nguồn |

## 9. Giá trị trông lạ nhưng hợp lệ (không được loại)

- `ty_le_tai_tao_pct` vượt 100 (tối đa khoảng 152%): điện tái tạo có thể vượt phụ tải.
- `phu_tai_du_mw` âm: điện gió và mặt trời dư.
- `Hydro pumped storage consumption` và `Cross border electricity trading` âm: quy ước dấu, không dùng trong phân tích.
- Hai ngày đổi giờ mỗi năm có 23 hoặc 25 giờ theo giờ địa phương: không phải thiếu hay trùng dữ liệu.
