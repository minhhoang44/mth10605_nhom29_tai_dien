# Nhip tieu thu dien va su dich chuyen dinh phu tai theo gio tai Duc, 2020-2026

Do an cuoi ky MTH10605 - Python cho Khoa hoc Du lieu. Chuong trinh Python huong doi tuong,
nap du lieu tho tu hai nguon doc lap (phu tai dien va nhiet do), ghep theo khoa gio,
lam sach, tong hop va ve bieu do de tra loi mot cau hoi phan tich.

## Cau hoi phan tich
Nhiet do ngoai troi bien dong manh (mua dong ret dam so voi mua he) lam thay doi muc
phu tai dien trung binh theo gio va muc chenh lech giua ngay lam viec va ngay nghi/le
tai Duc giai doan 2020-2026 nhu the nao? Gio dinh phu tai dich chuyen ra sao giua cac
nam va cac mua?

Cau tra loi gom ba phan:
1. Phu tai trung binh theo gio trong ngay, theo nhom nhiet do (ret dam, mat, on hoa, nong).
2. Chenh lech phu tai giua ngay lam viec va ngay nghi/le, theo gio va theo mua.
3. Gio dinh phu tai (gio co phu tai cao nhat trong ngay) theo nam va theo mua.

## Nguon du lieu
| Nguon | Loai | Duong dan | Noi luu | Vai tro |
|---|---|---|---|---|
| Phu tai dien Duc (Energy-Charts) | REST API | https://api.energy-charts.info/public_power | data/raw/ | Bang phu tai: thoi diem, phu tai |
| Nhiet do 2 m theo gio (Open-Meteo Archive) | REST API | https://archive-api.open-meteo.com/v1/archive | data/raw/ | Bang thoi tiet: gio, nhiet do theo thanh pho |
| Ngay le toan quoc cua Duc | CSV (ngay_le_de.csv) | tep do giang vien cung cap | data/external/ | Bang tra cuu: ngay, ten ngay le |

- Hai bang phu tai va nhiet do co luoc do cot khac nhau va duoc ghep bang `merge` theo
  khoa **gio (UTC)**; thieu mot trong hai thi khong tra loi duoc cau hoi.
- Bang ngay le chi chua le toan quoc, khong co le rieng tung bang. Day la mot gioi han cua ket qua.
- Khoang thoi gian: tu 2020-01-01 den ngay tai du lieu (nam 2026 chua tron nam).
- Nhiet do trung binh ca nuoc tinh theo trong so dan so cua cac thanh pho lon khai bao
  trong `cau_hinh.yaml`.

## Cach chay
Yeu cau: Python 3.11 tro len, Git.

```bash
# 1. Lay ma nguon
git clone https://github.com/<tai-khoan>/<ten-kho>.git
cd <ten-kho>

# 2. Tao moi truong ao va cai thu vien
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. Lay du lieu tho (can mang, chi lam mot lan)
python chay.py --giai-doan nap --cau-hinh cau_hinh.yaml
# Du lieu tai ve duoc luu vao data/raw/. Dat them ngay_le_de.csv vao data/external/.

# 4. Chay toan bo (khong can mang, duoi 5 phut)
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml

# 5. Kiem thu (khong can mang va khong can data/)
pytest -q
```

Cac giai doan chay rieng: `nap`, `lam-sach`, `phan-tich`, `bieu-do`, `tat-ca`.
Thanh cong thoat ma 0; loi thi in thong bao ro tep/cot roi thoat ma khac 0.
Nhat ky chi tiet nam o `ket_qua/nhat_ky.log`.

Neu khong co mang, chep san du lieu tho vao `data/raw/` va `data/external/` roi chay buoc 4.
Thu muc `data/` khong duoc dua len GitHub (da loai trong `.gitignore`).

