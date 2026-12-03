# Phan cong

| MSSV | Ho ten | Mo-dun / lop phu trach | So commit |
|---|---|---|---|
| 24280104 | Thành (A) | lop_co_so.py (bảo trì); nap.py: NguonEnergyCharts, NguonOpenMeteo, NguonNgayLe; test_nap.py | 0 |
| 24280062 | Hải (B) | lam_sach.py: BoLamSach, BoGhepBang; test_lam_sach.py; tests/du_lieu_mau/ | 0 |
| 24280065 | Hoàng (C) | cau_hinh.py: CauHinh; phan_tich.py: BoPhanTich; bieu_do.py: BoVeBieuDo; chay.py; \_\_init\_\_.py; test_phan_tich.py, test_bieu_do.py | 0 |

So commit phai khop lich su Git: `git shortlog -sn`.

---

# Chi tiết phân công

Phần trên là bảng bắt buộc theo đề (giữ nguyên tên cột). Phần dưới giải thích cụ thể từng người làm gì, ở tệp nào.
Văn bản giải thích viết có dấu; tên tệp, lớp, hàm, cột dùng trong code không dấu.

## 0. Nguyên tắc chung

1. **Một người một mảng, không sửa tệp của người khác.** Cần đổi gì ở tệp người khác thì nhắn người đó hoặc mở Pull Request nhỏ để họ duyệt.
2. **Mỗi người làm trên nhánh riêng** (`a-nap`, `b-lam-sach`, `c-phan-tich`), commit thường xuyên, gộp vào `main` qua Pull Request, người khác xem qua rồi mới gộp.
3. **Số commit mỗi người phải phản ánh công việc thật** và khớp `git shortlog -sn`. Không dồn commit vào cuối, không commit hộ nhau.
4. **Không đưa `data/`, `ket_qua/`, `.venv/` lên GitHub** (đã có trong `.gitignore`).
5. **Quy tắc cứng của đề:**
   - `nap_du_lieu` và `lam_sach` **không ghi tệp**. Việc tải từ mạng và ghi `data/raw/` nằm ở một phương thức riêng, chỉ `chay.py --giai-doan nap` mới gọi.
   - `chay.py --giai-doan tat-ca` chạy được hoàn toàn **offline** sau khi giai đoạn `nap` đã tạo các CSV trong `data/raw/` và bảng `data/external/ngay_le_de.csv`.
   - Bảng "Danh sách lớp" trong `README.md` phải khớp với code khi nộp bài.
   - `requirements.txt` chỉ ghi thư viện thật sự được import.
6. **Không tự chèn lỗi vào dữ liệu thô.** Lỗi để chứng minh xử lý đặt trong `tests/du_lieu_mau/` (xem mục B).

## 1. Giao diện công khai và bàn giao giữa ba phần

Gói `phu_tai_dien` xuất đúng sáu hàm sau qua `src/phu_tai_dien/__init__.py` theo mục 5.2 của đề. Mỗi hàm tạo đối tượng của lớp tương ứng rồi gọi phương thức xử lý của lớp.

| Chữ ký bắt buộc | Người phụ trách | Việc của hàm |
|---|---|---|
| `nap_du_lieu(duong_dan: str \| Path) -> pd.DataFrame` | Thành (A) | Đọc dữ liệu từ đường dẫn được truyền vào và trả về một bảng. |
| `lam_sach(df: pd.DataFrame) -> pd.DataFrame` | Hải (B) | Trả về bảng đã làm sạch, giữ nguyên bảng đầu vào. |
| `thong_ke_lam_sach(truoc: pd.DataFrame, sau: pd.DataFrame) -> dict[str, int]` | Hải (B) | Trả về số lượng đã xử lý theo đúng bốn khóa của đề. |
| `tong_hop(df: pd.DataFrame, theo: list[str]) -> pd.DataFrame` | Hoàng (C) | Tổng hợp theo danh sách cột `theo` và trả về một bảng. |
| `tra_loi_cau_hoi(df: pd.DataFrame) -> dict[str, object]` | Hoàng (C) | Trả về các kết quả dùng để trả lời câu hỏi phân tích. |
| `ve_bieu_do(df: pd.DataFrame, thu_muc_ra: str \| Path) -> list[Path]` | Hoàng (C) | Lưu biểu đồ vào `thu_muc_ra` và trả về danh sách đường dẫn ảnh. |

