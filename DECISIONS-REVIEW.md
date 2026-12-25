# WasteWise | Những quyết định cô cần xem trước khi chạy thí nghiệm

**Decisions là sổ quyết định:** nhóm chọn cách nào, vì sao, và ai có quyền chốt. **Tasks là bảng việc:** ai thực hiện lựa chọn đó, sản phẩm cần giao là gì. Ví dụ: “Dùng 5 seed hay ít hơn?” nằm ở Decisions; “chạy đúng các seed đã duyệt và lưu log” mới là Task. Các dòng dưới đây là ghi chú đọc kèm 14 mục hiện có trong Notion, **không đổi trạng thái, ngày hay người duyệt**. Chưa có kết quả thí nghiệm chính thức.

## 5 dòng Notion đã chốt: giữ quyết định, ghi rõ giới hạn

| Dòng Decisions | Ghi chú ngắn cho Notion |
|---|---|
| Số lớp vật liệu | Năm lớp là nhựa, thủy tinh, kim loại, giấy, bìa carton. Rác thực phẩm vào `ignore` (không chấm như vật liệu); `background` là đầu ra từ chối, không phải lớp vật liệu thứ sáu. Các ca ranh giới vẫn cần quy tắc. |
| Train lại mô hình | Chạy lại trên phân chia dữ liệu đã duyệt, không tái sử dụng trọng số WasteWise triển khai cũ. Quyết định “train lại” không phải phép chạy ngay: còn phải duyệt thiết kế, nhãn và các cổng dữ liệu. |
| Nguồn test set | Dùng nguồn Wikimedia. Sau vòng đối chiếu ban đầu còn 688 **ảnh ứng viên**, 402 nhóm tạm; đây chưa phải 688 ảnh test có nhãn. Sàng lọc bằng người, không dùng dự đoán mô hình. |
| Người gán nhãn thứ hai | Cô là người gán thứ hai. Hai người gán độc lập trước khi so sánh; lưu bản đầu, sau đó mới phân xử. Chưa có điểm đồng thuận để báo cáo. |
| Hội nghị ưu tiên | AITI trước, IEEE SMC dự phòng. Đây là thứ tự ưu tiên, không phải đã chọn nộp hoặc đã nộp. |

## 9 dòng Notion chờ quyết: đề nghị cho cô cân nhắc

| Dòng Decisions | Đề nghị và lý do |
|---|---|
| Validation set | Khoảng 200 ảnh từ pilot 400, gồm 30 ảnh gán thử sau phân xử và khoảng 170 ảnh khác qua QC. Không buộc đủ con số bằng ảnh nghi trùng. Tách nhóm khỏi field, ghi ID/nhóm và lý do loại; chỉ dùng validation để chốt ngưỡng vận hành. `0.04` hiện chỉ là ứng viên; giữ luồng điểm thấp riêng khi tính AP50. |
| Ngưỡng kết luận C−B | C và B dùng cùng đối tượng đã được detector ghép, khác ở việc C có thể thay crop chuẩn bằng crop phát hiện thật. Đề xuất chỉ gọi **đạt** khi cùng thỏa ba điều: macro-F1 năm lớp trên crop detector cao hơn ≥2 điểm phần trăm; cận dưới khoảng tin cậy 95% của chênh lệch >0; accuracy trên crop chuẩn không giảm quá 1 điểm so với B. Đây là ngưỡng thực tiễn cần cô xác nhận, không phải kết quả. |
| Thêm nhánh E | Nên giữ đối chứng nhiễu ngẫu nhiên: rút độc lập bốn thành phần từ Uniform[−0,10; +0,10] (hai độ dời tâm chuẩn hóa, hai log tỉ lệ kích thước), trước padding. Không cần sai số detector để **sinh nhiễu E**, nhưng B–E vẫn phải dùng detector ngoài fold để tạo **cùng tập đối tượng ghép được**. Không hứa thực hiện E hoàn toàn không cần detector. |
| Bỏ 637 đặc trưng thủ công | Đề xuất cả năm nhánh chỉ dùng ảnh, cùng ConvNeXt-Tiny khởi tạo ImageNet1K V1. B–E khởi đầu từ cùng checkpoint A trong từng seed. Nhờ vậy so sánh các loại crop, không lẫn thay đổi đặc trưng. Không suy ra mô hình mới hơn hệ cũ. |
| Số seed và ngân sách GPU | Đề xuất 17, 42, 73, 101, 137: 5 lần A × 1.500 bước, 20 lượt B–E × 600 bước, tổng 19.500 bước classifier; detector riêng: 3 lượt ngoài fold + 1 lượt cuối. Đo thử trên dữ liệu phát triển, ghi loại GPU, tốc độ, giờ máy được phép và quy tắc giảm seed **trước khi xem điểm**. Các khoảng ước tính cũ không phải giờ GPU đã đo. |
| Quy tắc cho các ca khó | Hai người gán 30 ảnh độc lập; sau đó cô duyệt ví dụ bao bì nhiều vật liệu, xốp, nắp, quy tắc vẽ phần thấy được và khi nào dùng `ignore`. Ví dụ cần kiểm: `mapping.csv` hiện ghi **Metal lid → plastic**, 10 box khả dụng. Không tự động đổi cả 10; đối chiếu đối tượng gốc, lập phiên bản mapping và đếm lại trước khi train. |
| Công cụ gán nhãn | Nếu chọn Roboflow: xác minh dự án private, quyền xem phù hợp, không cho dùng dữ liệu để huấn luyện, tắt gợi ý AI, không augmentation/resize. Dùng hai không gian độc lập và ảnh có mã mù; kiểm tra chiều ảnh khi xuất, lưu bản đầu cùng xác nhận ảnh rỗng đã được xem. Nếu không xác minh được quyền riêng tư thì chưa upload. |
| Cách báo cáo C−D và C−E | Báo chênh lệch theo điểm phần trăm, khoảng tin cậy ghép theo nhóm cảnh và độ biến thiên theo seed. “Chưa phân biệt được” không có nghĩa “tương đương”. B−A chỉ mô tả vì vừa thêm bước train vừa đổi tập đối tượng. |
| Nộp AITI hay IEEE SMC | Giữ AITI là lựa chọn đầu nếu kịp dữ liệu đã duyệt, kết quả kiểm được và đủ điều kiện nộp; nếu chưa kịp, cân nhắc SMC. Tới bước nộp mới chốt một nơi sau khi kiểm CFP chính thức, hạn, chi phí và người trình bày. Không nộp cùng bản thảo cho hai nơi đang xét. |

