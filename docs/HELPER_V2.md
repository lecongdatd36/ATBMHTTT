# Helper V2 và quy trình đánh giá

Chạy `.\.venv\Scripts\python.exe -m src.danh_gia_helper_v2 --workers 3`.

V2 giữ mô hình Bayes đã học từ toàn bộ train. So với baseline, V2 bổ sung:

- Xác nhận chuỗi nhập thấp bất thường (ít nhất 12 lần nhập ≤12°C trong 90 phút), cần checkpoint được duyệt trước khi khôi phục.
- Dùng mean/covariance của checkpoint train cùng các thao tác hợp lệ đã xuất hiện trong log để giải thích thay đổi sở thích. Chỉ dùng log trước thời điểm quan sát, có giá hữu hạn và không có đầu vào thấp bất thường. Không đọc mô hình hiện tại ẩn, đường sạch hoặc nhãn tấn công.
- Kiểm tra độ lệch trung bình của nhiều mốc liên tiếp cùng profile, thay cho yêu cầu từng mốc phải vượt 2°C.

Grid và mục tiêu lựa chọn được ghi trước khi đọc validation. Chọn ngưỡng và cửa sổ từ 39 cấu hình, với báo động giả tối đa 5% trên từng nhóm bình thường, giá tăng hợp lệ và đổi sở thích. Cấu hình đã chốt là ngưỡng 0,18°C và cửa sổ bốn mốc. Tệp `selected_config.json` được lưu, băm SHA256 và kiểm tra không đổi sau khi chạy test.

Kết quả trong `results/helper_v2_final/` giữ nguyên giá điện, mô hình train, ngày, seed, nhiệt độ sinh và cường độ tấn công của `results/chia_tap/`. Bộ chấm dùng chung `score_assessments`, kiểm tra MAE trước xử lý trùng nhau trên toàn bộ 3.285 lượt. Bản baseline được giữ nguyên. Dữ liệu demo dùng ngày đầu tiên của test, đủ chín tình huống, không chọn ngày thành công.

Kết quả là mô phỏng. Bài báo gốc đo hành vi người dùng trong nghiên cứu thực địa, nên so sánh trực tiếp có ý nghĩa là **V2 với baseline cùng giao thức**. Test của baseline đã được xem trong giai đoạn phát triển. Cần một tập dữ liệu ngoài mới nếu muốn kiểm chứng kết luận nghiên cứu độc lập. Kết quả đầu độc mức nhẹ và thiếu nguồn tin vẫn có trong bảng đủ chín tình huống.