- `thong_ke_lam_sach` trả đúng bốn khóa `gia_tri_thieu`, `ban_ghi_trung`, `kieu_sai`, `danh_muc_chuan_hoa`. Mỗi giá trị là số nguyên. Số giờ không có cặp khi ghép và các số đếm chi tiết khác được ghi vào nhật ký.
- Trong sáu hàm trên, chỉ `ve_bieu_do` được ghi tệp, trong `thu_muc_ra`. Gọi `lam_sach(df)` hai lần trên cùng một bảng phải cho kết quả bằng nhau.
- Tên tệp, ngưỡng và mốc thời gian lấy từ `cau_hinh.yaml` hoặc từ dữ liệu. Sáu hàm phải chạy được với dữ liệu khác có cùng lược đồ cột.
- **Bàn giao nội bộ.** Thành bàn giao ba bảng thô `phu_tai`, `thoi_tiet` và `ngay_le` cho Hải qua phương thức nội bộ. Hải làm sạch và ghép theo giờ UTC, rồi bàn giao một `DataFrame` theo lược đồ ở mục 6 của từ điển dữ liệu. Hoàng dùng bảng này để phân tích, vẽ biểu đồ và tích hợp vào `chay.py`. Các phương thức nội bộ có thể nhận `CauHinh` và nhiều bảng.

**Quy ước về dữ liệu:**
- Tên cột sau làm sạch lấy đúng theo `tu_dien_du_lieu.md` mục 6 và `anh_xa_cot` trong `cau_hinh.yaml`. Hải phụ trách từ điển. Người đề xuất đổi cột phối hợp với Hải để cập nhật từ điển trong cùng Pull Request.
- Khoá thời gian là `thoi_diem_utc` (UTC, có múi giờ); `thoi_diem_dia_phuong` là `Europe/Berlin`.
- Mọi lỗi dữ liệu dùng `LoiDuLieu`; thiếu cột dùng `ThieuCotError` (tệp `lop_co_so.py` đã có).

**Mốc cần có sớm để không ai bị chặn:**
- Ngày 1: C đẩy `cau_hinh.py` (đọc được `cau_hinh.yaml`) lên `main`. B và A cần nó để lấy đường dẫn và tham số.
- Cuối ngày 2, Thành giao ba bảng thô mẫu đọc được offline. Hải giao một bảng sạch mẫu theo giờ, đúng kiểu và tên cột ở mục 6 của từ điển. Bảng mẫu có thể tính tay trước khi hoàn thiện bộ ghép. Hải quản lý các CSV nhỏ trong `tests/du_lieu_mau/`.
- Cùng ngày, Thành và Hải gửi Hoàng tên phương thức, tham số và kiểu kết quả dùng để nối các bước trong `chay.py`.
- Cuối ngày 3, cả nhóm chạy thử từ ba bảng thô mẫu qua bước làm sạch, ghép giờ đến một bảng tổng hợp của Hoàng. Mỗi người sửa lỗi trong mô-đun mình phụ trách.

---

## 2. Người A: Thành — Nạp dữ liệu

**Vai trò:** đưa dữ liệu từ ba nguồn vào chương trình dưới dạng DataFrame đúng cột, và là người duy nhất được gọi mạng.

### Tệp phụ trách

| Tệp | Việc |
|---|---|
| `src/phu_tai_dien/nap.py` | Viết 3 lớp: `NguonEnergyCharts`, `NguonOpenMeteo`, `NguonNgayLe` |
| `tests/test_nap.py` | Kiểm thử các lớp trên |
| `data/raw/`, `data/external/` | Chạy tải dữ liệu thật (không commit) |
| `src/phu_tai_dien/lop_co_so.py` | Bảo trì lớp cơ sở hiện có và hai ngoại lệ dùng chung. A trao đổi với B, C trước khi đổi giao diện. |
| `README.md` | Mục nguồn dữ liệu, cách chạy và các dòng mô tả lớp do A phụ trách. |

