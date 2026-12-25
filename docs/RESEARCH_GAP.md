# Khoảng trống và đóng góp

Nghiên cứu gốc (mục 7.2–7.4) chỉ ra khó khăn khi hiểu hành vi AI bình thường, thiếu mốc giá và xu hướng áp dụng reset cho nhiều nguyên nhân. Cải tiến của nhóm là đối chiếu dự đoán checkpoint và nguồn giá lưu riêng, giải thích bằng chứng và tính lại nhiệt độ sau xử lý theo thời gian.

Đây là đề xuất kỹ thuật đã đánh giá trong mô phỏng. Hai câu hỏi nghiên cứu còn mở: (1) giải thích bằng chứng có giúp người dùng chọn hành động phù hợp hơn cây Fig5 không, (2) cảnh báo nhầm có làm tăng reset sai, thời gian và mất sở thích không. Bộ A/B thu thập câu trả lời để kiểm tra chúng, chưa có kết quả nghiên cứu thật.

Đánh giá hiện có bổ sung chín kịch bản và ablation giữ cặp seed. Mức 100% trên A1/A2 chỉ phản ánh điều kiện sinh mẫu. 25% báo nhầm N_CHANGE và 0% phát hiện S_SUBTLE là giới hạn đáng chú ý. Không so sánh trực tiếp 100% thuật toán với 45% chẩn đoán Helper trong nghiên cứu hộ gia đình.

Các điểm mở trong RELATED_WORK.md chủ yếu là nhận xét của nhóm về phạm vi áp dụng. Không đồng nhất chúng với hạn chế mà tác giả các công trình tự công bố. Không gán xếp hạng tạp chí khi chưa xác minh nguồn/năm/ngành.
