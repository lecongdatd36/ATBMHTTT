# Đối chiếu bài báo gốc

Đã đọc 19 trang của baibaogoc.pdf, năm bảng và bảy hình. Trang bên dưới là số trang in trong PDF người dùng cung cấp.

| Thành phần bài báo | Trang | Nội dung | File code tương ứng | Mức độ tái hiện | Điểm khác biệt | Hạn chế |
|---|---|---|---|---|---|---|
| Table 1 | 3 | Năm nguyên tắc thiết kế an ninh: chỉ dẫn, quan sát hành vi, dấu hiệu, hỗ trợ xử lý, phản hồi sau xử lý | app.py; pages/4_Helper_Tool_Fig5.py; src/helper_tool_cai_tien.py | Partially reproduced | Bổ sung checkpoint và đối chiếu giá | Chưa đo trải nghiệm/cảm giác trong nhà |
| Table 2 | 6 | A1 20 phút, A2 một giờ và ẩn đầu vào, A3 năm giờ; reset hoặc Manual | src/tan_cong_a1.py; src/tan_cong_a2.py; src/tan_cong_a3.py; src/tan_cong_theo_profile.py | Partially reproduced | Nhiệt độ, cường độ và hệ số giá là mô phỏng | Không có thiết bị hoặc dữ liệu hộ gốc |
| Table 3 | 8 | Đặc điểm 10 hộ, 18 người | docs/PAPER_MAPPING.md | Not reproducible | Khảo sát nhóm là tập độc lập | Không có dữ liệu cá nhân nghiên cứu gốc để tái lập |
| Table 4 | 9 | Ba tuần làm quen và bốn tuần can thiệp | pages/6_Thu_Nghiem_AB.py; docs/AB_PROTOCOL.md | Partially reproduced | Pilot sáu tình huống ngắn với phân nhóm giao diện | Không tái lập nghiên cứu thực địa bảy tuần |
| Table 5 | 9 | Sáu mục tiêu huấn luyện từ mở Helper đến retrain profile | pages/1_Quan_ly_lich_suoi.py; pages/4_Helper_Tool_Fig5.py | Partially reproduced | Hướng dẫn bằng văn bản và demo | Thiếu video một phút và trải nghiệm thiết bị |
| Figure 1 | 4 | Van, relay, cube, ứng dụng | app.py; results/figures/01_architecture.png | Partially reproduced | Chỉ kiến trúc phần mềm offline | Không giao tiếp Netatmo, không đo nhiệt phòng |
| Figure 2 | 5 | Lịch tuần và năm heating profile | src/quan_ly_5_che_do_suoi.py; pages/1_Quan_ly_lich_suoi.py | Partially reproduced | Lịch mặc định của nhóm, UTC | Không khẳng định trùng khung giờ ảnh bài gốc |
| Figure 3 | 5 | XAI: lịch nhiệt độ, gauge, posterior 99%, lịch sử nhập, nhật ký | app.py; pages/9_Mo_hinh_Bayesian.py; pages/1_Quan_ly_lich_suoi.py | Partially reproduced | Tách credible và predictive interval; gauge ngưỡng nhóm | Chưa có tua toàn bộ lịch sử posterior và chuẩn hóa gauge gốc |
| Figure 4 | 7 | Dấu hiệu thừa log, gauge bất thường, giá khác ngày | pages/2_Phat_hien_tan_cong.py; pages/5_Helper_Cai_Tien.py | Partially reproduced | Dữ liệu trace đã lưu và thước đo số | Thiếu dấu hiệu âm thanh và cảm giác lạnh |
| Figure 5 | 7 | Cây kiểm tra theo câu trả lời người dùng | src/helper_tool_fig5.py; pages/4_Helper_Tool_Fig5.py | Partially reproduced | Tái dựng logic, không phải mã/ảnh/video gốc | Thiếu bằng chứng tình huống S01–S08 để chạy replay |
| Figure 6 | 10 | Nhận biết, chẩn đoán Helper và hành động thực tế theo hộ | src/phan_tich_khao_sat.py; src/final_evaluation.py | Partially reproduced | Biểu đồ C1/C2/C3 độc lập, C2 là người trả lời | Không có khảo sát sau hỗ trợ; C3 chỉ là lựa chọn |
| Figure 7 | 12 | Timeline timestamp tấn công, reset, nhập nhiệt, Helper | results/statistics/survey_audit.json | Not reproducible | Chỉ xuất bản đồ đáp án theo S01–S08 | Không có timestamp hoặc chuỗi tương tác gắn với khảo sát |
| Checkpoint + giá đối chiếu | N/A | Công cụ dựa trên bằng chứng và khôi phục có kiểm chứng | src/helper_tool_cai_tien.py; src/danh_gia_helper_cai_tien.py | Proposed improvement | Tự động hóa kiểm tra, giữ sở thích qua checkpoint | Nguồn tin cậy giả định, chưa có bằng chứng hiệu quả người dùng |
| Hiệu quả người dùng A/B | N/A | Hai giao diện trên cùng dữ liệu, phân ngẫu nhiên | src/ab_study.py; pages/6_Thu_Nghiem_AB.py | Not implemented | Đã có hệ thống thu thập, chưa có dữ liệu nghiên cứu | Không ước lượng hiệu ứng khi chưa có phiên Research |

Reproduced = tái hiện đầy đủ phạm vi định nghĩa. Không gán mức này cho nghiên cứu hộ gia đình vì thiếu mã, dữ liệu và thiết bị gốc. Partially reproduced = một phần cơ chế/giao diện. Proposed improvement = đóng góp đề xuất của nhóm. Not reproducible = thiếu dữ liệu. Not implemented = chưa thực hiện phép nghiên cứu/đo lường.

Bài báo không công bố prior covariance, noise variance, hệ số slope hoặc các ngưỡng chuẩn hóa gauge đủ để lấy nguyên xi. Nhiệt độ mặc định 22°C có trong mục 3.1, nhưng code đặt 22°C tại giá tham chiếu là quy ước của nhóm, khác y-intercept khi giá bằng 0.

DOI: https://doi.org/10.1016/j.cose.2024.104112. Mục Data availability (tr.17) nêu tác giả không được phép chia sẻ dữ liệu.
