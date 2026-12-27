# Phân tích khung ngày–giờ phát sóng ăn khách nhất của series scripted trên truyền hình Mỹ, giai đoạn 2000–2025, qua điểm và số phiếu bầu IMDb

Đồ án cuối kỳ môn MTH10605 (Python cho Khoa học Dữ liệu), nhóm 11.

## Cau hoi phan tich

Series scripted của các mạng truyền hình Mỹ phát vào khung ngày–giờ nào có **điểm IMDb trung vị** và **số phiếu bầu trung vị** cao nhất? Mức vượt trội đó còn lại bao nhiêu phần trăm sau khi so cùng thể loại và cùng loại mạng (quảng bá, cáp thường, cáp trả phí)? Nói cách khác: khung giờ có thật sự "ăn khách", hay chỉ vì mạng xếp series tốt vào đó?

Cách trả lời:

- **Khung** là cặp (thứ trong tuần, giờ phát), độ rộng mỗi nhóm giờ là `do_rong_nhom_gio` (1 giờ). Một series phát nhiều ngày được tính ở mỗi khung nó có mặt, mỗi khung một lần.
- **Vượt trội thô** = trung vị của khung trừ trung vị của toàn bộ series trong phạm vi. Số phiếu được tính trên thang log (`log_so_phieu`) rồi đổi ra bội số khi trình bày.
- **Vượt trội điều chỉnh**: mỗi series được trừ đi trung vị của nhóm cùng thể loại × cùng loại mạng (phần dư); vượt trội điều chỉnh là trung vị phần dư của khung trừ trung vị phần dư chung. Nhóm có ít hơn `nguong_nhom_nho` series thì lùi về trung vị của loại mạng.
- **% còn lại** = vượt trội điều chỉnh / vượt trội thô × 100, chỉ báo khi khung đủ mẫu (`so_show_toi_thieu` = 15 series) và vượt trội thô dương, từ `nguong_vuot_troi_tho` (0,2) trở lên.
- Bảng `nhom_the_loai_loai_mang` liệt kê từng nhóm thể loại × loại mạng, số series và nhóm nào phải lùi về trung vị loại mạng, để biết phép điều chỉnh dựa trên bao nhiêu nhóm thật.
- Bổ sung: phân rã chênh lệch trung bình thành phần do cơ cấu loại mạng và phần trong nhóm (`phan_ra.py`), độ ổn định thứ hạng giữa hai giai đoạn 2000–2012 và 2013–2025, và kiểm tra độ vững khi đổi ngưỡng mẫu hoặc bỏ lần lượt từng mạng lớn.

## Nguon du lieu

| Nguồn | Nội dung | Định dạng | Cách lấy | Giấy phép |
|---|---|---|---|---|
| TVmaze API, `/shows` | Thông tin show, lịch phát (`schedule.time`, `schedule.days`), mạng, quốc gia, mã IMDb | JSON, mỗi trang tối đa 250 show | `https://api.tvmaze.com/shows?page=N`, N từ 0 đến khi trả về 404 | CC BY-SA |
| IMDb `title.basics` | Loại tiêu đề, năm, thời lượng, thể loại | TSV nén gzip | `https://datasets.imdbws.com/title.basics.tsv.gz` | IMDb Non-Commercial Datasets, chỉ dùng cá nhân, phi thương mại |
| IMDb `title.ratings` | Điểm trung bình và số phiếu | TSV nén gzip | `https://datasets.imdbws.com/title.ratings.tsv.gz` | Như trên |
| `data/external/loai_mang.csv` | Bảng tra tên mạng → loại mạng (Broadcast, Basic cable, Premium cable) | CSV | Nhóm tự lập | Của nhóm |

Hai bảng IMDb ghép trái vào bảng TVmaze theo ma_imdb, bảng loại mạng ghép theo tên mạng. Trước khi ghép, mã IMDb của TVmaze có một số 0 thừa ở đầu (dạng `tt0` + 7 chữ số, ví dụ `tt04168082`) được sửa thành mã thật (`tt4168082`), nhưng chỉ khi mã sau khi sửa có trong IMDb (lần khảo sát thấy 43 mã như vậy, cả 43 đều khớp).

Dữ liệu thô đã có sẵn trong `data/raw/`: TVmaze tải ngày 30/11/2026 (385 trang, theo `data/raw/tvmaze/_nhat_ky_tai.json`), hai tệp IMDb tải ngày 14/12/2026. Riêng `title.basics.tsv.gz` là bản đã lọc giữ tvSeries và tvMiniSeries; cách lọc và mã băm ở `data/raw/CACH_LAY_DU_LIEU.md`.

## Cach chay

Tạo môi trường ảo và cài thư viện:

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

