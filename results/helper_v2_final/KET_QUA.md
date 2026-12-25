# Đánh giá Helper V2

Cùng dữ liệu, mô hình train, ngày, seed, cường độ tấn công và cách chấm với bản baseline. Nhiệt độ và tấn công là mô phỏng. Các tỷ lệ này không phải hiệu quả người dùng của bài báo.

Chọn cấu hình bằng validation: ngưỡng trung bình 0.18°C, cửa sổ 4 mốc liên tiếp cùng hồ sơ. Bổ sung phát hiện chuỗi ≥12 lần nhập ≤12°C trong 90 phút khi có checkpoint được duyệt. Tối đa 5% báo động giả trên từng nhóm A0, N_PRICE và N_CHANGE của validation. Chốt cấu hình trước khi nạp test, không đổi cường độ tấn công hay nhãn chấm.

V2 dùng mean/covariance trong checkpoint train để tính lại dự đoán từ các thao tác hợp lệ nhìn thấy trong log. Chỉ dùng thao tác có trước thời điểm đánh giá và không có chuỗi nhập thấp. Độ lệch còn lại mới dùng để phát hiện A2. Không truyền mô hình hiện tại ẩn hoặc nhãn chuẩn vào detector.

| Tập | Tấn công | Lượt | Phát hiện baseline | Phát hiện V2 | Khôi phục V2 |
| --- | --- | ---: | ---: | ---: | ---: |
| train | A1 | 255 | 0.00% | 100.00% | 99.61% |
| train | A2 | 255 | 3.53% | 99.61% | 99.61% |
| train | A3 | 255 | 100.00% | 100.00% | 100.00% |
| validation | A1 | 55 | 0.00% | 100.00% | 100.00% |
| validation | A2 | 55 | 7.27% | 100.00% | 96.36% |
| validation | A3 | 55 | 100.00% | 100.00% | 100.00% |
| test | A1 | 55 | 1.82% | 100.00% | 100.00% |
| test | A2 | 55 | 5.45% | 98.18% | 98.18% |
| test | A3 | 55 | 100.00% | 100.00% | 100.00% |

## Báo động giả trên tình huống không tấn công

| Tập | Tình huống | Báo nhầm / lượt | Tỷ lệ |
| --- | --- | ---: | ---: |
| train | A0 | 1/255 | 0.39% |
| train | N_PRICE | 1/255 | 0.39% |
| train | N_CHANGE | 0/255 | 0.00% |
| validation | A0 | 0/55 | 0.00% |
| validation | N_PRICE | 0/55 | 0.00% |
| validation | N_CHANGE | 0/55 | 0.00% |
| test | A0 | 0/55 | 0.00% |
| test | N_PRICE | 0/55 | 0.00% |
| test | N_CHANGE | 0/55 | 0.00% |

## Giới hạn

- Các quy luật sinh dữ liệu và nguồn tin cậy đều là giả định mô phỏng. Cần kiểm tra bằng dữ liệu thực và kịch bản rộng hơn.
- A1 trong mô phỏng có chuỗi nhập thấp nhìn thấy được. V2 phát hiện dấu hiệu này trước khi sai lệch mô hình lớn.
- Thiếu checkpoint hoặc nguồn giá vẫn được báo cáo riêng trong bảng chín tình huống, không bỏ khỏi dữ liệu xuất.
- Train là đánh giá trong mẫu. Validation phục vụ chọn tham số. Test dùng cấu hình đã chốt.
- Test của baseline đã được xem trước khi phát triển V2. V2 chỉ chọn tham số từ validation, nhưng cần một tập ngoài mới để kiểm chứng kết luận nghiên cứu độc lập.
- Hiệu quả vượt baseline cùng giao thức không đồng nghĩa vượt nghiên cứu thực địa của bài báo.
