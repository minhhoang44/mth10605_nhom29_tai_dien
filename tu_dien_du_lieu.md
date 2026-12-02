# Tu dien du lieu

Quy uoc ten cot: snake_case, khong dau, hau to la don vi (_mw, _c, _pct, _mm, _kmh, _wm2, _giay).
Ten cot tho -> ten chuan duoc khai bao trong `cau_hinh.yaml` (muc `anh_xa_cot`).
Muc "chua xac nhan" can kiem tra lai sau khi tai du lieu moi.

## 1. Phu tai dien Duc - Energy-Charts (data/raw/energy_charts_de_<nam>.csv)
7 tep (2020-2026), moc 15 phut, gio UTC, tong 241.824 dong o lan tai cu (den 2026-11-23); du kien 242.496 dong sau khi tai lai den 2026-11-30 (chua xac nhan), toan quoc. Tep 2020 bat dau
2019-12-31 23:00 UTC (= 00:00 gio Duc). Tep do ma tai tao tu JSON cua API; cot `timestamp_utc`
duoc sinh tu `unix_seconds`.

| Cot tho | Cot chuan | Kieu | Y nghia | Don vi | Mien gia tri quan sat |
|---|---|---|---|---|---|
| timestamp_utc | thoi_diem_utc | datetime (UTC) | Thoi diem dau moc 15 phut (luu dang chuoi co +0000) | - | 2019-12-31 23:00 den 2026-11-30 22:45 (du kien sau khi tai lai) |
| Load | phu_tai_mw | float | Phu tai luoi | MW | 27.933 - 81.614 |
| Residual load | phu_tai_du_mw | float | Phu tai tru dien gio va mat troi (co the am, hop le) | MW | co gia tri am |
| Solar | dien_mat_troi_mw | float | San luong dien mat troi | MW | >= 0 |
| Wind onshore | gio_tren_bo_mw | float | San luong dien gio tren bo | MW | >= 0 |
| Wind offshore | gio_ngoai_khoi_mw | float | San luong dien gio ngoai khoi | MW | >= 0 |
| Renewable share of load | ty_le_tai_tao_pct | float | Ty le tai tao trong phu tai (co the vuot 100, hop le) | % | toi da ~152 |
| unix_seconds | (bo) | int | Trung voi timestamp_utc | giay | - |
| cac cot nguon phat con lai | (bo) | float | Khong dung cho cau hoi | MW | - |

Luu y: tap cot khong dong nhat giua cac nam. `Nuclear` chi co o 2020-2023 (nam 2023 co 24.964 o
thieu do ngung hoat dong), `Fossil coal-derived gas` chi co tu 2023. Phai chon cot theo ten khi noi tep.

## 2. Thoi tiet - Open-Meteo (data/raw/open_meteo_de_<nam>.csv)
Tai lai theo thiet ke moi: 16 vung (mot thanh pho cho moi bang), moc 1 gio, gio UTC (yeu cau
`timezone=UTC`), bang dai moi dong la mot (gio, vung). Du kien 16 x 60.624 = 969.984 dong
(chua xac nhan). Chuoi `time` khong co mui gio, phai gan UTC thu cong.

| Cot tho | Cot chuan | Kieu | Y nghia | Don vi | Ghi chu |
|---|---|---|---|---|---|
| time | thoi_diem_utc | datetime (UTC) | Gio quan trac | - | chuoi ISO khong mui gio |
| bang | bang | chuoi | Ma bang (NW, BY, BW, ...) do ma tai them vao, 16 gia tri | - | doi chieu voi `vung` trong cau_hinh.yaml |
| temperature_2m | nhiet_do_c | float | Nhiet do khong khi 2 m | do C | tu du lieu cu: -15,0 den 39,8 (Berlin) |
| apparent_temperature | nhiet_do_cam_nhan_c | float | Nhiet do cam nhan | do C | chua xac nhan |
| relative_humidity_2m | do_am_pct | float | Do am tuong doi | % | 11 - 100 (Berlin) |
| precipitation | luong_mua_mm | float | Luong mua trong gio | mm | 0 - 13,7 (Berlin) |
| cloud_cover | may_che_phu_pct | float | Do che phu may | % | chua xac nhan |
| shortwave_radiation | buc_xa_wm2 | float | Buc xa song ngan | W/m2 | 0 - 876 (Berlin) |
| sunshine_duration | thoi_gian_nang_giay | float | Thoi gian nang trong gio | giay | chua xac nhan (0-3600) |
| is_day | ty_le_ban_ngay | int 0/1 | 1 neu la ban ngay, sau khi lay trung binh trong so thanh ty le dan so | - | chua xac nhan |
| wind_speed_10m | toc_do_gio_10m_kmh | float | Toc do gio 10 m | km/h | 0 - 49,7 (Berlin) |
| wind_speed_100m | toc_do_gio_100m_kmh | float | Toc do gio 100 m | km/h | chua xac nhan |

Cac mien gia tri "(Berlin)" lay tu du lieu cu chi co mot vi tri.

## 3. Ngay le - ngay_le_de.csv (data/external/)
Sinh bang thu vien python-holidays (`country_holidays("DE", language="en_US")`), chi le toan quoc.

| Cot | Cot chuan | Kieu | Y nghia | Mien gia tri |
|---|---|---|---|---|
| ngay | ngay | date | Ngay le toan quoc (ngay dia phuong Duc) | 2020-01-01 den 2026-12-26 |
| ten_ngay_le | ten_ngay_le | chuoi | Ten ngay le (tieng Anh) | 9 ten, 63 dong; 12 ngay roi vao cuoi tuan |

## 4. Bang sau lam sach (data/processed/)
Khoa ghep: `thoi_diem_utc`. Phu tai gop tu 15 phut ve gio (trung binh); thoi tiet 16 vung gop thanh
mot dong moi gio bang trung binh co trong so dan so.

| Cot | Kieu | Y nghia |
|---|---|---|
| thoi_diem_utc | datetime (UTC) | Khoa ghep |
| thoi_diem_dia_phuong | datetime (Europe/Berlin) | Doi tu UTC sau khi ghep |
| phu_tai_mw, phu_tai_du_mw, dien_mat_troi_mw, gio_tren_bo_mw, gio_ngoai_khoi_mw, ty_le_tai_tao_pct | float | Gop gio |
| nhiet_do_c, nhiet_do_cam_nhan_c, do_am_pct, luong_mua_mm, may_che_phu_pct, buc_xa_wm2, thoi_gian_nang_giay, ty_le_ban_ngay, toc_do_gio_10m_kmh, toc_do_gio_100m_kmh | float | Trung binh co trong so 16 vung |
| nam | int | Nam theo gio dia phuong |
| gio | int 0-23 | Gio theo gio dia phuong |
| mua_trong_nam | chuoi | dong / xuan / he / thu (thang 12-2, 3-5, 6-8, 9-11) |
| la_ngay_le | bool | Ngay thuoc ngay_le_de.csv |
| loai_ngay | chuoi | lam_viec / cuoi_tuan / le (le uu tien hon cuoi tuan) |
| nhom_nhiet_do | chuoi | ret_dam / mat / on_hoa / nong (nguong trong cau_hinh.yaml) |