`requirements.txt` sinh bằng `pip freeze > requirements.txt` trong môi trường ảo này, sau khi cài `pandas numpy matplotlib pyyaml pytest`. Chương trình không cần mạng khi chạy.

Dữ liệu thô nhóm đã dùng có sẵn trong `data/raw/` của kho, cùng bảng tra `data/external/loai_mang.csv`, nên không cần tải gì thêm. Chỉ khi muốn tải bản mới thì chạy các lệnh dưới trong terminal macOS/Linux hoặc Git Bash trên Windows. IMDb và TVmaze cập nhật liên tục, nên bản mới hơi khác so với báo cáo:

```bash
mkdir -p data/raw/tvmaze
curl -L -o data/raw/title.basics.tsv.gz https://datasets.imdbws.com/title.basics.tsv.gz
curl -L -o data/raw/title.ratings.tsv.gz https://datasets.imdbws.com/title.ratings.tsv.gz
python - <<'EOF'
import time
import urllib.error
import urllib.request
from pathlib import Path

n = 0
while True:
    try:
        du_lieu = urllib.request.urlopen(f"https://api.tvmaze.com/shows?page={n}").read()
    except urllib.error.HTTPError as loi:
        if loi.code == 404:
            break
        raise
    Path(f"data/raw/tvmaze/shows_page_{n:04d}.json").write_bytes(du_lieu)
    n += 1
    time.sleep(0.6)
EOF
```

Chạy kiểm thử và toàn bộ chương trình:

```bash
python -m pytest -q
python chay.py --giai-doan tat-ca --cau-hinh cau_hinh.yaml
```

Chạy từng giai đoạn: `python chay.py --giai-doan nap`, `lam-sach`, `phan-tich`, `bieu-do`. Kết quả nằm trong `ket_qua/bang/` (CSV), `ket_qua/hinh/` (PNG), `ket_qua/tom_tat.json` và `ket_qua/nhat_ky.log`. Chạy `tat-ca` mất khoảng 49,5 giây trên máy nhóm.

## Cau truc thu muc

```text
nhom11_khung_gio_an_khach/
|-- README.md
|-- PHAN_CONG.md
|-- requirements.txt
|-- cau_hinh.yaml                 # moi duong dan va tham so
|-- chay.py                       # diem vao duy nhat
|-- .gitignore
|-- data/
|   |-- raw/                      # tvmaze/shows_page_*.json, title.basics.tsv.gz, title.ratings.tsv.gz                          
|   |-- external/                 # loai_mang.csv
|   |-- interim/
|   `-- processed/
|-- src/
|   `-- khung_gio_tv/
|        |-- __init__.py
|        |-- cau_hinh.py          # doc va kiem tra cau_hinh.yaml
|        |-- lop_co_so.py         # cay ngoai le, KetQuaGiaiDoan
|        |-- nap.py               # bo nap tung nguon, ghep bang
|        |-- lam_sach.py          # cac buoc lam sach
|        |-- phan_tich.py         # loc pham vi, vuot troi, tra loi cau hoi
|        |-- phan_ra.py           # phan ra co cau, do on dinh hai giai doan
|        `-- bieu_do.py           # 5 bieu do
|-- tests/
|   |-- conftest.py
|   |-- du_lieu_mau/              # tep nho cho kiem thu, duoi 100 KB
|   |-- test_nap.py
|   |-- test_lam_sach.py
|   |-- test_phan_tich.py
|   |-- test_phan_ra.py
|   `-- test_bieu_do.py
|-- notebooks/
|   `-- 1.0-khao-sat-ban-dau.ipynb
|-- ket_qua/                      # sinh ra khi chay, khong co tren kho
|   |-- hinh/
|   |-- bang/
|   |-- tom_tat.json
|   `-- nhat_ky.log
`-- tai_lieu/
    |-- BAO_CAO.pdf
    |-- SLIDE.pdf
    `-- tu_dien_du_lieu.md
```

## Danh sach lop

