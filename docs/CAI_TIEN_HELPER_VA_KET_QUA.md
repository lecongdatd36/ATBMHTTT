# Cải tiến Helper Tool và cách đọc kết quả

Bản cập nhật này bổ sung một hướng cải tiến kỹ thuật đã chạy được, một giao diện giải thích bằng chứng và một pilot A/B để thu câu trả lời người thật. Kết quả dưới đây **chưa chứng minh vượt bài báo về hiệu quả đối với người dùng**.

## 1. Bài gốc đo gì?

Đã đối chiếu trực tiếp `baibaogoc.pdf`, Hình 6, trang in số 10:

| Tấn công | Người dùng phát hiện | Helper chẩn đoán đúng | Người dùng chọn/xử lý đúng theo bài |
|---|---:|---:|---:|
| A1 | 100% | 90% | 93% |
| A2 | 95% | 45% | 93% |
| A3 | 40% | 10% | 0% |

Đây là nghiên cứu thực địa với 10 hộ, 18 người, mỗi hộ trải qua hai lần cho mỗi loại tấn công. Không quy đổi máy móc mọi tỷ lệ trên thành số nguyên trên 20: giữ nguyên tỷ lệ mà hình công bố. Phần phương pháp và kết quả liên quan nằm ở mục 5 và 6. Dữ liệu người tham gia gốc không được tác giả chia sẻ.

Phần mô phỏng tác nhân trước đây trong dự án dùng xác suất chú ý, chẩn đoán và chọn hành động do nhóm giả định. Tăng những xác suất đó sẽ tăng tỷ lệ mô phỏng, nhưng không đủ để chứng minh đã cải thiện hệ thống. Bản cập nhật không sửa những xác suất đó và không ghi đè kết quả cũ.

## 2. Những thứ đã làm và vì sao chúng giúp ích

### Phát hiện từ bằng chứng thay vì biết sẵn đáp án

Mã: `src/helper_tool_cai_tien.py`.

Hàm `assess` chỉ nhận thời gian, profile đang hoạt động, mục tiêu nhiệt độ, giá hệ thống nhận, giá đối chiếu, checkpoint và nhật ký người dùng có thể xem. Hàm không nhận nhãn A1/A2/A3 hoặc đường nhiệt độ sạch của thí nghiệm.

- **A3:** so giá nhận với giá đối chiếu ở cùng mốc. Báo bất thường khi chênh lệch lớn hơn `max(0,5 p/kWh; 20% × |giá đối chiếu|)`. Giá cao ở cả hai nguồn không bị tự coi là tấn công. Cách tính xử lý được giá âm và giá bằng 0.
- **A1/A2:** checkpoint là bản mô hình đã được duyệt và lưu trước khi tấn công. Tính nhiệt độ checkpoint sẽ dự đoán tại chính mức giá đang nhận. Nếu nhiệt độ hiện tại lệch quá 2°C trong hai mốc liên tiếp của cùng profile thì nghi mô hình đã thay đổi bất thường.
- **Phân biệt A1/A2:** nếu trong 90 phút có ít nhất 12 đầu vào nhiệt độ thấp không quá 12°C thì nghi A1; nếu không có chuỗi đó thì nghi A2. Không có log không chứng minh được log đã bị xóa: kết luận vẫn là **nghi vấn**, vì đổi sở thích hợp lệ cũng có thể làm mô hình lệch.
- **Thiếu dữ liệu:** checkpoint không được duyệt, chứa số không hợp lệ hoặc có thời gian không phù hợp sẽ không được dùng để khôi phục. Thiếu giá đối chiếu thì không tự xác nhận A3. Hai nhóm bằng chứng cùng bất thường thì chuyển sang kiểm tra bổ sung.

Ví dụ: giá cao nhưng hai nguồn cùng là 50 p/kWh thì chưa có bằng chứng A3. Giá nhận là 50 nhưng nguồn đối chiếu là 15 thì có bằng chứng cần kiểm tra nguồn giá.

### Khôi phục giữ lại sở thích đã học

Mã chạy mô phỏng: `src/danh_gia_helper_cai_tien.py`, hàm `run_case`.

- A1/A2: dùng lại tham số checkpoint của đúng profile, cách ly dữ liệu học mới của profile đó trong lượt mô phỏng. Những profile khác tiếp tục hoạt động.
- A3: cách ly nguồn giá đang nhận và tính lại từ giá đối chiếu đã xác minh; không reset mô hình chỉ vì giá bị can thiệp.
- Dự đoán sau xử lý được tính lại từ tham số mô hình và giá. Không lấy đường sạch để gán thẳng thành kết quả khôi phục.
- Chỉ tác động từ thời điểm phát hiện trở đi. Không sửa ngược quá khứ để làm giảm sai số.

Checkpoint và nguồn đối chiếu hiện là **giả định tin cậy trong môi trường mô phỏng**. Chưa có kho checkpoint chống sửa, chữ ký/xác thực giá hay dịch vụ giá độc lập trực tiếp. Muốn triển khai thật cần bổ sung và kiểm thử các thành phần đó.

