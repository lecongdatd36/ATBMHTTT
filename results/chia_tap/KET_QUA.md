# Kết quả train / validation / test

Nhiệt độ và tấn công là mô phỏng trên giá điện London 2019. Đây không phải độ chính xác trên nhiệt độ thực hay người dùng thực.

Mô hình học từ toàn bộ train, cố định khi dự đoán validation/test. Ngưỡng Helper giữ mặc định, không tối ưu trên validation hoặc test. Train là đánh giá trong mẫu; hai tập còn lại là ngoài mẫu.

## Dự đoán nhiệt độ mô phỏng

| Tập | Dòng | MAE (°C) | RMSE (°C) | R² |
| --- | ---: | ---: | ---: | ---: |
| train | 12240 | 0.1587 | 0.1993 | 0.9314 |
| validation | 2640 | 0.1605 | 0.2004 | 0.9329 |
| test | 2640 | 0.1583 | 0.1988 | 0.9341 |

## Phát hiện và khôi phục

Mỗi ngày chạy đủ 9 tình huống ở chế độ full. Bảng dưới chỉ gộp A1/A2/A3 cho các tỷ lệ phát hiện và khôi phục; báo động giả tính riêng trên A0.

| Tập | Ngày | Lượt (9 tình huống) | Phát hiện A1–A3 | Khôi phục A1–A3 | Báo động giả A0 |
| --- | ---: | ---: | ---: | ---: | ---: |
| train | 255 | 2295 | 34.51% | 34.51% | 0.00% |
| validation | 55 | 495 | 35.76% | 35.76% | 0.00% |
| test | 55 | 495 | 35.76% | 35.76% | 0.00% |

## Từng tấn công

| Tập | Tình huống | Lượt | Phát hiện | Chẩn đoán | Khôi phục | MAE trước (°C) | MAE sau (°C) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| train | A1 | 255 | 0.00% | 0.00% | 0.00% | 0.3130 | 0.3130 |
| train | A2 | 255 | 3.53% | 3.53% | 3.53% | 0.5911 | 0.5464 |
| train | A3 | 255 | 100.00% | 100.00% | 100.00% | 1.5853 | 0.0000 |
| validation | A1 | 55 | 0.00% | 0.00% | 0.00% | 0.3449 | 0.3449 |
| validation | A2 | 55 | 7.27% | 7.27% | 7.27% | 0.6329 | 0.5236 |
| validation | A3 | 55 | 100.00% | 100.00% | 100.00% | 1.3154 | 0.0000 |
| test | A1 | 55 | 1.82% | 1.82% | 1.82% | 0.3869 | 0.3345 |
| test | A2 | 55 | 5.45% | 5.45% | 5.45% | 0.6716 | 0.5329 |
| test | A3 | 55 | 100.00% | 100.00% | 100.00% | 1.5635 | 0.0000 |

## Cách đọc kết quả

- Mỗi profile học toàn bộ các mốc train thuộc lịch của profile đó. Đây là lịch mô phỏng, không có nhãn nhiệt độ thực trong CSV.
- Nhiễu nhãn là Gaussian với SD 0,20°C. Prior và noise variance của mô hình giữ như mã gốc (0,25°C²). Khoảng dự đoán 95% vì vậy có thể bao phủ cao hơn 95%.
- Khôi phục yêu cầu có phát hiện, hành động đúng và MAE sau hành động ≤0,5°C đồng thời giảm so với không xử lý. Không phát hiện không được tính là khôi phục.
- Các checkpoint là bản sao mô hình train trong mô phỏng. Train là replay trong mẫu, không phải backtest theo thời gian. Với validation/test, toàn bộ dữ liệu học đều có trước ngày đánh giá.
- Tấn công chỉ thêm 24–120 quan sát trên mô hình đã học hàng nghìn quan sát mỗi profile; tác động có thể nhỏ hơn ngưỡng phát hiện 2°C. Các tỷ lệ thấp vẫn được báo cáo, không loại ngày hoặc đổi ngưỡng để nâng kết quả.
- Không cập nhật mô hình nền từ validation/test. Cập nhật bằng dữ liệu tấn công chỉ tồn tại trong bản sao của từng kịch bản rồi bị bỏ.
- Chi tiết chín tình huống và CI Wilson 95% có trong `tong_hop_tan_cong.csv`; CI mô tả lượt mô phỏng, không suy ra hiệu quả trên dân số.