A lấy tham số nguồn từ `cau_hinh.yaml` do Hoàng quản lý. Việc nhận bảo trì lớp cơ sở không thay đổi lịch sử đóng góp.

### Việc cần làm

1. **`NguonEnergyCharts(NguonDuLieu)`**
   - Có phương thức `tai_ve()` gọi API Energy-Charts `public_power`, mỗi năm một lần gọi, ghi `data/raw/energy_charts_de_<nam>.csv`. Tham số lấy từ `cau_hinh.yaml` (`nguon.phu_tai`).
   - Chuyển JSON thành bảng: mỗi loại nguồn phát là một cột, thêm cột `timestamp_utc` sinh từ `unix_seconds`; bỏ khoá `deprecated` của JSON.
   - Phương thức `doc()` chỉ **đọc** CSV có sẵn, trả DataFrame, không gọi mạng và không ghi tệp.
   - `COT_BAT_BUOC` gồm `timestamp_utc`, `Load`, `Residual load`, `Solar`, `Wind onshore`, `Wind offshore`, `Renewable share of load`.
   - Lưu ý: năm 2026 phải tải đến hết 2026-11-30; không để tệp cũ `energy_charts_de_2026.csv` (đến 23/11) còn lại trước khi tải lại.
2. **`NguonOpenMeteo(NguonDuLieu)`** (A tự viết; bản mẫu cũ không dùng)
   - `tai_ve()` gọi Open-Meteo Archive với **16 toạ độ trong một yêu cầu** (danh sách `vung` trong yaml), `timezone=UTC`, 10 biến theo yaml. Kết quả JSON là danh sách 16 phần tử đúng thứ tự gửi; ghép thành **bảng dài** có thêm cột `bang`.
   - API hay lỗi: thử lại 5 lần, nghỉ 3 giây (`goi_api` trong yaml); tải theo từng đoạn thời gian; **chỉ ghi CSV sau khi cả đoạn tải thành công** để không để lại tệp hỏng.
   - Chuỗi `time` không có múi giờ, gán UTC ở bước làm sạch (B làm), A giữ nguyên chuỗi gốc khi ghi CSV.
   - Phải có `@property` (ví dụ `ma_vung`) và `@staticmethod` (ví dụ chuyển JSON sang bảng) theo bảng lớp trong README.
   - Xoá các tệp cũ `open_meteo_de_*.csv` của bản một điểm (Berlin) trước khi tải lại.
3. **`NguonNgayLe(NguonDuLieu)`**
   - `tai_ve()` sinh `data/external/ngay_le_de.csv` bằng thư viện `holidays`, **cố định `language="en_US"`**, giai đoạn 2020–2026, cột `ngay`, `ten_ngay_le`.
   - `doc()` đọc lại CSV.
4. **Chạy tải thật** (khi cả nhóm đã có `chay.py`): chạy `--giai-doan nap`, đối chiếu số dòng. Mong đợi **242.496 dòng Energy-Charts** và **969.984 dòng Open-Meteo** (16 × 60.624). Gửi nhóm đầu và cuối của từng tệp (`head`, `tail`) cùng số dòng để kiểm tra.
5. **Kiểm thử `tests/test_nap.py`** (chạy không cần mạng, dùng tệp mẫu hoặc giả lập phản hồi):
   - thiếu cột bắt buộc thì ném `ThieuCotError`;
   - tệp không tồn tại thì ném `LoiDuLieu` (thông báo nêu rõ đường dẫn);
   - chuyển JSON mẫu 16 vùng ra đúng số dòng và có cột `bang`;
   - thử lại khi gặp HTTP 500 (giả lập phản hồi) và dừng đúng sau 5 lần;
   - `doc()` không tạo hay sửa tệp nào.
6. Viết hướng dẫn để giảng viên tự lấy dữ liệu từ bản mã nguồn mới với thư mục `data/` trống. Ghi nguồn, lệnh cài đặt, lệnh `nap` cần mạng, nơi lưu và cách kiểm tra dữ liệu tải xong. Bộ dữ liệu lớn được tạo trên máy người chạy; bài nộp chỉ kèm các CSV mẫu nhỏ phục vụ kiểm thử. Hoàn thiện phần **"Nguon du lieu"** và **"Cach chay"** trong `README.md`, và các dòng lớp tương ứng trong bảng "Danh sach lop".