### Giao diện xem được nguyên nhân

Trang `5_Helper_Cai_Tien` cho chọn tình huống và tua thời gian. Nó hiển thị độ lệch so checkpoint, độ lệch giá, số lượt nhập thấp và lý do hướng xử lý. Có cả tình huống bình thường, giá tăng thật và trường hợp công cụ thất bại.

Đường sạch chỉ xuất hiện trong phần kiểm chứng dành cho người chấm; không truyền nó vào hàm chẩn đoán.

### Pilot A/B để thu dữ liệu người thật

Trang `6_Thu_Nghiem_AB` phân ngẫu nhiên người tham gia vào một trong hai giao diện:

- `standard`: xem dữ liệu và dùng cây câu hỏi tái dựng từ Hình 5.
- `assisted`: xem cùng dữ liệu và nhận phân tích bằng chứng của bản cải tiến.

Mỗi người làm sáu tình huống theo thứ tự ngẫu nhiên: ba tấn công và ba tình huống không tấn công. Nhãn kịch bản không hiển thị trong khi làm. Ghi riêng câu trả lời phát hiện, chẩn đoán, hành động thực sự chọn và thời gian. Không tự tính khuyến nghị của công cụ thành hành động đúng của người tham gia.

Chỉ lưu phiên hoàn tất, không yêu cầu tên hay thông tin cá nhân. Mã tổng hợp chỉ đọc các phiên đúng cấu trúc từ thư mục pilot riêng, không trộn CSV tác nhân mô phỏng vào. Kiểm thử giao diện không tạo file giả làm dữ liệu người thật.

**Đây là pilot**, dùng một bộ tình huống cố định và tác vụ ngắn. Nó đo hành động được chọn, chưa đo hành động trên thiết bị hay hiệu quả trong sinh hoạt dài hạn. Chưa có người tham gia được tuyển và thu thập trong lần cập nhật này.

## 3. Kết quả đã chạy

Lần chạy được lưu dùng 100 seed, mỗi seed gắn với một ngày khác nhau từ tháng 2–12/2019. Giá tháng 1 được dùng để tạo sở thích học ban đầu và giá tham chiếu. Nhiệt độ, dữ liệu nhập và tấn công là mô phỏng. Ngưỡng cố định trước đánh giá, không chọn seed theo tỷ lệ bài báo.

Có **900 tình huống**: 100 lượt cho mỗi loại trong chín loại. Thêm **800 lượt bỏ từng thành phần** để kiểm tra đóng góp; tổng CSV chi tiết có 1.700 dòng. Các biến thể của cùng seed không phải những mẫu độc lập mới.

| Tấn công, n=100 mỗi loại | Phát hiện | Chẩn đoán | Chọn đúng hướng xử lý kỹ thuật | Khôi phục đạt tiêu chí |
|---|---:|---:|---:|---:|
| A1 | 100% | 100% | 100% | 100% |
| A2 | 100% | 100% | 100% | 100% |
| A3 | 100% | 100% | 100% | 98% |

“Khôi phục đạt tiêu chí” yêu cầu: phát hiện được, chọn đúng biện pháp, MAE sau thời điểm xử lý không quá 0,5°C và thấp hơn khi không xử lý trên cùng các mốc bị ảnh hưởng. Hai lượt A3 không được tính đạt vì sai lệch nhiệt độ ban đầu chỉ khoảng 0,043 và 0,050°C, dưới mức tác động tối thiểu 0,05°C của bộ chấm; giá vẫn bị phát hiện và nhiệt độ sau xử lý về đúng mô hình đối chiếu.

Tỷ lệ 100/100 có khoảng Wilson 95% xấp xỉ 96,30–100%, không có nghĩa hệ thống chắc chắn đúng trong mọi tình huống. Các khoảng này chỉ mô tả các lượt được tạo, không đại diện người dùng ngoài đời.

| Sai lệch nhiệt độ mục tiêu trên các mốc bị ảnh hưởng | Chưa xử lý | Có xử lý theo thời gian |
|---|---:|---:|
| A1 | 8,864°C | 1,580°C |
| A2 | 9,550°C | 1,622°C |
| A3 | 1,840°C | 0,000°C |

A1/A2 chỉ tính trên profile bị ảnh hưởng từ lúc bắt đầu đầu độc; không pha loãng bằng các profile khác. A3 tính trong khoảng giá bị thay đổi. Các số trên vẫn tính sai lệch trước phát hiện. Ở độ phân giải 30 phút và yêu cầu hai mốc liên tiếp, A1/A2 được phát hiện sau 55 phút kể từ khi bắt đầu đưa dữ liệu giả trong cấu hình này. A3 được phát hiện ngay tại mốc giá bất thường đầu tiên; đây là độ trễ theo mẫu, chưa tính độ trễ mạng hay con người.

### Những chỗ chưa tốt, cần nói rõ trong bài

