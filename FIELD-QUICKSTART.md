# WasteWise – lọc nhanh 688 ảnh field bằng mắt

**Mục tiêu hôm nay:** sàng lọc ứng viên, chưa gán box và chưa khóa test. Không dùng YOLO, classifier hay tên ảnh để đoán lớp.

## 1. Mở và bắt đầu
- Mở `Review.html` trong thư mục WasteWise-v3 bằng Chrome thường trên Mac (không ẩn danh). Giữ đúng đường dẫn và cùng profile; dùng một tab duy nhất.
- Nhập tên người lọc. Kiểm tra ảnh lớn đã tải; nếu trắng/hỏng, bỏ qua bằng **Sau →**, ghi mã ảnh để xử lý lại.
- **Ảnh chưa lọc** nhảy tới ảnh đầu tiên còn thiếu quyết định. Nhập số thứ tự hoặc bấm ← Trước / Sau → để xem hay sửa ảnh.

## 2. Quyết định nhanh từng ảnh
- Nhìn toàn ảnh, chọn MỌI vật liệu thấy rõ: **1** plastic, **2** glass, **3** metal, **4** paper, **5** cardboard. **6 ignore** nếu chỉ có vật ngoài phạm vi hoặc chưa rõ theo quy tắc đề xuất.
- **Dùng / Enter** = giữ, phải có tên và ít nhất một nhãn. Không tăng diện tích nhận biết vật bằng tưởng tượng. Chưa vẽ box.
- **Loại** = chọn đúng lý do rồi bấm Loại: không có rác, tranh/ảnh ghép, trùng, giấy phép không phù hợp. Nếu chưa quyết được trường hợp khó, không đánh dấu nhầm; chuyển ảnh bằng Sau → và ghi mã/lý do cần cô xác nhận.
- Phím 1–6 đổi checkbox, Enter giữ và sang ảnh tiếp theo; nếu đang focus ô tên, số thứ tự, dropdown hoặc button, hãy click vùng trống hoặc dùng chuột. Enter không phải phím chọn bỏ.
- Muốn sửa quyết định: về đúng ảnh, chọn lại và bấm Dùng hoặc Loại. UI không có nút undo/clear.

## 3. Ảnh trùng/nhóm/nguồn
- Xem cặp TACO đầu tiên (dHash 6); bấm ảnh đối chiếu để mở to. **Ảnh cần đối chiếu** duyệt những ảnh có thumbnail tham chiếu, không bao gồm tất cả cảnh báo cùng tác giả.
- Không coi gần dHash hoặc cùng tên tác giả là trùng đã biết. So bằng mắt; nếu là cùng cảnh nhưng không cùng ảnh, ghi cặp cần gộp nhóm, không tự loại chỉ vì cùng nguồn/tên.
- Ghi mã ảnh, group_id, mã ảnh tham chiếu, quyết định và căn cứ trong bảng/note riêng nếu cần gộp nhóm hoặc phân xử. CSV hiện không có trường quyết định cặp hay sửa group_id.
- Trong thanh trên cùng, số mỗi lớp là số **group_id tạm thời khác nhau** có ít nhất một ảnh giữ chứa lớp đó. Mục tiêu 25 nhóm/lớp trước matching; không phải 25 box, không chứng minh đủ dữ liệu test. Một nhóm có thể thuộc nhiều lớp.

## 4. Không để mất công
- Tự lưu localStorage sau mỗi lần giữ/loại; không đóng Chrome trong lúc thao tác chưa xong, không xóa site data hay mở nhiều tab cùng lúc.
- Sau 30–50 ảnh hoặc 10–15 phút, bấm cả **Xuất CSV** (`field-review.csv`) và **Sao lưu** (`ww688-backup.json`); đổi tên theo ngày/giờ, giữ từng phiên trong thư mục riêng.
- Nếu profile khác hoặc bị mất trạng thái: **Khôi phục** → chọn JSON backup. Chỉ nhập lại ảnh chưa có quyết định; ảnh có quyết định giữ nguyên (không overwrite). Khi cần sửa xung đột hãy thực hiện trực tiếp từng ảnh.
- Cuối ca, xuất lại cả CSV và JSON; báo số đã lọc, số chưa xong, nhóm/lớp tạm, cặp cần xem. Không sửa `screening.csv` gốc hoặc coi CSV export là bản test đã duyệt.

**Cổng kiểm tra sau sàng lọc:** duyệt nhóm/cặp khó/giấy phép, gán nhãn thủ công và gán chéo, phân xử rồi mới khóa manifest. Không đánh dấu Xong thay cô.