### Tham khảo (chỉ để xem cấu trúc dữ liệu, không chép code)

`thu/thu_tai_mau.py` (xem cấu trúc JSON thô), `tu_dien_du_lieu.md` mục 2–4.

### Xong khi

- [ ] `chay.py --giai-doan nap` tải đủ ba nguồn, số dòng đúng như trên.
- [ ] `nap_du_lieu()` đọc offline được và không ghi tệp.
- [ ] `pytest tests/test_nap.py` xanh khi không có mạng.

---

## 3. Người B: Hải — Làm sạch và ghép bảng

**Vai trò:** biến ba bảng thô thành một bảng theo giờ sạch, đúng kiểu, và chứng minh được các quyết định làm sạch.

### Tệp phụ trách

| Tệp | Việc |
|---|---|
| `src/phu_tai_dien/lam_sach.py` | Viết 2 lớp: `BoLamSach`, `BoGhepBang` |
| `tests/test_lam_sach.py` | Kiểm thử làm sạch và ghép |
| `tests/du_lieu_mau/` | Các tệp CSV nhỏ chứa lỗi cố ý (xem dưới) |
| `tu_dien_du_lieu.md` | Hải duy trì tên cột, kiểu, đơn vị và ví dụ bảng sau ghép. Thành đối chiếu cột thô, Hoàng đối chiếu cột phân tích. |
| `notebooks/1.0-khao-sat-ban-dau.ipynb` | Khảo sát ban đầu: đếm thiếu, kiểu, trùng, bất thường |
| `README.md` | Mục "Quyet dinh lam sach du lieu" (bảng đã có bản nháp, B hoàn thiện theo code thật) |

### Việc cần làm

1. **`BoLamSach`** (nhận bảng thô từng nguồn, trả bảng sạch, **không ghi tệp**):
   - Ép `thoi_diem_utc` về datetime UTC. Hai nguồn hai định dạng (Energy-Charts có `+0000`, Open-Meteo không có múi giờ). Giá trị không ép được thì ném `LoiDuLieu` kèm số lượng lỗi.
   - Chọn cột theo tên và đổi tên theo `anh_xa_cot`; bỏ cột không dùng. Chú ý cột lệch giữa các năm (`Nuclear` chỉ 2020–2023, thiếu 24.964 ô ở 2023).
   - Khử trùng theo (`thoi_diem_utc`, `bang`), giữ bản đầu, đếm số dòng bị loại.
   - `phu_tai_mw` nhỏ hơn hoặc bằng 1 → coi là `NaN`.
   - Bất thường cục bộ của `Load` (ở mốc 15 phút, trước khi gộp giờ): so với trung vị trượt 9 điểm, lệch quá 8% → `NaN`. Ba cụm đã biết: 2020-03-29 00:45, 2026-03-28 00:00, 2026-10-29 18:15–19:00 UTC. Kiểm tra bằng test rằng cả ba bị bắt.
   - Nội suy tuyến tính tối đa 3 giờ liên tiếp; thiếu dài hơn thì loại dòng và ghi nhật ký.
   - Miền hợp lệ cột thời tiết (`tu_dien_du_lieu.md` mục 3): ngoài miền thì coi là `NaN`.
   - Giữ nguyên các giá trị trông lạ nhưng hợp lệ (mục 9 của từ điển): tỷ lệ tái tạo trên 100%, phụ tải dư âm.
   - Đếm số dòng bị xử lý theo từng loại để `thong_ke_lam_sach` trả về.