## Ba cụm chính sách cần cô ghi lựa chọn cụ thể

1. **Ignore lúc huấn luyện.** Hiện bộ xuất YOLO bỏ box ignore; các vùng đó vẫn có thể bị coi là nền trong hàm mất mát. Hai lựa chọn: giữ cách đơn giản này và nêu hạn chế, hoặc triển khai mặt nạ loại vùng khỏi loss rồi thêm kiểm thử trước khi train. Không gọi cách thứ nhất là “masked loss”. Ở classifier, vùng chọn làm mẫu nền phải tránh cả box vật liệu lẫn ignore.
2. **Độc lập dữ liệu và giữ kín test.** Đề nghị cách ly các cảnh nghi trùng cho đến khi người xem quyết; trùng tên tác giả chỉ là cờ, chưa chứng minh cùng cảnh. TACO ID 1173/1305 có chung hash pixel nhưng nhãn không trùng: so nhãn gốc, chọn một bản chuẩn, giữ lịch sử hai ID, đếm lại nhóm/fold rồi mới khóa. Không có manifest train Windows đầy đủ để tuyên bố sạch rò rỉ tuyệt đối. Đề nghị cô chỉ định người giữ nhãn test: trước khi khóa chỉ giao chỉ mục nhóm/split và dấu kiểm toàn vẹn; chỉ mở nhãn test sau phân xử, khóa validation và duyệt mở. Bộ kiểm hiện đọc nhãn test ngay tại bước đầu: hash bảo vệ toàn vẹn, **không chứng minh mù**. Phải sửa/kiểm thử đường đọc này hoặc mô tả cơ chế giữ kín theo quy trình đã duyệt.
3. **Gán chéo và mẫu số đồng thuận.** Sau 30 ảnh pilot, chọn trước seed và rút **100 ảnh field đã gán xong**, mỗi người gán lại 50 ảnh của người kia trên ảnh trắng có mã mù. Không xem nhãn lần đầu; khóa bản xuất trước phân xử. Ghép box một-một không dựa vào nhãn, IoU ≥0,50, tính cả ignore. Nếu M là số cặp ghép, S và C là số box của sinh viên và cô: báo 2M/(S+C), M/S, M/C và box không ghép từng bên. IoU trung bình và Cohen’s kappa **chỉ trên M cặp**, kèm ma trận lớp: kappa không đo vật thể bị bỏ sót. Ghi “không xác định” khi thiếu mẫu số. Không nhập điểm giả thay nhãn người thật.

**Cách đọc khoảng tin cậy:** lấy lại mẫu 10.000 lần theo **nhóm**, giữ cặp giữa các nhánh, rồi lấy trung bình chênh lệch qua các seed đã chạy. Khoảng này có điều kiện trên các seed ấy; không thay thế báo cáo từng seed. Nếu có lượt lấy mẫu thiếu một trong năm lớp, mã hiện không phát khoảng chính cho macro-F1 đủ năm lớp; khoảng phụ (nếu có) chỉ để chẩn đoán. Không tuyên bố đạt tiêu chí chính khi thiếu khoảng hợp lệ.

**Bằng chứng để đối chiếu:** [Proposal](Proposal.md) · [Cấu hình đề xuất](protocol.json) · [Mapping](mapping.csv) · [Kiểm tra nhóm cảnh và bản trùng](Scene-readiness.md) · [Rà nguồn field](Field-audit.md) · [Quy trình gán chéo và mẫu số](Agreement.md) · [Cách tính khoảng](metrics.py) · [Giới hạn runner hiện tại](PIPELINE-STATUS.md).
