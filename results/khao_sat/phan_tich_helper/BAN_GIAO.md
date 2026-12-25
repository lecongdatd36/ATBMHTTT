# Bàn giao tích hợp khảo sát 19 người và Helper Fig5

Đã hoàn thành chấm lại 152 lượt, đối chiếu nguồn, tạo Hình 7 và thêm trang Streamlit. Chưa có dấu hiệu tình huống đủ để Helper kết luận: 0/8 đánh giá được, 8/8 NOT_EVALUABLE. Không dùng C2 làm kết quả Helper và không tạo câu trả lời khảo sát mới.

## Mã nguồn mới

1. `src/phan_tich_khao_sat.py`: kiểm tra dữ liệu, chuẩn hóa/chấm C1/C2/C3, phát lại Fig5 theo dấu hiệu có nguồn, thống kê mẫu số, đối chiếu nguồn, xuất kết quả và kiểm tra SHA-256.
2. `src/ve_hinh7_khao_sat.py`: Hình 7 ba phần cột chồng, PNG 300 DPI; biểu đồ User–Helper chỉ được xuất khi có kết luận Helper hợp lệ.
3. `pages/7_Ket_qua_khao_sat_va_Helper_Tool.py`: trang Hình 7, bảng tổng hợp, từng tình huống, khả năng phát lại Helper và phương pháp chấm.
4. `tests/test_phan_tich_khao_sat.py`: 22 kiểm thử dữ liệu, điểm, cây, thiếu dấu hiệu, mẫu số và pipeline trên dữ liệu thật.
5. `tests/test_khao_sat_page.py`: 2 kiểm thử giao diện khảo sát và trang chủ hiện tại.

**File mã nguồn cũ đã sửa trong lần tích hợp này: không có.** Streamlit tự đưa trang mới vào thanh điều hướng. Không sửa app.py, mô hình dự đoán nhiệt độ, các script mô phỏng A1/A2/A3, cây Fig5 hay nhật ký cũ.

## Đầu ra tại results/khao_sat/phan_tich_helper/

| File | Nội dung |
|---|---|
| `hinh7_khao_sat_nhom.png` | Hình 7, 4950 × 2700 px, 300 DPI |
| `phan_hoi_cham_diem.csv` | 152 phản hồi đã chấm, mã P01–P19, giữ nguyên lựa chọn |
| `tong_hop_hinh7.csv` | A1/A2/A3/NONE/ALL, số đúng, số hợp lệ, nhóm sai/không chắc/hỗ trợ/thiếu |
| `du_lieu_cot_chong_hinh7.csv` | Số đếm, mẫu số và tỷ lệ cho từng đoạn cột của hình |
| `tong_hop_theo_tinh_huong.csv` | Tám tình huống, mỗi tình huống 19 phản hồi, kèm trạng thái Helper |
| `helper_ket_qua_tinh_huong.csv` | Khả năng phát lại, đường đi, câu hỏi đang thiếu và dữ liệu cần |
| `so_sanh_user_helper.csv` | 152 phản hồi ghép trạng thái Helper; ô đồng thuận không đánh giá được để trống |
| `chi_so_danh_gia.csv` | Tử số/mẫu số/đơn vị/tỷ lệ; mẫu số 0 có tỷ lệ trống = N/A |
| `doi_chieu_nguon.csv` | 17 kiểm tra so với hai CSV kết quả cũ, đều PASS |
| `dau_hieu_can_bo_sung.csv` | Mẫu 48 ô câu hỏi–tình huống, answer để trống; không phải dữ liệu đã thu |
| `bang_ma_hoa_lua_chon.csv` | Bảng mã hóa các lựa chọn thực tế C1/C2/C3 |
| `kiem_ke_csv_nguon.csv` | Kiểm kê 54 CSV hiện có trước xuất, số dòng/cột/thiếu và SHA-256 |
| `kiem_tra_du_lieu.json` | Số mẫu, khả năng chạy Helper, checksum và các giới hạn |
| `BAO_CAO_KHAO_SAT_HELPER.md` | Phương pháp, cây hiện có, kết quả, câu hỏi thiếu và giới hạn diễn giải |
| `KET_QUA_KIEM_THU.json` | Kết quả kiểm thử thực tế đã quan sát |
| `BAN_GIAO.md` | Danh mục file và cách chạy |

