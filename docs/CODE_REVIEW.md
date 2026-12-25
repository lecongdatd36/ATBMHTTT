# Kiểm tra mã nguồn

## Phạm vi đã đọc và sao lưu

Đã đọc toàn bộ app.py, các module src, bảy trang Streamlit gốc, tám tệp kiểm thử gốc, script tạo hình trong results và tài liệu hiện có trước khi sửa. Bản gốc nằm ở backups/GK_ATBMHT_ORIGINAL_20261214.zip với manifest SHA-256. Đã đọc toàn bộ PDF 19 trang và 19 slide CK_Squid_DOI.pptx. Các CSV lưu được đọc toàn bộ để kiểm kê schema, missing và đơn vị phân tích.

## Kiến trúc

Streamlit gọi các module Bayesian, profile, Helper và thu thập khảo sát. Giá điện từ data/raw được lọc thành data/processed. Kết quả mô phỏng cũ trong results được giữ nguyên làm đầu vào phân tích. final_evaluation ghi bảng/hình/thống kê mới; final_reporting ghi tài liệu có nguồn. Mỗi giao diện ghi thử vào results/demo hoặc vùng research mới, không sửa CSV khảo sát gốc. Bộ A/B v2 có thư mục riêng và schema thống nhất.

## Module

| Module | Chức năng | API chính |
|---|---|---|
| ab_study.py | Phân nhóm, schema v2, chấm độc lập, xác thực phiên và ghi độc quyền vào vùng Demo/Research. | allocate, score_response, validate_session, save_session, load_sessions |
| bayesian_model.py | Hạt nhân toán học thuần: posterior liên hợp, predictive/credible intervals, đổi hệ tọa độ mean và covariance. | posterior, predict_distribution, uncenter |
| danh_gia_helper_cai_tien.py | Bộ benchmark đã có: nhiệt độ tổng hợp, kiểm tra causal recovery và ablation trên cùng seed/ngày. | predict, make_case, run_case, wilson, summarize, plots, main |
| eda.py | Audit raw/processed, kiểm tra lưới UTC, giá âm/ngoại lai, xuất mười hình 300 DPI. | audit_prices, save_fig, run |
| evaluation_metrics.py | Chỉ số với mẫu số rõ, Wilson, bootstrap người tham gia, so sánh ablation theo cặp seed. | ratio, wilson_interval, binary_metrics, error_metrics, describe, bootstrap_mean, cluster_bootstrap, paired_seed_difference |
| final_evaluation.py | Đọc kết quả lưu, EDA, khảo sát, CI, confusion matrices, tái chạy kiểm chứng các cấu hình cũ. | write_csv, chart_matrix, survey, experiments, replay_existing, main |
| final_reporting.py | Sinh báo cáo, mapping và danh mục xuất bản từ kết quả đã xác minh. | md_table, write, mapping, review, diagrams, exhibit_catalog, protocols, extra_tables, main |
| helper_tool_cai_tien.py | Đối chiếu giá, checkpoint, log và điều kiện liên tiếp để đưa nghi vấn, hướng xử lý. | Config, Checkpoint, Assessment, assess |
| helper_tool_fig5.py | Cây câu hỏi Fig5, chỉ nhận câu trả lời boolean, không dùng nhãn đáp án. | Question, Result, next_step |
| kiem_thu_tich_hop.py | Assertions trên tệp kết quả tích hợp đã lưu. | kiem_tra |
| kiem_tra_khoi_phuc.py | Reset về prior hoặc Manual, có thể khác mô hình sạch đã học. | du_doan_mac_dinh |
| mo_hinh_bayesian_squid.py | Thí nghiệm minh họa BLR một ngày và bốn thao tác mô phỏng; xuất CSV/PNG qua main. | bayesian_update, predict, main |
| mo_phong_nguoi_dung_squid.py | Tác nhân với xác suất hành vi giả định; không phải khảo sát hoặc bằng chứng cải thiện con người. | extract_evidence, notice, helper_tool_check, diagnose, choose_action, simulate, summarize, write_csv, plot_summary, main |
| phan_tich_khao_sat.py | Kiểm tra schema, chấm C1/C2/C3, đối soát bảng cũ, replay Helper khi có bằng chứng có nguồn. | normalized_text, normalize_choice, read_csv, validate_survey, score_survey, summarize_users, stacked_data, load_evidence, replay_scenario, replay_all, compare_users_helper, evaluation_metrics, reconcile_sources, evidence_template, sha256, existing_csv_inventory, write_report, run_analysis, main |
| quan_ly_5_che_do_suoi.py | Năm tập quan sát độc lập, lịch 7×48 UTC, cập nhật/reset riêng profile và vùng lưu tùy chọn. | tao_lich_ngay, tao_du_lieu_mac_dinh, doc_trang_thai, luu_trang_thai, doc_gia_dien, cap_nhat_bayesian, _cap_nhat_bayesian_legacy, du_doan, them_du_lieu_hoc, reset_profile, sua_lich, tao_bang_du_doan, main |
| research_sources.py | Chụp metadata Crossref 12 DOI và xuất Markdown/BibTeX/CSV. Chỉ --refresh truy cập mạng thư mục tham khảo. | fetch, run |
| tan_cong_a1.py | Mô phỏng offline A1 có dấu vết, giữ nguyên cơ chế cũ. | cap_nhat, du_doan |
| tan_cong_a2.py | Mô phỏng offline A2 ẩn đầu vào giả, giữ quyết định AI. | cap_nhat, du_doan |
| tan_cong_a3.py | Mô phỏng sai giá năm giờ, không cập nhật tham số AI. | du_doan |
| tan_cong_theo_profile.py | Tích hợp ba tình huống đã có với lịch năm profile; không mở rộng khả năng tấn công. | profile_tai, du_doan_theo_lich, du_doan_theo_tien_trinh, sai_lech_trung_binh |
| tong_hop_thu_nghiem_ab.py | Tách v1/v2, chỉ tổng hợp phiên người thật hoàn chỉnh; v2 dùng bootstrap theo người. | load_completed, main |
| ui_common.py | Chế độ làm việc, vùng ghi theo phiên và chặn trang có đáp án khi A/B đang diễn ra. | setup_mode, writable_results, guard_study |
| ve_bieu_do_ket_qua.py | Đọc per-step CSV để tính MAE và vẽ, đã bỏ số MAE viết cố định. |  |
| ve_hinh7_khao_sat.py | Biểu đồ đáp án chồng của nhóm; tên lịch sử Hình 7 không đồng nghĩa timeline Figure 7 bài gốc. | plot_figure7, metric_to_question, plot_user_helper |
| xu_ly_du_lieu_gia_dien.py | Script xử lý legacy lọc năm UTC, loại thiếu/trùng, in checksum. Không tự chạy khi import sau chỉnh sửa. |  |