2. **`BoGhepBang`**:
   - Gộp phụ tải 15 phút → 1 giờ bằng trung bình (nhãn giờ là thời điểm bắt đầu).
   - Tính thời tiết cả nước từ 16 bang bằng **trung bình trọng số dân số** (trọng số từ `vung` trong yaml). Nếu một bang thiếu ở một giờ thì chia lại trọng số cho các bang còn lại, không coi là 0.
   - Ghép `inner` theo `thoi_diem_utc`; đếm số giờ không có cặp và ghi nhật ký (không để mất dữ liệu âm thầm).
   - Đổi sang `Europe/Berlin` **sau khi ghép** → cột `thoi_diem_dia_phuong`; hai ngày đổi giờ có 23 hoặc 25 giờ là bình thường.
   - Thêm `nam`, `gio` (giờ địa phương), `mua_trong_nam`, `la_ngay_le` (tra theo **ngày địa phương**), `loai_ngay` (`le` ưu tiên cao nhất, rồi `cuoi_tuan`, rồi `lam_viec`), `nhom_nhiet_do` (ngưỡng trong yaml). Quy tắc chi tiết: `tu_dien_du_lieu.md` mục 7.
   - Kiểm tra số dòng trước và sau khi ghép.
3. **Tệp mẫu `tests/du_lieu_mau/`** (đây là cách chứng minh xử lý lỗi, **không** sửa dữ liệu thô thật):
   - tệp nhỏ có thiếu, trùng, thời gian dạng chuỗi hai định dạng, tên cột sai, một điểm tụt bất thường;
   - kèm một tệp "sạch" để so sánh.
4. **Kiểm thử `tests/test_lam_sach.py`**, tối thiểu:
   - ép kiểu hai định dạng thời gian ra cùng kiểu UTC; chuỗi hỏng thì `LoiDuLieu`;
   - khử trùng đếm đúng số dòng bị loại;
   - nội suy ≤ 3 giờ có, dài hơn thì loại;
   - phát hiện điểm tụt bất thường trong tệp mẫu;
   - trọng số: ví dụ tính tay cho vài bang, và trường hợp thiếu một bang (chia lại trọng số);
   - ngày lễ rơi vào cuối tuần (`2021-12-25`) có `loai_ngay` là `le`;
   - ngày đổi giờ có đúng 23 hoặc 25 giờ, không có giờ trùng;
   - số dòng sau ghép hợp lý (so với số dòng trước).
5. **Notebook khảo sát** (`1.0-khao-sat-ban-dau.ipynb`): đếm thiếu, kiểu cột, trùng, thống kê mô tả, hình đơn giản trước khi làm sạch. Đây là chỗ bằng chứng cho từng dòng trong bảng quyết định làm sạch.
6. Hoàn thiện mục **"Quyet dinh lam sach du lieu"** trong README theo đúng những gì code làm (bảng nháp 11 dòng đã có sẵn). Nếu nhóm thống nhất cách đếm "khuyết tật" với giảng viên (điều kiện từ 3 trong 4 loại), ghi con số thật từ `thong_ke_lam_sach`.

### Tham khảo

`tu_dien_du_lieu.md` (toàn bộ, nhất là mục 6–9), `cau_hinh.yaml` (`lam_sach`, `vung`, `anh_xa_cot`, `phan_tich.nhom_nhiet_do`).

### Xong khi

- [ ] `lam_sach()` trả đúng bảng theo mục 6.1 của từ điển; không ghi tệp.
- [ ] Ba cụm bất thường của `Load` bị bắt; trọng số khớp ví dụ tính tay.
- [ ] `pytest tests/test_lam_sach.py` xanh.
- [ ] Bảng quyết định làm sạch trong README khớp với code.

---

## 4. Người C: Hoàng — Cấu hình, phân tích, biểu đồ, điểm vào chương trình

**Vai trò:** dựng khung chạy cho cả nhóm, và trả lời câu hỏi nghiên cứu bằng số liệu và hình.

### Tệp phụ trách

