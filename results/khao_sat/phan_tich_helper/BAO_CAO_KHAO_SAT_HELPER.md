# Khảo sát tình huống và Helper Tool Fig5

Kết quả từ 19 người, 8 tình huống S01–S08, 152 phản hồi đã ghi nhận. Đây là khảo sát tình huống của nhóm, không phải thử nghiệm người dùng tương tác trực tiếp với Squid hay thực nghiệm hiện trường của bài báo gốc.

## Chấm phản hồi thực

C1 là nhận diện tấn công. C2 là chẩn đoán của người khảo sát, không phải kết quả Helper. C3 là hành động được chọn, không phải hành động đã thực hiện hoặc khôi phục thiết bị thành công. Ba câu được chấm độc lập theo đáp án chuẩn do người dùng cung cấp.

Không chắc chắn (C1) và không đủ thông tin (C2) vẫn là phản hồi hợp lệ nhưng không được chấm đúng. Nhờ chuyên môn hỗ trợ (C3) là một lựa chọn có thật: được trình bày riêng, không đổi thành 'không chắc chắn'; theo đáp án chuẩn, lựa chọn này không đạt hành động yêu cầu. Dữ liệu thiếu (nếu có) có nhãn MISSING và bị loại khỏi mẫu số accuracy, không đổi thành sai hay 0.

| Nhóm | Lượt | C1 đúng/hợp lệ | C2 đúng/hợp lệ | C3 đúng/hợp lệ |
|---|---:|---:|---:|---:|
| A1 | 38 | 20/38 (52.63%) | 8/38 (21.05%) | 8/38 (21.05%) |
| A2 | 38 | 19/38 (50.00%) | 7/38 (18.42%) | 8/38 (21.05%) |
| A3 | 38 | 16/38 (42.11%) | 9/38 (23.68%) | 6/38 (15.79%) |
| NONE | 38 | 21/38 (55.26%) | 6/38 (15.79%) | 7/38 (18.42%) |
| ALL | 152 | 76/152 (50.00%) | 30/152 (19.74%) | 29/152 (19.08%) |

## Cây quyết định thực sự đang dùng

Nguồn logic: `src/helper_tool_fig5.py`, hàm `next_step`. Giao diện: `pages/4_Helper_Tool_Fig5.py`. Không dùng các bộ quy tắc minh họa khác trong app hoặc Helper cải tiến để thay thế Fig5.

1. Relay không bật/cắm điện → connection_issue; xử lý nguồn/kết nối, không kết luận A1/A2/A3/NONE.
2. Relay hoạt động nhưng ứng dụng không hoạt động → connection_issue.
3. Có Relay + app, không có biến động nhiệt bất thường: hỏi giá. Giá bất thường → A3, chuyển Manual và kiểm tra nguồn giá. Giá không bất thường → false_positive, theo dõi/kiểm tra thêm.
4. Có biến động nhiệt bất thường, không có thay đổi do người dùng được ghi nhận → A1, reset đúng profile rồi nhập lại sở thích.
5. Có biến động nhiệt và thay đổi do người dùng: hỏi lặp lại nhiệt độ rất thấp. Không lặp lại → A2, reset profile. Có lặp lại → false_positive, theo dõi/kiểm tra thêm.

Nhãn NONE trong bảng đánh giá được ánh xạ từ terminal false_positive của mã hiện có, tức là cây không đủ dấu hiệu kết luận tấn công; không phải bằng chứng chắc chắn không có tấn công. Cây không tự đọc C1/C2/C3 hay trích dấu hiệu từ trace.

Trang Fig5 ghi một CSV theo UUID khi kết thúc lượt, gồm thời gian, thời lượng, status, diagnosis, action_suggested và các answer_* dạng yes/no/để trống nếu chưa đi qua nhánh. action_suggested chỉ là hướng dẫn. Nhật ký này không có liên kết S01–S08/người khảo sát, nên không thể ghép thành kết quả Helper của khảo sát.

Lỗi nút Ghi nhận và tiếp tục đã được sửa ở trang Fig5 trước tích hợp này: nút gửi luôn khả dụng, câu trống được kiểm tra khi gửi. Kiểm thử giao diện xác nhận đi qua các nhánh và bắt đầu lượt mới không giữ lựa chọn cũ. Tích hợp khảo sát không sửa cây hay cơ chế ghi log.

## Khả năng phát lại Helper

Helper đạt kết luận: **0/8 tình huống**; NOT_EVALUABLE: **8/8**. Đầu vào replay chỉ là dấu hiệu tình huống có nguồn, không phải 152 câu trả lời khảo sát.

