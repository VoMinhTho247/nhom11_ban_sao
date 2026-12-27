# Cách lấy dữ liệu thô

Đặt các tệp đúng tên và đúng vị trí trong `data/raw/` rồi chạy `python chay.py --giai-doan tat-ca`. Kho đã chứa sẵn đủ dữ liệu thô nên không cần tải lại để chạy được.

## title.basics.tsv.gz (bản đã lọc)

Tệp gốc của IMDb lớn hơn giới hạn 100 MB của GitHub, nên kho chỉ giữ bản đã lọc. Phép lọc không đổi kết quả phân tích, vì `BoNapCoBanImdb` cũng chỉ giữ đúng hai loại tiêu đề này.

| Mục | Bản gốc | Bản đã lọc (trong kho) |
|---|---|---|
| Nguồn | https://datasets.imdbws.com/title.basics.tsv.gz | Lọc từ bản gốc bằng script bên dưới |
| Ngày tải | 14/12/2026 | — (lọc ngày 24/12/2026) |
| Kích thước | 231.228.837 byte (khoảng 221 MB) | 8.732.735 byte (khoảng 8,7 MB) |
| Số dòng (không kể tiêu đề) | 13.012.844 | 384.118 |
| SHA-256 | `3d127dfddcda86fd0af446248c1a7781c0f4afeba453caec2178f545d1eec01b` | `7aeb925b1ff544790a2d3badf6f423dd10c95f79e9898aafef03ceb42eea4d1f` |

**Quy tắc lọc:** giữ dòng tiêu đề và mọi dòng có `titleType` (cột thứ hai) là `tvSeries` hoặc `tvMiniSeries`, giữ nguyên thứ tự và từng byte của dòng.

**Kết quả so sánh:** bản lọc và bản gốc được đối chiếu từng dòng: mọi dòng `tvSeries` và `tvMiniSeries` của bản gốc có mặt trong bản lọc, đúng thứ tự và giống từng byte, và bản lọc không có dòng thừa. Chạy `python chay.py --giai-doan tat-ca` với bản gốc và với bản đã lọc cho cùng thống kê ghép bảng (`khop_co_ban` 48.450, `khop_diem` 46.189, `ma_imdb_da_sua` 43) và cùng `ket_qua/tom_tat.json`. Tương đương về nội dung được xác nhận bằng việc so từng dòng; mã băm của tệp nén có thể khác nếu nén lại bằng phiên bản zlib khác.

## title.ratings.tsv.gz

| Nguồn | Ngày tải | Kích thước (byte) | Số dòng | SHA-256 |
|---|---|---|---|---|
| https://datasets.imdbws.com/title.ratings.tsv.gz | 14/12/2026 | 8.782.875 | 1.737.866 | `82c210ad15c5e8f847e4dc2acba778eac5b6a6df52dedb1bea75a1b9dde424a3` |

## TVmaze

385 trang `tvmaze/shows_page_0000.json` đến `shows_page_0384.json`, tải từ `https://api.tvmaze.com/shows?page=N` với N từ 0 tới khi API trả về 404, ngày 30/11/2026 (theo `ngay_tai_utc` trong `_nhat_ky_tai.json`). Thư mục còn có `_nhat_ky_tai.json` ghi lại lần tải (386 tệp tất cả). Tổng cộng 91.616 show.

## Script lọc

Chạy ở thư mục gốc kho, `GOC` là bản gốc tải từ IMDb (để ngoài kho), `LOC` là bản ghi vào `data/raw/`:

```python
import gzip
import hashlib
from pathlib import Path

GOC = Path("title.basics.goc.tsv.gz")
LOC = Path("data/raw/title.basics.tsv.gz")
GIU = {b"tvSeries", b"tvMiniSeries"}

so_dong = 0
with gzip.open(GOC, "rb") as vao, open(LOC, "wb") as tho:
    with gzip.GzipFile(fileobj=tho, mode="wb", mtime=0) as ra:   # mtime=0 de nen lai cho cung ma bam
        ra.write(vao.readline())                                  # dong tieu de
        for dong in vao:
            if dong.split(b"\t", 2)[1] in GIU:
                ra.write(dong)
                so_dong += 1


def bam(tep):
    h = hashlib.sha256()
    with open(tep, "rb") as f:
        for khoi in iter(lambda: f.read(1 << 20), b""):
            h.update(khoi)
    return h.hexdigest()


print("so dong giu:", so_dong)
for tep in (GOC, LOC):
    print(tep, tep.stat().st_size, bam(tep))
```