## Cau truc thu muc
```
.
|-- README.md             # tep nay
|-- PHAN_CONG.md          # phan cong va so commit tung thanh vien
|-- requirements.txt      # phu thuoc ghim phien ban
|-- cau_hinh.yaml         # duong dan, nguong, thanh pho, seed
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
`-- tai_lieu/             # BAO_CAO.pdf, SLIDE.pdf, tu_dien_du_lieu.md
```

Luong du lieu mot chieu: `raw/external` -> `interim` -> `processed` -> `ket_qua`.
Xoa `interim/`, `processed/`, `ket_qua/` roi chay lai se tao lai toan bo.

## Danh sach lop
| Lop | Tep | Trach nhiem |
|---|---|---|
| CauHinh | src/phu_tai_dien/cau_hinh.py | Doc cau_hinh.yaml, kiem tra gia tri va cung cap duong dan, nguong, seed cho cac lop khac. |
| LoiDuLieu | src/phu_tai_dien/lop_co_so.py | Ngoai le goc cua chuong trinh, ke thua Exception. |
| ThieuCotError | src/phu_tai_dien/lop_co_so.py | Ngoai le bao mot cot bat buoc khong co trong bang (ke thua LoiDuLieu). |
| NguonDuLieu | src/phu_tai_dien/lop_co_so.py | Lop truu tuong (abc) dinh nghia giao dien nap mot nguon: `doc()` tra DataFrame, `__len__`, `__repr__`. |
| NguonEnergyCharts | src/phu_tai_dien/nap.py | Goi API phu tai theo tung khoang thoi gian, dem cache vao data/raw/ va doc lai. |
| NguonOpenMeteo | src/phu_tai_dien/nap.py | Goi API nhiet do cho tung thanh pho va tinh nhiet do trung binh theo trong so dan so. |
| NguonNgayLe | src/phu_tai_dien/nap.py | Doc ngay_le_de.csv trong data/external/. |
| BoLamSach | src/phu_tai_dien/lam_sach.py | Lam sach bang, ghep phu tai voi nhiet do va ngay le, dem so dong bi xu ly. Nhan cac nguon qua `__init__`. |
| BoPhanTich | src/phu_tai_dien/phan_tich.py | Tong hop phu tai theo gio, nhom nhiet do, loai ngay va tra loi cau hoi. |
| BoVeBieuDo | src/phu_tai_dien/bieu_do.py | Ve cac bieu do va luu thanh tep png vao thu muc dau ra. |

- Quan he ke thua: `NguonEnergyCharts`, `NguonOpenMeteo`, `NguonNgayLe` ke thua `NguonDuLieu`.
- Quan he chua: `BoLamSach` chua cac `NguonDuLieu`; `BoPhanTich` va `BoVeBieuDo` nhan `CauHinh`.
- Phuong thuc dac biet cai de: `__repr__`, `__len__`. `@property` va `@staticmethod`
  nam trong `NguonDuLieu` va `BoLamSach`.
- Sau ham cong khai cua goi `phu_tai_dien`: `nap_du_lieu`, `lam_sach`, `thong_ke_lam_sach`,
  `tong_hop`, `tra_loi_cau_hoi`, `ve_bieu_do`.

Bang nay phai khop voi ma that khi nop bai.

## Quyet dinh lam sach du lieu
| Khuyet tat | Cach xu ly | Ly do chon |
|---|---|---|
| Gia tri thieu (phu tai hoac nhiet do) | Noi suy tuyen tinh khi thieu toi da 3 gio lien tiep; thieu dai hon thi loai dong va ghi vao nhat ky | Khoang thieu ngan khong lam lech dang duong tai; khoang dai ma noi suy se tao so lieu khong co that |
| Ban ghi trung theo thoi diem | Giu ban ghi dau tien, loai cac ban sau, dem so dong bi loai | Mot thoi diem chi co mot gia tri; loai trung tranh dem lap khi tinh trung binh |
| Kieu du lieu sai (thoi gian dang chuoi, so dang chuoi) | Ep ve datetime co mui gio va float; gia tri khong ep duoc doi thanh thieu roi xu ly nhu muc tren | Dam bao phep ghep theo khoa gio va phep tinh dung kieu |
| Gia tri am hoac bang khong o phu tai | Coi la loi do va chuyen thanh thieu | Phu tai luoi khong the am hoac bang khong; day la loi do |
| Doi gio mua he (ngay 23 hoac 25 gio) | Ghep theo gio UTC, chi doi sang Europe/Berlin sau khi ghep | Tranh gio bi trung hoac mat khi doi gio |
| Ban ghi theo moc 15 phut | Gop ve gio bang trung binh | Nhiet do va cau hoi phan tich o muc gio |
| Khoa khong khop khi ghep | Ghep `how="inner"` tren gio, dem so gio khong co cap va ghi nhat ky | Khong de phep ghep am tham mat du lieu; kiem tra so dong truoc va sau ghep |
| Ten ngay le va ngay le | Chuan hoa ten, danh dau `la_ngay_le` theo ngay | Phan biet ngay lam viec, cuoi tuan, ngay le |

So dong that truoc/sau tung buoc ghi o `ket_qua/tom_tat.json` va `ket_qua/nhat_ky.log`.
Cap nhat bang nay cho khop voi ma khi hoan thien `lam_sach.py`.

## Ket qua chinh
Cac con so duoi day lay tu `ket_qua/tom_tat.json` sau khi chay `--giai-doan tat-ca`
va phai trung voi bao cao va slide.

| Chi so | Gia tri |
|---|---|
| So dong tho / so dong sach | (dien tu tom_tat.json) |
| Phu tai trung binh mua dong / mua he (MW) | (dien tu tom_tat.json) |
| Chenh lech ngay lam viec - ngay nghi/le (MW) | (dien tu tom_tat.json) |
| Gio dinh phu tai theo nam | (dien tu tom_tat.json) |
| Gio dinh phu tai theo mua | (dien tu tom_tat.json) |

Bieu do nam trong `ket_qua/hinh/`, bang nam trong `ket_qua/bang/`.

Gioi han: nam 2026 chua tron nam; ngay le chi la le toan quoc; nhiet do la gia tri
trung binh theo trong so dan so, khong phai nhiet do tung vung.

## Moi truong
- Python 3.11 tro len (dien phien ban that da chay, vi du 3.11.9)
- He dieu hanh: dien nhung he da chay thu (vi du Windows 11, Ubuntu 22.04)
- Thu vien: xem `requirements.txt` (ghim `==`)
- Seed ngau nhien: khai bao trong `cau_hinh.yaml`
