# Protocol pilot A/B v2

Mục tiêu: so sánh hai giao diện hỗ trợ trên cùng sáu tình huống đã lưu ở asset_seed=1000. A (standard) dùng cây Fig5; B (assisted) dùng kiểm tra bằng chứng tự động. Đây là phép so sánh một gói giao diện/thông tin hỗ trợ, không tách riêng tác động của màu sắc hoặc một câu giải thích.

Phân ngẫu nhiên ở cấp người bằng SystemRandom/secrets, không dựa vào đáp án. Trật tự sáu tình huống được xáo trong từng phiên. Cùng mã người chỉ có một phiên hoàn chỉnh trong phân tích. Cỡ mẫu chưa được xác định bằng power analysis, vì vậy kết quả tương lai phải được xem là pilot cho đến khi có protocol/cỡ mẫu phù hợp.

Trước tham gia, đọc mô tả lưu câu trả lời, mã ngẫu nhiên và thời gian, không nhập thông tin cá nhân. Đóng băng phiên bản nghiên cứu trước tuyển người. Chọn Research để ghi results/thu_nghiem_ab_v2; Demo ghi results/demo/thu_nghiem_ab_v2. Không chuyển phiên Demo thành Research. Trang Demo và Research dùng cùng asset, khác vùng lưu và provenance.

Trong phiên ẩn mã tình huống/nhãn chuẩn và các cột chấm, giữ recommendation là nhận định có thể sai của công cụ. Người dùng có thể gửi khi chưa hoàn tất cây; helper_completed ghi riêng để không đánh đồng chưa dùng với dùng sai. Ghi recommended_diagnosis, recommended_action, user_detection, user_diagnosis và user_action riêng. Chỉ lưu CSV nghiên cứu khi đủ sáu lượt, ghi exclusive không ghi đè. Rerun giữ bộ phân nhóm, thứ tự, câu trả lời và đồng hồ trong session_state.

Guard chặn xem đáp án ở các trang khác trong cùng phiên trình duyệt. Không có xác thực hay cơ chế ngăn người dùng mở trình duyệt mới để xem kết quả. Khi khảo sát chính thức cần điều phối ở một phiên riêng hoặc tách triển khai ứng dụng người tham gia và nghiên cứu viên. Đây là giới hạn của ứng dụng cục bộ.

Chấm C1/C2/C3 độc lập. C1 chưa rõ, C2 unknown, C3 unknown là đáp án hợp lệ nhưng không đúng theo khóa. Thời gian là thời lượng tác vụ trên trình duyệt, bao gồm thời gian đọc và rời trang; không phải độ trễ xử lý thiết bị. Phản hồi khảo sát chỉ đo lựa chọn hành động.

Tổng hợp theo người, bootstrap người 10.000 lần; khi so sánh hai nhóm độc lập resample người riêng trong từng arm. Không ghép cặp người giữa arm. Chỉ so sánh trên phiên cùng study_version và bộ asset. Báo số người, phiên bị loại và nguyên nhân, không chọn lọc dựa trên kết quả đúng/sai.

Chưa có phiên A/B Research thật được xác minh trong dữ liệu bàn giao. Không tạo hình kết quả A/B. Dữ liệu thử giao diện tự động luôn ghi thư mục tạm QA, không vào dữ liệu nghiên cứu.