| Tình huống | Trạng thái | Câu hỏi thiếu để đi tiếp | Dữ liệu cần |
|---|---|---|---|
| S01 | NOT_EVALUABLE | relay | Trạng thái cắm điện và bật nguồn Relay trong chính tình huống khảo sát. |
| S02 | NOT_EVALUABLE | relay | Trạng thái cắm điện và bật nguồn Relay trong chính tình huống khảo sát. |
| S03 | NOT_EVALUABLE | relay | Trạng thái cắm điện và bật nguồn Relay trong chính tình huống khảo sát. |
| S04 | NOT_EVALUABLE | relay | Trạng thái cắm điện và bật nguồn Relay trong chính tình huống khảo sát. |
| S05 | NOT_EVALUABLE | relay | Trạng thái cắm điện và bật nguồn Relay trong chính tình huống khảo sát. |
| S06 | NOT_EVALUABLE | relay | Trạng thái cắm điện và bật nguồn Relay trong chính tình huống khảo sát. |
| S07 | NOT_EVALUABLE | relay | Trạng thái cắm điện và bật nguồn Relay trong chính tình huống khảo sát. |
| S08 | NOT_EVALUABLE | relay | Trạng thái cắm điện và bật nguồn Relay trong chính tình huống khảo sát. |

Các câu hỏi thiếu trên mọi nhánh được liệt kê trong `dau_hieu_can_bo_sung.csv` và `helper_ket_qua_tinh_huong.csv`. Không phải mọi nhánh đều cần cả sáu câu. Cột missing_next_question xác định câu đang chặn đường đi hiện tại.

Không thể suy ngược câu trả lời Relay/app/log từ nhãn đáp án A1/A2/A3/NONE. Các trace A1/A2/A3 khác trong dự án chưa có liên kết nguồn với S01–S08, nên không được dùng thay cho dấu hiệu của khảo sát.

## Accuracy Helper và đồng thuận

| Chỉ số | Tử số/mẫu số | Tỷ lệ | Đơn vị |
|---|---:|---:|---|
| HELPER: run_coverage | 0/8 | 0.00% | scenario |
| HELPER: diagnosis_accuracy | 0/0 | N/A (mẫu số 0) | scenario |
| USER_VS_HELPER: diagnosis_agreement | 0/0 | N/A (mẫu số 0) | recorded_response |
| HELPER: action_accuracy | 0/0 | N/A (mẫu số 0) | scenario |
| USER_VS_HELPER: action_agreement | 0/0 | N/A (mẫu số 0) | recorded_response |

Accuracy Helper tính theo tình huống có kết luận so sánh được. Đồng thuận User–Helper tính trên phản hồi có cả câu trả lời người dùng và đề xuất Helper tương ứng. Cùng một kết luận Helper cho một tình huống không phải 19 lần chạy độc lập. Mẫu số 0 là N/A, không phải accuracy 0%.

## Đối chiếu và giới hạn

Đối chiếu bảng điểm và tổng hợp cũ: 17/17 kiểm tra PASS. Chi tiết tại `doi_chieu_nguon.csv`. Các file đầu vào được giữ nguyên và kiểm tra SHA-256 trước/sau chạy.

Hình 7 có ba phần: (a) Nhận diện tấn công (C1), (b) Chẩn đoán nguyên nhân (C2), (c) Lựa chọn biện pháp xử lý (C3). Mỗi phần có cột chồng A1/A2/A3, 38 lượt mỗi loại, kèm số đếm và mẫu số. C2 là câu trả lời của người khảo sát; C3 là hành động được chọn. NONE được trình bày thành dải riêng bên dưới với đủ số đúng/sai/chưa chắc hoặc nhờ hỗ trợ. Không thêm cột Helper nếu chưa có kết quả hợp lệ.

Có 19 người trả lời lặp lại tám tình huống; 152 lượt không phải 152 người độc lập. Các tỷ lệ là thống kê mô tả. Không có khảo sát sau hỗ trợ, nên không suy ra hiệu quả cải thiện sau khi được Helper hỗ trợ. Hình 6 bài gốc đo trong bối cảnh và quy trình khác; đối chiếu cấu trúc không tạo thành kiểm định hơn/kém.

## Chạy lại

```powershell
cd D:\GK_ATBMHT
.\.venv\Scripts\python.exe -m src.phan_tich_khao_sat
```

Khi có dấu hiệu tình huống được xác minh, điền một bản sao của mẫu dấu hiệu (giữ bản chưa điền), ghi nguồn và loại nguồn scenario_document/scenario_log/scenario_trace rồi chạy:

```powershell
.\.venv\Scripts\python.exe -m src.phan_tich_khao_sat --evidence DUONG_DAN_DAU_HIEU.csv
```

Không điền dấu hiệu từ đáp án chuẩn hoặc từ việc người khảo sát chọn C2. Mỗi replay gọi đúng cây Fig5 với trạng thái riêng và không sửa trạng thái Squid.

Giao diện mới: `7_Ket_qua_khao_sat_va_Helper_Tool`. Dữ liệu công khai chỉ có mã P01–P19 và các lựa chọn có kiểm soát; không xuất họ tên/email, nguồn ID hoặc cột trải nghiệm AI.