| Tệp | Việc |
|---|---|
| `src/phu_tai_dien/cau_hinh.py` | Lớp `CauHinh` (**làm đầu tiên**, cả nhóm cần) |
| `src/phu_tai_dien/phan_tich.py` | Lớp `BoPhanTich` |
| `src/phu_tai_dien/bieu_do.py` | Lớp `BoVeBieuDo` |
| `src/phu_tai_dien/__init__.py` | Xuất 6 hàm công khai |
| `chay.py` | Điểm vào duy nhất, tham số `--giai-doan` |
| `tests/test_phan_tich.py`, `tests/test_bieu_do.py` | Kiểm thử |
| `cau_hinh.yaml` | Hoàng quản lý tham số chung. Thành xác minh tham số nguồn, Hải xác minh trọng số và ngưỡng làm sạch. |
| `PHAN_CONG.md` | Hoàng cập nhật phân công, mốc bàn giao và số commit theo lịch sử Git. |
| `requirements.txt`, `.gitignore` | Giữ đồng bộ, chỉ ghi thư viện thật sự dùng |
| `README.md` | Hoàng tổng hợp bản cuối và phụ trách mục "Cau hoi phan tich", "Ket qua chinh", "Moi truong", "Cau truc thu muc" |
| `tai_lieu/` | `BAO_CAO.pdf`, `SLIDE.pdf` (C tổng hợp, A và B đóng góp phần của mình) |

### Việc cần làm

1. **Ngày 1 — `CauHinh`:** đọc `cau_hinh.yaml`, kiểm tra giá trị (ngày bắt đầu và kết thúc hợp lệ, trọng số dương, `so_nhom` và `MSSV` điền đủ), cung cấp đường dẫn, ngưỡng, seed, danh sách vùng. Thiếu khoá thì ném `LoiDuLieu` nói rõ khoá nào. Đẩy lên `main` ngay để A và B dùng.
2. **`chay.py`:** dùng `argparse`, các giai đoạn `nap`, `lam-sach`, `phan-tich`, `bieu-do`, `tat-ca`.
   - Chỉ giai đoạn `nap` được gọi `tai_ve()`; `tat-ca` chạy offline.
   - Thành công thoát mã 0; lỗi thì in thông báo rõ tệp, cột rồi thoát mã khác 0.
   - Ghi nhật ký `ket_qua/nhat_ky.log` và thống kê từ `thong_ke_lam_sach`.
3. **`BoPhanTich`** (đầu vào là bảng theo giờ của B), cần trả lời hai câu hỏi trong đề:
   - **Nhịp tiêu thụ theo giờ:** trung bình `phu_tai_mw` theo giờ (0–23) × `nhom_nhiet_do` × `loai_ngay`.
   - **Dịch chuyển giờ đỉnh:** giờ có phụ tải cao nhất theo mùa và theo năm; thêm góc nhìn `phu_tai_du_mw`.
   - **Chênh lệch ngày làm việc và ngày nghỉ/lễ** theo nhóm nhiệt độ (nóng, rét đậm).
   - **Đại dịch:** các tuần 14–17 của 2020 so với tuần 8–11 và so với năm đối chứng 2023–2025, kiểu khác biệt trong khác biệt (DiD) có kiểm soát độ lạnh (HDD). Tham số (`dai_dich` trong yaml) đã có; **các tệp `covid/*.py` là bản tham khảo** về cách tính, cần viết lại thành phương thức của lớp, không chép nguyên.
   - `tra_loi_cau_hoi` trả kết luận ngắn (số cụ thể, có đơn vị) để ghi vào `tom_tat.json`. Số trong README "Ket qua chinh" lấy từ tệp này, không gõ tay.
   - Đặt `seed` từ yaml nếu có bước ngẫu nhiên; chạy hai lần phải ra cùng kết quả.
4. **`BoVeBieuDo`:** vẽ và lưu `.png` vào `ket_qua/hinh/`:
   - nhịp ngày theo nhóm nhiệt độ (ngày làm việc và ngày nghỉ),
   - dịch chuyển giờ đỉnh theo mùa/năm,
   - chênh lệch ngày làm việc và ngày nghỉ theo nhiệt độ,
   - biểu đồ đại dịch.
   Mỗi hình có tiêu đề, nhãn trục có đơn vị, chú giải; tiêu đề không khẳng định quá mức so với số liệu.
5. **`__init__.py`:** xuất đủ 6 hàm công khai: `nap_du_lieu`, `lam_sach`, `thong_ke_lam_sach`, `tong_hop`, `tra_loi_cau_hoi`, `ve_bieu_do`.
6. **Kiểm thử:**
   - `test_phan_tich.py`: bảng nhỏ tính tay (trung bình theo giờ, giờ đỉnh, chênh lệch ngày làm việc/nghỉ); DiD trên dữ liệu giả có đáp án biết trước.
   - `test_bieu_do.py`: hàm vẽ tạo ra tệp `.png` không rỗng (dùng thư mục tạm), không mở cửa sổ (backend `Agg`).