## Phân biệt phần tái hiện và đóng góp nhóm

Năm profile, học BLR theo giá/nhiệt độ, XAI tuyến tính, reset, Manual và cây Fig5 là tái hiện một phần. Checkpoint, giá đối chiếu, giải thích bằng chứng và kiểm tra phục hồi theo thời gian là đề xuất của nhóm. Khảo sát 19 người của nhóm khác 10 hộ/18 người trong bài. Benchmark kỹ thuật và tác nhân giả lập là hai loại mô phỏng riêng, không phải kết quả người dùng.

## Lỗi và sửa chữa

| Ưu tiên | Phát hiện | Cách xử lý và phạm vi |
|---|---|---|
| P0 | ve_bieu_do_ket_qua.py hardcode ba MAE | Đọc lại per-timestep CSV để tính và vẽ |
| P0 | Khảo sát ép 19 người | Mặc định suy số người từ dữ liệu; vẫn yêu cầu mỗi người đủ S01–S08; test thêm người thứ 20 |
| P0 | Demo sửa trạng thái/kết quả chung | Vùng ghi riêng theo phiên; trang profile không xuất dự đoán chỉ vì rerun |
| P0 | A/B có recommendation nhưng B thiếu mô tả hành động rõ | Hiển thị hành động, lưu diagnosis/action và lựa chọn người dùng thành các cột riêng |
| P0 | Người tham gia có thể chuyển trang thấy đáp án | Guard trên các trang kết quả khi ab_active và ẩn navigation tại A/B. Đây là kiểm soát trong cùng phiên, không phải ranh giới xác thực server |
| P1 | Không có CI phù hợp dữ liệu lặp | Bootstrap cụm người 10.000 lần; ablation resample theo seed giữ các case trong cùng seed |
| P1 | Các mốc bất thường cách xa nhau vẫn có thể được coi liên tiếp | Yêu cầu khoảng cách 30 phút trong helper cải tiến |
| P1 | prior/observations không kiểm tra NaN/Infinity | Hạt nhân BLR kiểm tra giá trị hữu hạn và covariance SPD |
| P1 | Import script mô hình/tiền xử lý có thể ghi tệp | Đưa phần xuất vào main, import không tái tạo kết quả |
| P1 | Chỉnh lịch 6.1h bị làm tròn lặng lẽ | Từ chối giờ không nằm trên lưới 30 phút |
| P1 | Phiên A/B chưa kiểm tra thời gian âm, điểm bị sửa | Schema v2 kiểm tra provenance, tính lại điểm, timestamp và ghi exclusive |
| P2 | API use_container_width đã cũ | Chuyển các trang đã sửa sang width='stretch' |

