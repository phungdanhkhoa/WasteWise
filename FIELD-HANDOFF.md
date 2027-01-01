# WasteWise — bàn giao sau khi lọc 688 ảnh

**Việc làm tiếp ngay khi lọc xong:** Không vẽ box và không chạy detector vội. Gửi Dot hai file xuất từ trang lọc để kiểm tra, rồi xin cô xác nhận tập được giữ. Mỗi hàng `keep` chỉ là ảnh ứng viên, chưa phải ảnh test đã khóa.

### 1. Xuất và cất bản gốc (người lọc)

- Trên cùng trang đã lọc (`Review-fast.html` hoặc `Review.html`) và hồ sơ Chrome, kiểm tra **688/688**, không để ảnh quyết định trống. Ấn **Xuất CSV** → `field-review.csv` và **Sao lưu** → `ww688-fast-backup.json` (trang cũ: `ww688-backup.json`). Tải cả hai sau cùng một lượt chỉnh sửa. Lưu cả khi đang lọc dở để phòng mất bộ nhớ trình duyệt; không xóa dữ liệu Chrome. Hai trang lưu tiến độ riêng; chuyển từ trang cũ sang trang nhanh thì xuất JSON ở trang cũ và nhập bản sao vào trang nhanh trước khi lọc tiếp.
- Bản CSV và JSON phải nhất quán. Giữ file nguyên bản, kèm tên người lọc và ngày giờ; lưu phiên bản mới nếu có sửa, không ghi đè. Nếu Chrome tạo tên có (1), kiểm tra đúng lần tải cuối, không chọn theo tên mặc định.
- Cất vào thư mục cục bộ `local/` đã được Git ignore. Người điều phối nhận đúng bản CSV qua kênh riêng; không gửi ảnh hoặc nhãn lên mạng từ trang này. Không mở nguồn dự đoán để quyết định giữ/loại.

### 2. Kiểm tra bàn giao (Dot/người điều phối)

- Đối chiếu 688 ID đúng `screening.csv`; không lặp, không thiếu/thừa; giữ nguyên `group_id, license, source`. Mỗi hàng có keep/drop, lý do, người lọc; keep có lớp hợp lệ trong plastic/glass/metal/paper/cardboard/ignore. JSON backup phải khớp các quyết định CSV. Báo đủ keep + drop + chưa quyết, SHA-256 của cả queue và hai file xuất.
- Từ thư mục WasteWise-v3, chạy `python3 -B field_review_progress.py local/field-review.csv --backup local/ww688-fast-backup.json --require-complete --summary-only`. Với trang cũ thay tên file bằng `ww688-backup.json`. Công cụ đọc đúng nội dung đã băm SHA-256 của ba file. CSV cần đủ 688 dòng, JSON chỉ chứa các ảnh đã quyết định. Mỗi ID phải khớp chính xác quyết định, lý do, lớp và tên người lọc. Thứ tự dòng có thể khác.
- Kiểm `paired_export_complete` trước khi bàn giao. Mã thoát 1 báo dữ liệu thiếu hoặc lệch, 2 báo lỗi đọc hoặc định dạng. Xuất lại hai file từ cùng tab nếu lệch, giữ nguyên bản cũ. Khi đang làm dở, bỏ `--require-complete` để kiểm phần đã lưu. Bỏ `--summary-only` chỉ khi cần xem lỗi cục bộ. Hai file giống nhau chưa xác minh người thực hiện, độ đúng của nhãn hay quyền khóa test.
- Thống kê số ảnh giữ, số ảnh chỉ ignore, số nhóm **duy nhất** có từng lớp trong 5 lớp (mục tiêu ≥25 nhóm/lớp, ảnh nhiều lớp được tính ở từng lớp; không cộng năm số thành tổng ảnh). Chỉ tính từ lớp người lọc đã thấy, không từ mã ảnh hoặc từ khóa tìm kiếm. Nếu chưa đủ, báo cô; không bổ sung bằng lựa chọn dựa trên model.
- Xem các cặp được cảnh báo trong [Field-audit.md](Field-audit.md), nhất là cặp TACO dHash=6, cặp field khác nhóm dHash=5, các liên kết tác giả với pilot và thiếu manifest train Windows. Ghi ledger riêng: ID/cặp, same/different/uncertain, lý do, người xem, ngày, quyết định nhóm/loại/giữ. Nếu chỉnh nhóm/loại thêm, lưu queue phiên bản mới, kiểm lại lớp và xác nhận lại với cô. Cờ hash/tác giả không tự động chứng minh trùng.
- Nếu queue còn trống, backup lệch, nguồn còn tranh chấp hoặc thiếu lớp, không tuyên bố tập field đã đạt. Task lọc có thể báo đủ quyết định và chuyển Chờ duyệt sau khi nộp bằng chứng; không đánh dấu Xong thay cô, không coi kiểm tra nguồn là xong hết.

### 3. Bằng chứng cần đưa lên GitHub / Notion

| Chỗ lưu | Nội dung |
|---|---|
| Mac, khu vực riêng của người điều phối (không Git) | CSV 688 hàng + JSON backup + ledger đối chiếu; SHA-256; lịch sử phiên bản. Người có quyền mới nhận bản chi tiết. |
| [Nhánh review riêng](https://github.com/phungdanhkhoa/WasteWise/tree/review/proposal-v3-20261225) | Bản hướng dẫn này và báo cáo tổng hợp không định danh ảnh: tổng keep/drop/ignore-only, nhóm theo lớp và phạm vi kiểm, hash đầu vào, vấn đề còn chờ, ngày. Kiểm `git diff --cached --name-only` trước push; không push thẳng main, không push CSV lớp/nguồn hoặc nhãn, backup, alias key, ảnh, đường dẫn local. |
| Notion WasteWise, task “Lọc nhanh 688 ảnh field” | Biểu đồ tải trực tiếp vào Bằng chứng, số liệu tổng hợp và trạng thái thực tế (Đang làm/Chờ duyệt). Đính kèm bản chi tiết chỉ qua nơi cô/người điều phối thực sự được phép truy cập; không dán nhãn từng ảnh vào task chung. Cô duyệt quyết định và quy tắc nhóm; không tự nhận đã được duyệt. |

### 4. Sau đó mới chia việc gán nhãn

Cô chốt project Roboflow private, mapping; hai người gán 30 ảnh pilot độc lập và sửa quy tắc sau đo đồng thuận. Sau khi cô duyệt nguồn và nhóm của ảnh field, chia 200 ảnh đủ điều kiện cho cô và số còn lại cho sinh viên; dùng [Blind-annotation.md](Blind-annotation.md) để tạo alias/roster, không chuyển lớp lọc cho người gán. Lấy chéo 50 ảnh mỗi người theo seed chốt trước, lưu COCO lần đầu, tính agreement, cô phân xử và khóa. Không mở nhãn test để chỉnh ngưỡng hay chạy thí nghiệm trước release. Nếu giữ dưới 200 hoặc không đủ 50 ảnh cho mỗi lượt gán chéo, báo cô và chỉnh kế hoạch, không bù bằng ảnh chưa duyệt.

**Trạng thái hiện tại:** hướng dẫn và kiểm tra cấu trúc có sẵn; chưa đọc ảnh field, chưa kiểm file quyết định thật của người lọc, không tạo kết quả hoặc phê duyệt thay người.