7. **README và tài liệu:** mục "Cau hoi phan tich", "Ket qua chinh" (điền từ `tom_tat.json`), "Moi truong"; kiểm tra bảng "Danh sach lop" khớp code toàn nhóm; ghép `BAO_CAO.pdf`, `SLIDE.pdf`.
8. **Kiểm tra cuối cho cả nhóm:** clone repo mới, tạo môi trường sạch, `pip install -r requirements.txt`, `pytest -q`, `python chay.py --giai-doan tat-ca` sau khi chạy `python chay.py --giai-doan nap` từ thư mục `data/` trống theo README. Chạy `tat-ca` khi ngắt mạng để kiểm tra tái lập; đối chiếu JSON, hình, nhật ký và số liệu trong tài liệu. Cuối cùng điền số commit vào bảng trên cùng của tệp này.

### Tham khảo

`covid/` (kết quả và cách tính đại dịch đã thử), `cau_hinh.yaml` (`phan_tich`, `bieu_do`, `ngau_nhien`).

### Xong khi

- [ ] `python chay.py --giai-doan tat-ca` chạy offline, sinh `ket_qua/tom_tat.json`, hình và `nhat_ky.log`.
- [ ] Chạy hai lần cho kết quả giống nhau.
- [ ] `pytest -q` xanh toàn bộ.
- [ ] README đủ 8 mục cố định và khớp code.

---

## 5. Thứ tự và mốc thời gian (tính theo ngày làm việc, chỉnh theo hạn nộp thật)

| Ngày | A (Thành) | B (Hải) | C (Hoàng) |
|---|---|---|---|
| 1 | Cùng họp chốt quy ước mục 1; bắt đầu `NguonEnergyCharts` | Họp; khảo sát ban đầu trên dữ liệu có sẵn, tạo `du_lieu_mau/` | Họp; **đẩy `CauHinh` lên `main`** |
| 2 | Giao ba bảng thô mẫu và cách gọi bộ đọc | Giao bảng sạch mẫu và cách gọi bộ ghép | Dựng khung `chay.py`, `__init__.py` theo giao diện đã chốt |
| 3 | `NguonOpenMeteo` + `tai_ve()` có thử lại | `BoGhepBang` (trọng số, múi giờ, ngày lễ) | `BoPhanTich` trên dữ liệu mẫu, điều phối lượt chạy chung cuối ngày |
| 4 | Tải dữ liệu thật đến 2026-11-30, kiểm tra số dòng, gửi đầu/cuối tệp | Chạy `BoLamSach` trên dữ liệu thật; chỉnh ngưỡng nếu cần | `BoVeBieuDo` |
| 5 | Hoàn tất test nạp, giao phần báo cáo và slide về nguồn kèm bảng số dòng | Hoàn tất test làm sạch, giao phần báo cáo và slide kèm bảng trước/sau | Hoàn tất test phân tích và biểu đồ, chuẩn bị phần kết quả |
| 6 | README phần mình | README phần mình | Chạy `tat-ca` trên dữ liệu thật, điền "Ket qua chinh"; chuẩn bị báo cáo/slide |
| 7 | Rà soát chéo, sửa lỗi | Rà soát chéo, sửa lỗi | Kiểm tra cuối (mục 4.8), điền số commit |

## 6. Việc cần xác nhận trong nhóm

- Hoàng đã điền nhóm 29 và ba MSSV theo thứ tự A, B, C.
- Kiểm tra lại dân số và toạ độ 16 bang trong `cau_hinh.yaml` với số liệu Destatis (hiện là số xấp xỉ).
- Xác nhận với giảng viên cách tính số khuyết tật trong dữ liệu nếu chưa chắc (điều kiện từ 3 trong 4 loại).
- Xác nhận ngày bắt đầu phong toả `2020-03-22` dùng trong phân tích đại dịch.
