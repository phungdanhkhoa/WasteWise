# WasteWise — Phương án giảm công lọc 688 ảnh field

**Tài liệu đề nghị cô xem, chưa duyệt.** 688 là số ảnh ứng viên sau lần đối chiếu nguồn đầu, chưa phải test set sạch hoặc đã gán nhãn. [Proposal v3](Proposal.md) hiện yêu cầu dùng người sàng lọc, không dùng mô hình trên ứng viên field. Lọc là xem ảnh và quyết đủ điều kiện / loại / xem lại; chưa phải công việc vẽ box và chọn lớp.

|Phương án|Làm gì|Đánh đổi và điều kiện|
|---|---|---|
|A. Giữ thiết kế hiện tại|Người xem ảnh, đánh dấu đủ điều kiện / loại / xem lại, lý do và mã nhóm. Chia hàng chờ theo nhóm, dùng gallery, phím tắt.|Dễ bảo vệ tính độc lập của test nhất. Mệt khi xem nhiều ảnh; cho nghỉ theo đợt và kiểm tra chéo ảnh nghi. **Khuyến nghị.**|
|B. Hỗ trợ hành chính, không dự đoán ảnh|Dùng SHA file/pixel, dHash và metadata để hiện cặp có thể trùng, nguồn nghi liên quan, thiếu trường; kiểm người đã lọc, phân công, nhắc hàng chưa xong. Người xem quyết mọi trường hợp nội dung và trùng gần.|Giảm thao tác quản lý mà giữ thiết kế không-model. Không dùng kết quả hash hoặc tác giả như bằng chứng tuyệt đối của cùng cảnh. Không tự loại ảnh vì khó nhận dạng.|
|C. Thử AI trên dữ liệu phát triển|Thử trợ lý gợi ý, đo độ chính xác và thời gian riêng trên tập dev/pilot đã tách nhóm khỏi field; giữ 30 ảnh gán thử và 100 ảnh gán chéo theo quy trình độc lập.|Có thể cải thiện công cụ cho lần nghiên cứu sau. Không áp tự động vào 688 ảnh, không dùng nhãn gợi ý thay nhãn người thật.|
|D. Kiến nghị thay đổi thiết kế để AI hỗ trợ field|Chỉ sau khi cô duyệt văn bản: định trước tiêu chí và AI độc lập với các mô hình đang được đánh giá; cố định phiên bản, prompt, quy tắc; giữ nguyên danh sách đầu vào; mọi ảnh được người kiểm, quyết lần đầu không xem gợi ý; dùng gợi ý như cờ rà lại sau đó; lưu riêng output AI, quyết định người, các trường hợp bất đồng và lý do.|Có thể tạo thiên lệch chọn ảnh hoặc thiên lệch đồng thuận, nhất là ảnh khó, lớp hiếm và vật không rõ. Không dùng detector/classifier của nghiên cứu (hoặc biến thể liên quan) để quyết giữ/loại, không tự loại ảnh bằng AI. Nếu áp dụng, báo rõ phương pháp tuyển chọn đã đổi, coi kết quả theo thiết kế mới; tốt hơn là giữ một holdout độc lập hoàn toàn không dùng AI. Cô phải duyệt quy trình và quyền xử lý ảnh trước khi chạy. Không gọi đây là test được lọc thủ công độc lập như protocol cũ.|

## Ước tính công lọc, không phải giờ đã đo

688 ảnh × thời gian thực sự xem và ghi quyết định / 3.600. Nếu một ảnh có một người lọc và chia khối lượng đều cho hai người, thời gian lịch lý tưởng là một nửa (chia theo nhóm, không tách cảnh giữa hai người). Nếu cả hai cùng lọc độc lập mọi ảnh, tổng công gấp đôi, thời gian lịch mỗi người bằng công một lượt.

|Giây/ảnh|Công 688 ảnh (giờ-người)|Hai người chia đều, một lượt|Hai người xem độc lập cả 688|
|---:|---:|---:|---:|
|10|1,91 h|57 phút|3,82 giờ-người / 1h55 mỗi người|
|20|3,82 h|1h55|7,64 giờ-người / 3h49 mỗi người|
|30|5,73 h|2h52|11,47 giờ-người / 5h44 mỗi người|
|60|11,47 h|5h44|22,93 giờ-người / 11h28 mỗi người|

Lấy thử một lô 30–50 ảnh bằng người, đo thời gian xem thật rồi nhân lên; lưu kết quả và không chọn lại ảnh vì khó. Cộng thêm thời gian phân xử các ảnh nghi, kiểm nguồn, gán box, QC và gán chéo. Ví dụ nếu 69 ảnh nghi cần thêm 30 giây xem lần hai, riêng lượt bổ sung ≈35 phút-người, chưa gồm họp. Phần cô gán 200 ảnh, sinh viên gán ảnh còn lại và mỗi người gán chéo 50 ảnh là các việc **sau** sàng lọc; không đánh dấu hoàn tất từ bảng tính này.

## Ghi chú ngắn để đưa vào Decisions/Tasks

> Đề nghị giữ lọc field bằng người; dùng công cụ metadata, hash và giao diện để giảm khối lượng rà soát và chia công. 688 ảnh là ứng viên, không tự động loại theo nhãn/dự đoán. Chạy thử công cụ AI trên dev tách biệt nếu cần. Mọi việc dùng AI để sàng lọc hoặc gợi ý nhãn trên field cần cô phê duyệt sửa protocol và cách bảo vệ test trước khi thực hiện. Chưa chạy AI trên field, chưa có ước tính thời gian đo thật.

Nguồn đối chiếu: [Proposal](Proposal.md), [Field-audit](Field-audit.md), [Readiness](READINESS-28.md), [Agreement](Agreement.md).