| Lớp | Tệp | Trách nhiệm |
|---|---|---|
| `LoiCauHinh` | `lop_co_so.py` | Báo `cau_hinh.yaml` sai hoặc thiếu khoá. |
| `LoiDuLieu` | `lop_co_so.py` | Gốc của mọi lỗi dữ liệu, để `chay.py` chỉ cần bắt một lớp. |
| `LoiNguon` | `lop_co_so.py` | Báo không đọc được một nguồn (tệp không có, JSON hỏng, bảng tra trùng khoá). |
| `ThieuCotError` | `lop_co_so.py` | Báo nguồn thiếu cột bắt buộc. |
| `LoiGhepBang` | `lop_co_so.py` | Báo không ghép được vì khoá ở bảng bên phải bị trùng. |
| `KetQuaGiaiDoan` | `lop_co_so.py` | Ghi số dòng vào, số dòng ra và lý do loại của một giai đoạn. |
| `CauHinh` | `cau_hinh.py` | Đọc `cau_hinh.yaml`, kiểm tra kiểu và miền giá trị, cung cấp tham số cho các giai đoạn. |
| `BoNapDuLieu` (trừu tượng) | `nap.py` | Khuôn chung của bộ nạp: `doc()` trả về một bảng với tên cột chuẩn. |
| `BoNapTvmaze` | `nap.py` | Đọc các trang JSON của TVmaze và làm phẳng. |
| `BoNapDiemImdb` | `nap.py` | Đọc `title.ratings` (điểm và số phiếu). |
| `BoNapCoBanImdb` | `nap.py` | Đọc `title.basics` theo khối, chỉ giữ `tvSeries` và `tvMiniSeries`. |
| `BoNapLoaiMang` | `nap.py` | Đọc bảng tra loại mạng và kiểm tra tên mạng trùng. |
| `BoGhepBang` | `nap.py` | Sửa mã IMDb thừa số 0 rồi ghép trái bốn nguồn theo `ma_imdb` và tên mạng. |
| `BuocLamSach` (trừu tượng) | `lam_sach.py` | Khuôn chung của một bước làm sạch: áp dụng và tự đếm số vấn đề còn lại. |
| `BuocEpKieu` | `lam_sach.py` | Ép kiểu cột số, ngày, giờ `HH:MM`; ô không ép được thành thiếu. |
| `BuocChuanHoaDanhMuc` | `lam_sach.py` | Chuẩn hoá nhãn danh mục (khoảng trắng, biến thể hoa/thường, từ điển như `Sci-Fi` → `Science-Fiction`). |
| `BuocBoTrung` | `lam_sach.py` | Bỏ bản ghi trùng theo `ma_tvmaze`, giữ bản đầu. |
| `BuocXuLyThieu` | `lam_sach.py` | Đổi ô thiếu ngầm thành thiếu thật và loại dòng thiếu cột bắt buộc. |
| `BoLamSach` | `lam_sach.py` | Chạy lần lượt các bước làm sạch theo thứ tự trong cấu hình. |
| `ThongKeLamSach` | `lam_sach.py` | Đối chiếu bảng trước và sau làm sạch, mỗi bước đếm phần mình đã xử lý. |
| `ChiSoVuotTroi` | `phan_tich.py` | Tính phần dư theo thể loại × loại mạng, vượt trội thô, vượt trội điều chỉnh và % còn lại. |
| `BoLocPhamVi` | `phan_tich.py` | Lọc series Mỹ, scripted, 2000–2025, có điểm, đủ phiếu, có lịch phát và loại mạng; ghi phễu. |
| `BoTongHop` | `phan_tich.py` | Thống kê mô tả điểm và số phiếu theo các cột nhóm. |
| `KiemTraDoVung` | `phan_tich.py` | Kiểm tra khung dẫn đầu khi đổi ngưỡng mẫu hoặc bỏ lần lượt từng mạng lớn. |
| `PhanTichKhungGio` | `phan_tich.py` | Trả lời câu hỏi: khung dẫn đầu và mức vượt trội thô, điều chỉnh, % còn lại. |
| `BieuDo` (trừu tượng) | `bieu_do.py` | Khuôn chung của một biểu đồ: tên tệp và cách vẽ. |
| `BieuDoNhiet` | `bieu_do.py` | Bản đồ nhiệt vượt trội điều chỉnh theo thứ và giờ. |
| `BieuDoThoVaDieuChinh` | `bieu_do.py` | So sánh vượt trội thô và điều chỉnh của các khung dẫn đầu. |
| `BieuDoCoCauMang` | `bieu_do.py` | Cơ cấu loại mạng của từng khung dẫn đầu. |
| `BieuDoDiemTheoGio` | `bieu_do.py` | Điểm IMDb theo giờ phát, tách ngày thường và cuối tuần. |
| `BieuDoDiemVaSoPhieu` | `bieu_do.py` | Phân tán điểm và số phiếu của từng series. |
| `BoVeBieuDo` | `bieu_do.py` | Chuẩn bị dữ liệu, vẽ năm biểu đồ và lưu vào `ket_qua/hinh/`. |

`phan_ra.py` chỉ có hàm (`phan_ra_theo_khung`, `do_on_dinh_hai_nua`, `tao_cac_bang`), không có lớp.

## Quyet dinh lam sach du lieu