## Nguy cơ sai lệch và phần còn thiếu

1. Bộ 5 seed legacy dùng mô hình sau đầu độc để suy ngược cả ngày. Giữ dữ liệu lịch sử, chỉ báo như thí nghiệm trạng thái cuối, không dùng làm ước lượng causal theo thời gian. A3 là cùng một điều kiện lặp năm lần, SD=0 không chứng minh ổn định ngoài mẫu.
2. Tác nhân mô phỏng có xác suất chú ý/chẩn đoán/hành động giả định, không được tinh chỉnh để khớp tỷ lệ bài. Bản cũ ở mo_phong_nguoi_dung không có đầy đủ mã sinh tương ứng, chỉ kiểm tra lại tổng hợp.
3. N_CHANGE là đổi sở thích hợp lệ và có báo nhầm. Thiếu checkpoint/nguồn giá và đầu độc nhẹ chưa được phát hiện; cần báo cả các trường hợp này.
4. Bộ benchmark dùng checkpoint/giá đối chiếu được giả định tin cậy. Chưa có chữ ký hoặc kho chống sửa. Seed/ngày là đơn vị sinh mẫu, vẫn chia sẻ một chuỗi giá lịch sử và cơ chế sinh.
5. 'uncertain' trong CSV benchmark nghĩa là có ít nhất một mốc chưa rõ trong ngày, không phải tỷ lệ bỏ phiếu cuối. Không lấy 1−uncertain làm coverage. Coverage binary báo cáo theo sự kiện có/không có cờ, không có nghĩa hệ thống chắc chắn kết luận bình thường.
6. Không có dữ liệu người tham gia A/B Research được xác minh. Các CSV thử giao diện cũ không tự được coi là khảo sát chính thức.
7. S01–S08 thiếu bằng chứng relay/app/log/giá có nguồn để chạy cây Fig5; giữ NOT_EVALUABLE. Các trace khác không có khóa liên kết nguồn nên không thay thế.
8. Khảo sát gốc không chứa timestamp tương tác, reset hoặc thực thi hành động; không dựng timeline giả. Bản đồ đáp án theo tình huống được ghi nhãn riêng.
9. Nguồn tải CSV giá chưa có URL/ngày tải trong dự án. Đã xác nhận raw→processed khớp và hash; không tuyên bố đã chứng thực chuỗi cung cấp dữ liệu.

## Công việc còn lại theo ưu tiên nghiên cứu

P0: điền bằng chứng tình huống với nguồn độc lập; thu phiên A/B thật sau khi đóng băng protocol và tuyển người. P1: thiết kế cỡ mẫu, cân bằng thứ tự, đánh giá chi phí báo nhầm và hành động thực thi. P2: nghiên cứu calibration 99% trên dữ liệu tương lai độc lập, giao diện phổ thông ít thuật ngữ hơn, xác thực kho checkpoint. Những việc này cần dữ liệu mới, không được suy ra từ benchmark hiện có.
