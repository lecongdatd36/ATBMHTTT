# Chia dữ liệu train / validation / test

Chạy từ thư mục dự án:

```powershell
.\.venv\Scripts\python.exe -m src.chia_du_lieu
```

Nguồn: `data/processed/octopus_london_2019.csv`. Đầu ra:

- `data/splits/train.csv`: học mô hình và tính các thống kê tham chiếu.
- `data/splits/validation.csv`: chọn tham số, ngưỡng và cấu hình.
- `data/splits/test.csv`: đánh giá cuối cùng sau khi chốt cấu hình.
- `data/splits/manifest.json`: số dòng, khoảng thời gian, tỷ lệ thực tế, SHA256 và giá tham chiếu từ train.

Tỷ lệ mục tiêu là 70% / 15% / 15% theo số ngày UTC. Sắp xếp tăng dần thời gian, không xáo trộn, không để cùng ngày xuất hiện ở hai tập. Với N ngày, hai ranh giới là `floor(0.70*N)` và `floor(0.85*N)`; phần còn lại vào test. Giữ nguyên các bản ghi, giá âm và ngoại lai; từ chối timestamp trùng, thiếu hoặc giá không hữu hạn. Tệp nguồn không bị sửa.

Kết quả trên dữ liệu 2019 hiện có (17.520 dòng, 365 ngày):

| Tập | Dòng | Ngày | Khoảng ngày UTC | Tỷ lệ dòng |
| --- | ---: | ---: | --- | ---: |
| train | 12.240 | 255 | 01/01/2019 – 12/09/2019 | 69,86% |
| validation | 2.640 | 55 | 13/09/2019 – 06/11/2019 | 15,07% |
| test | 2.640 | 55 | 07/11/2019 – 31/12/2019 | 15,07% |

Đọc dữ liệu cho mô hình:

```python
from src.quan_ly_5_che_do_suoi import doc_gia_dien

train, price_ref = doc_gia_dien(split='train')
validation, _ = doc_gia_dien(split='validation')
test, _ = doc_gia_dien(split='test')
```

Cả ba lần đọc trả về cùng giá tham chiếu tính bằng trung vị **train** và kiểm tra SHA256 của tệp liên quan. Chỉ học các phép chuẩn hóa và tham số từ train; dùng validation để chốt cấu hình trước khi đánh giá test. Nếu tạo cửa sổ thời gian, chia tập trước rồi mới tạo cửa sổ trong từng tập để tránh vượt ranh giới.

Trang **Dữ liệu và EDA** hiển thị số dòng, ngày bắt đầu/kết thúc và nút tải ba tệp. `doc_gia_dien()` không truyền `split` vẫn phục vụ dữ liệu cả năm cho các demo hiện có.

Lệnh chia dữ liệu chỉ chuẩn bị ba tập giá điện, không huấn luyện lại hoặc tạo kết quả đánh giá. CSV nguồn không có nhiệt độ mục tiêu thực; nhiệt độ trong benchmark là mô phỏng. Bộ benchmark và kết quả lưu trước đó dùng tháng 1 để học, tháng 2–12 để kiểm thử; chúng không phải kết quả của cách chia mới.

## Chạy đánh giá trên ba tập

```powershell
.\.venv\Scripts\python.exe -m src.danh_gia_cac_tap --workers 3
```

Pipeline này học năm profile từ toàn bộ các dòng train được gán cho từng profile theo lịch mô phỏng. Nhiệt độ mục tiêu được tạo bằng công thức tuyến tính cố định và nhiễu Gaussian SD 0,20°C; không phải dữ liệu nhiệt độ đo thực. Các profile và giá tham chiếu đều giữ cố định khi đánh giá validation/test. Ngưỡng Helper giữ mặc định, không tinh chỉnh trên validation/test. Train được báo cáo là đánh giá trong mẫu, không phải backtest lịch sử.

Mỗi ngày của cả ba tập chạy đủ chín tình huống ở chế độ `full`, không lấy mẫu ngày và không tự bỏ ngày. Kết quả mới lưu riêng trong `results/chia_tap/`, có dự đoán từng dòng, chỉ số hồi quy, từng lượt tấn công, bảng tổng hợp, mô hình train và cấu hình tái lập. Đọc `results/chia_tap/KET_QUA.md` hoặc trang **Kết quả thực nghiệm** sau khi chạy xong.