Không có `so_sanh_user_helper.png` trong lần chạy hiện tại vì không có mẫu Helper hợp lệ. Không vẽ cột 0% để thay cho kết quả không xác định.

## Kết quả thực

| Nhóm | Lượt | C1 đúng | C2 đúng của người khảo sát | C3 chọn đúng |
|---|---:|---:|---:|---:|
| A1 | 38 | 20/38 (52,63%) | 8/38 (21,05%) | 8/38 (21,05%) |
| A2 | 38 | 19/38 (50,00%) | 7/38 (18,42%) | 8/38 (21,05%) |
| A3 | 38 | 16/38 (42,11%) | 9/38 (23,68%) | 6/38 (15,79%) |
| NONE | 38 | 21/38 (55,26%) | 6/38 (15,79%) | 7/38 (18,42%) |
| ALL | 152 | 76/152 (50,00%) | 30/152 (19,74%) | 29/152 (19,08%) |

Mỗi câu có 152 phản hồi hợp lệ, không có ô trả lời thiếu. Không chắc chắn (30 C1), không đủ thông tin (27 C2) và nhờ chuyên môn hỗ trợ (53 C3) đều được giữ nguyên, không bị đổi thành câu khác.

Helper chưa có đầu vào Relay/app/log/giá gắn với S01–S08, nên accuracy và tỷ lệ đồng thuận là N/A, mẫu số 0. Những CSV mô phỏng khác không có liên kết nguồn tới tám tình huống khảo sát. Cần bổ sung dữ liệu tình huống, không suy dấu hiệu từ đáp án hoặc lựa chọn của người khảo sát.

## Kiểm thử

- 49/49 unit test và Streamlit AppTest: PASS, 0 lỗi.
- 11/11 kiểm tra tích hợp dữ liệu tấn công hiện có: PASS.
- 17/17 kiểm tra đối chiếu hai bảng kết quả cũ: PASS.
- Hình được kiểm tra 300 DPI và mở xem trực quan.
- SHA-256 xác nhận các CSV nguồn và trạng thái Squid được giữ nguyên.
- Fixture kiểm thử không được xuất thành kết quả nghiên cứu hoặc dữ liệu người tham gia.

## Chạy lại và mở giao diện

```powershell
cd D:\GK_ATBMHT
.\.venv\Scripts\python.exe -m src.phan_tich_khao_sat
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Trong thanh điều hướng chọn `7_Ket_qua_khao_sat_va_Helper_Tool`. Nếu ứng dụng đã chạy, tải lại trang để thấy mục mới.

Mở hình trực tiếp:

```powershell
Invoke-Item .\results\khao_sat\phan_tich_helper\hinh7_khao_sat_nhom.png
```

Đây là thống kê mô tả khảo sát tình huống, không phải thực nghiệm hiện trường hay bằng chứng cải thiện sau hỗ trợ.

## Cập nhật cách trình bày Hình 7

Đã chỉnh `src/ve_hinh7_khao_sat.py`, `src/phan_tich_khao_sat.py` và caption tại `pages/7_Ket_qua_khao_sat_va_Helper_Tool.py`. Ba phần của hình đều ghi rõ là phản hồi của người tham gia. C2 không mang nghĩa Helper chẩn đoán; C3 chỉ là lựa chọn biện pháp, chưa phải hành động đã thực hiện. A1/A2/A3 nằm trong các cột chồng, NONE được tách thành dải riêng bên dưới với đủ số đếm các nhóm kết quả. Hình ghi trạng thái Helper theo kết quả thực, hiện là 0/8 và N/A. Toàn bộ điểm và phản hồi khảo sát giữ nguyên. Sau chỉnh sửa, 49 kiểm thử tiếp tục PASS.