| Khuyết tật gặp phải | Cách xử lý | Lý do chọn cách đó |
|---|---|---|
| Giá trị thiếu ngầm: `gio_phat` rỗng ở 40.509 show (44,2%), ô `\N` trong IMDb | Đổi chuỗi rỗng và `\N` thành thiếu thật (NaN), giữ dòng; chỉ loại ở bước lọc có lịch phát | Không đổi thì phép đếm thiếu và phép lọc sai; điền giờ giả sẽ tạo khung giờ không có thật |
| Danh sách rỗng: `cac_ngay_phat` (23,4%), `the_loai_tvmaze` (31,3%) | Giữ `[]`; thiếu thể loại TVmaze thì lấy thể loại IMDb thay | Thiếu là thông tin thật; điền một thể loại chung sẽ làm lệch mức nền theo thể loại |
| Thiếu ở cột không dùng để phân tích (`ngay_ket_thuc`, `diem_tvmaze`, `ten_mang` của show web) | Giữ NaN | Show đang phát chưa có ngày kết thúc là bình thường; show web tự bị loại vì không có mạng Mỹ |
| Thiếu `ma_tvmaze` hoặc `ten_tvmaze` | Loại dòng | Không định danh được show |
| Kiểu sai: ngày, giờ và số đang lưu dạng chuỗi (7 cột) | Ép sang ngày, giờ `HH:MM`, `Int64`, số thực; ô không ép được thành thiếu | Cần năm để lọc 2000–2025, giờ nguyên để xếp khung, số để tính trung vị |
| Danh mục chưa chuẩn hoá: 8 nhãn `ten_mang` chỉ khác hoa/thường hoặc khoảng trắng | Cắt khoảng trắng, gộp biến thể về cách viết xuất hiện nhiều nhất | Tên mạng là khoá ghép với `loai_mang.csv`; không gộp thì một mạng bị tách thành hai nhóm |
| Hai nguồn viết thể loại khác nhau (`Sci-Fi` ở IMDb, `Science-Fiction` ở TVmaze) | Đổi theo từ điển trong `cau_hinh.yaml`, áp dụng cả cho chuỗi nhiều thể loại cách bằng dấu phẩy | Không gộp thì một thể loại bị đếm thành hai nhóm khi điều chỉnh |
| Khoá ghép lệch: 43 mã IMDb của TVmaze thừa một số 0 ở đầu | Sửa trong `BoGhepBang` chỉ khi mã sau sửa có thật trong IMDb | Không đoán khoá; chỉ sửa khi có bằng chứng ghép được |
| Bản ghi trùng | Kiểm theo `ma_tvmaze`, giữ bản đầu (dữ liệu hiện tại không có trùng thật); 28 dòng trùng tên + ngày công chiếu được giữ | Các dòng trùng tên có `ma_tvmaze` khác nhau là các show khác nhau |
| Điểm từ quá ít phiếu | Giữ trong bảng sạch, loại ở bước lọc khi `so_phieu` dưới 100 | Điểm từ vài phiếu không đáng tin |

## Ket qua chinh

- **Phạm vi:** 91.616 show TVmaze → 1.885 series scripted của mạng Mỹ, công chiếu 2000–2025, có điểm IMDb từ 100 phiếu, có lịch phát và loại mạng.
- **Mốc chung:** điểm trung vị 7,1; số phiếu trung vị 4.885.
- **Khung dẫn đầu:** Chủ nhật 21h (177 series) và Chủ nhật 22h (136 series), cùng điểm trung vị 7,4. Số phiếu trung vị cao nhất ở Chủ nhật 22h: 10.878 phiếu, gấp 2,2 lần mốc chung.
- **Sau khi so cùng thể loại và loại mạng:**
  - Chủ nhật 21h: vượt trội điểm còn +0,15 trên +0,30 (50%); số phiếu từ gấp 2,1 lần còn gấp 1,4 lần (47% trên thang log).
  - Chủ nhật 22h: vượt trội điểm còn +0,10 trên +0,30 (33%); số phiếu từ gấp 2,2 lần còn gấp 1,6 lần (58% trên thang log).
- **Phân rã:** 65% (21h) và 53% (22h) chênh lệch điểm trung bình đến từ cơ cấu loại mạng; cáp trả phí có điểm trung vị 7,55 và 13.017 phiếu, cao hơn hẳn hai loại còn lại.
- **Độ ổn định:** chia ở năm 2012, tương quan hạng giữa hai giai đoạn là 0,35; chỉ 1 trong 3 khung đứng đầu trùng nhau.

**Kết luận:** tối Chủ nhật ăn khách thật, nhưng khoảng một nửa lợi thế đến từ việc các mạng cáp trả phí xếp series mạnh vào đó, và thứ hạng khung giờ không ổn định giữa hai giai đoạn 2000–2012 và 2013–2025.

## Moi truong

- Python: `Python 3.14.7`
- Hệ điều hành: `Windows 11 Home 21H2 (build 22000.318)`
- Thư viện: theo `requirements.txt`