| Kiểm thử, n=100 mỗi loại | Kết quả |
|---|---|
| Hoạt động bình thường | 0/100 báo động nhầm |
| Giá tăng hợp lệ ở cả hai nguồn | 0/100 báo động nhầm |
| Đổi sở thích hợp lệ, chưa duyệt vào checkpoint | **25/100 báo động nhầm**; khôi phục nhầm có thể làm mất cập nhật sở thích |
| A3 nhưng thiếu nguồn đối chiếu | 0/100 phát hiện; công cụ không đủ bằng chứng |
| Đầu độc nhưng checkpoint không được duyệt | 0/100 phát hiện |
| Đầu độc nhẹ | 0/100 phát hiện; sai lệch trung bình khoảng 0,707°C vẫn dưới quy tắc phát hiện |

Bỏ checkpoint khiến phát hiện A1/A2 giảm từ 100% xuống 0% trong cùng bộ kiểm thử. Bỏ giá đối chiếu khiến phát hiện A3 giảm từ 100% xuống 0%. Đây là bằng chứng về đóng góp của các thành phần trong môi trường mô phỏng, không phải so sánh với người tham gia bài gốc.

Tham số mô hình checkpoint và dữ liệu giá đối chiếu đều đúng theo cách bộ sinh thiết lập, nên bộ thử có điều kiện thuận lợi. Chưa khảo sát checkpoint bị đầu độc nhưng vẫn được đánh dấu duyệt, hai nguồn cùng bị can thiệp, tấn công kết hợp diện rộng, động lực nhiệt của phòng hoặc hành vi thực tế. Không suy rộng các tỷ lệ cao sang các điều kiện đó.

## 4. Dùng gì để viết trong bài của nhóm?

Có thể viết:

> Nhóm bổ sung cơ chế hỗ trợ chẩn đoán dựa trên đối chiếu giá và checkpoint mô hình từng profile, kèm khôi phục có kiểm chứng theo thời gian. Trên bộ tình huống mô phỏng được xác định trước, cơ chế nhận diện được ba dạng tấn công chính. Hiệu quả phụ thuộc vào nguồn đối chiếu đáng tin cậy; đổi sở thích hợp lệ và đầu độc nhẹ vẫn là các thách thức. Kết quả này là đánh giá kỹ thuật, chưa phải bằng chứng cải thiện hiệu quả của người dùng so với nghiên cứu gốc.

Chưa được viết “hệ thống vượt bài gốc vì 100% cao hơn 45%/10%”: hai bên đo đối tượng, thông tin đầu vào và điều kiện khác nhau.

Để kiểm tra hiệu quả đối với người dùng, chạy pilot hai nhóm, dự kiến trước cỡ mẫu theo mức cải thiện muốn phát hiện, cân bằng thứ tự tình huống và phân tích theo người tham gia. Khi báo cáo, tách tấn công với tình huống bình thường, báo cả phát hiện sai/bỏ sót, thời gian và hành động. Không coi sáu lượt của một người thành sáu người độc lập. Nếu mở rộng thành nghiên cứu thực địa, cần quy trình đồng thuận và phê duyệt nghiên cứu phù hợp của đơn vị.

## 5. Chạy lại và tìm file

Tại thư mục dự án:

```powershell
.venv/Scripts/python.exe -m src.danh_gia_helper_cai_tien --seeds 100
.venv/Scripts/python.exe -m streamlit run app.py
```

Trong thanh điều hướng Streamlit, mở `5_Helper_Cai_Tien` để xem giải thích và kết quả; mở `6_Thu_Nghiem_AB` để thực hiện pilot. Người đang tham gia pilot không nên mở các trang công bố đáp án.

Sau khi có các phiên người thật hoàn chỉnh:

```powershell
.venv/Scripts/python.exe -m src.tong_hop_thu_nghiem_ab
```

Nếu chưa có phiên thì chương trình thông báo chưa có dữ liệu, không tự tạo tỷ lệ.

Các đầu ra chính:

- `results/helper_cai_tien/ket_qua_ky_thuat.png`: biểu đồ kiểm thử kỹ thuật, ghi rõ nguồn mô phỏng.
- `results/helper_cai_tien/tong_hop.csv`: tỷ lệ, khoảng Wilson, MAE và độ trễ.
- `results/helper_cai_tien/tung_luot.csv`: từng seed, ngày và biến thể kiểm thử.
- `results/helper_cai_tien/cau_hinh.json`: ngưỡng, seed, ngày kiểm thử, SHA-256 dữ liệu và giới hạn.
- `results/helper_cai_tien/trace_*.csv`, `visible_log_*.csv`, `checkpoint_*.json`: một lượt minh họa tái lập cho mỗi tình huống.
- `results/thu_nghiem_ab/`: chỉ dành cho dữ liệu người thật điền vào pilot khi đã hoàn tất.

Kiểm chứng đã thực hiện: 23 unit test đạt; kiểm tra tích hợp dữ liệu cũ đạt; hai giao diện mới được chạy bằng Streamlit AppTest, gồm cả chín tình huống minh họa, hai nhánh giao diện pilot và ghi nhận câu trả lời. Biểu đồ PNG đã được mở kiểm tra trực quan.
