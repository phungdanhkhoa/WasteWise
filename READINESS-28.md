# WasteWise — kế hoạch thực hiện 28 Tasks

**Ảnh chụp trạng thái ngày 25/12/2026:** 5 Chờ duyệt, 3 Đang làm, 1 Bị chặn, 19 Chưa làm. Đối chiếu danh sách Notion đã xác nhận. Đây là checklist thực thi, không thay đổi trạng thái Notion. Sinh viên chỉ chuyển tối đa sang Chờ duyệt; cô mới đánh dấu Xong. Không tự suy diễn cô đã phê duyệt, đã nhận bài hay đã gán nhãn.

## 1. Làm ngay: chuẩn bị và kiểm tra (9)

| # | Task | Trạng thái gốc | Bằng chứng / việc còn lại |
|---:|---|---|---|
| 1 | Xác nhận tập field đã từng dùng để chọn ngưỡng chưa | Chờ duyệt | Giữ nguồn log 120 ảnh TACO và bằng chứng khác 861 ứng viên Wikimedia; không kết luận không trùng khi thiếu danh sách 120 ID và lịch sử train Windows. |
| 2 | Nộp proposal bản 3 | Chờ duyệt | Proposal.md/PDF, bản IEEE protocol-v3, bản đối chiếu phản biện; kiểm bản đúng phiên bản, chờ cô duyệt. |
| 3 | Chạy thử 3 fold YOLO trên TACO | Chờ duyệt | trial-grouped.json: diễn tập 3 fold, 56/213 GT match; không phải classifier hoặc số liệu chính thức. |
| 4 | Đối chiếu bảng ca khó với mapping.csv | Chờ duyệt | Đối chiếu bản mapping hiện hành; foam, lids, mixed packaging, ignore cần quyết định của cô. |
| 5 | Gửi mapping.csv, protocol.json, metrics.py, analyze.py | Chờ duyệt | Chuẩn bị phiên bản và hash; không suy diễn việc cô đã nhận hoặc duyệt. |
| 6 | Đọc và bổ sung Related Work | Đang làm | Related-work.md và bản IEEE v3; kiểm nguồn, đưa RMPE vào so sánh, không tuyên bố mới đầu tiên. |
| 7 | Lọc nhanh 688 ảnh field | Đang làm | Review.html + screening.csv; quy trình xem tay và ghi lý do, không dùng model để lọc. |
| 8 | Chia lại TACO theo cảnh đã xác minh, 5 lớp | Đang làm | scene-links.csv, taco-candidate.csv, fold-counts.csv; cập nhật quyết định người review rồi sinh fold, không gọi candidate là locked split. |
| 9 | Kiểm tra trùng field với TACO, pilot và train cũ | Bị chặn | Field-audit.md; giữ cặp gần trùng, liên kết nguồn/tác giả và manifest train cũ là các blocker, không tuyên bố độc lập hoàn toàn. |

## 2. Cần người gán nhãn, cô duyệt và khóa dữ liệu (13)

| # | Task | Trạng thái gốc | Điều kiện nghiệm thu |
|---:|---|---|---|
| 10 | Tạo workspace và project Roboflow (Cô) | Chưa làm | Cô tạo project private, không chia sẻ dữ liệu, 5 material + ignore; không nhầm Background thành nhãn vật liệu. |
| 11 | Họp chốt quy tắc gán nhãn | Chưa làm | Biên bản có visible extent, occlusion, ignore, ca khó, quyết định xử lý disagreement. |
| 12 | Duyệt bảng ca khó (Cô) | Chưa làm | Cô giải quyết các quyết định mapping; lưu phiên bản/biên bản. |
| 13 | Gán thử 30 ảnh pilot (Cả hai) | Chưa làm | Hai người độc lập, đúng 30 ảnh calibration-roster.csv; hai COCO export, thời gian chủ động. |
| 14 | Tính độ đồng thuận | Chưa làm | Chạy agreement.py trên nhãn độc lập, lưu first-pass report; báo 2M/(S+C), M/S, M/C, IoU và kappa; lặp cho cross labels. |
| 15 | Quyết các ca bất đồng (Cô) | Chưa làm | Cô phân xử sau số first-pass; không ghi đè bằng chứng gốc. |
| 16 | Gán khoảng 170 ảnh pilot làm validation | Chưa làm | Sinh viên gán thủ công, giữ nhóm/nguồn tách khỏi field; số lượng và class support sau QC. |
| 17 | Gán 200 ảnh test (Cô) | Chưa làm | Cô gán thủ công 200 ảnh đủ điều kiện; không gán tự động hoặc nhận công thay. |
| 18 | Gán phần ảnh test còn lại | Chưa làm | Sinh viên xử lý ảnh đủ điều kiện sau lọc; lưu export/assignment rõ người. |
| 19 | Gán chéo mỗi người 50 ảnh | Chưa làm | cross_draw.py chọn 50 ảnh từ mỗi người và trao chéo mù; 100 ảnh có first-pass COCO trước phân xử. |
| 20 | Xuất nhãn và khóa test set | Chưa làm | Đồng thuận, phân xử hoàn thành; custodian giữ nhãn; manifest/index và SHA-256 được phê duyệt. |
| 21 | Duyệt thiết kế thí nghiệm (Cô) | Chưa làm | Cô duyệt E/biên jitter, seed, rule C−B, mapping/loss ignore, detector, nguồn và cách giữ test. |
| 22 | Chọn hướng AITI hay IEEE SMC (Cô) | Chưa làm | Cô chốt venue và lịch sau khi cân nhắc tiến độ; chỉ một nơi theo điều kiện, không nộp song song. |

Chuỗi bắt buộc: project private → quy tắc → pilot 30 độc lập → đồng thuận/phân xử và cập nhật quy tắc → phần nhãn còn lại → gán chéo 50/50 → đồng thuận/phân xử cuối → khóa. Chốt thiết kế/cách giữ test trước official train; chọn venue sau khi có cơ sở nếu chưa đủ.

## 3. Chỉ làm sau các cổng trên (6)

| # | Task | Trạng thái gốc | Điều kiện nghiệm thu |
|---:|---|---|---|
| 23 | Train YOLO và tạo crop ngoài fold | Chưa làm | Sau phê duyệt: 3 detector theo fold và 1 final fit; OOF đúng held-out; kiểm hash, train-vs-validation shift; đóng băng ngưỡng trên validation. |
| 24 | Train A, B, C, D, E đủ seed | Chưa làm | Khởi A toàn GT, B–E cùng pool/cùng checkpoint/schedule; validation trước test, đủ seed cô duyệt; không field prediction trước release. |
| 25 | Xem kết quả và xác nhận nơi nộp (Cô) | Chưa làm | Sau test release: dữ liệu, AP50, misses, C−B/CI, GT loss và support đủ rõ; cô xác nhận venue. |
| 26 | Nộp bản thảo đầy đủ cho cô | Chưa làm | Bản thật, abstract và Results dựa trên artifact từ run; cô xem/duyệt, chưa mặc định đã nhận. |
| 27 | Nộp abstract AITI | Chưa làm | Chỉ nếu AITI được chọn, tác giả duyệt nội dung/hạn, có quyền nộp. |
| 28 | Nộp bài đầy đủ AITI | Chưa làm | Chỉ khi tác giả và cô duyệt mọi yêu cầu; kiểm deadline/giấy phép/AI disclosure/chống gửi song song. Nếu chọn SMC, người phụ trách thay hai task AITI. |

## Cần xử lý trước khi mở test annotations

Runner hiện đọc và hash toàn bộ `test.jsonl` trong `locked.py` ngay từ các bước trước validation release; chưa mở ảnh test nhưng không thể cam kết chưa truy cập nhãn. Đề xuất nhỏ nhất cho chế độ giữ nhãn nghiêm ngặt:

1. Thêm `test-index.jsonl` chỉ giữ thông tin danh tính image_id, đường dẫn, provenance/origin/group, size, hash pixel/raw, split/policy; schema chính xác, cấm `objects` hoặc trường nhãn.
2. Approval khóa index và SHA-256 của `test.jsonl` do người giữ test xác nhận. Các bước trước release chỉ đọc train/validation/index; không dò/hash nội dung test.jsonl. Không kiểm lớp test bằng cách mở nhãn trước release; cần xác nhận support từ custodian. `jobs` vẫn lấy ID từ index.
3. Bước test kiểm tra freeze validation đủ mọi seed và release đúng digest trước khi mở nhãn; lúc release mới kiểm SHA-256 annotation, so đối chiếu toàn bộ metadata với index, rồi validate GT và class support. Không gọi classifier hoặc detector field trước các kiểm tra.
4. Kiểm thử giả lập: cấm mở test.jsonl trước release cho verify/detectors/quality/fit/validation; từ chối index chứa nhãn, release thiếu/sai hash, lệch metadata và schema; đường chạy đúng vẫn hoạt động.
5. Cân nhắc `freeze.json` khóa toàn bộ hash model A–E, schedule/models.json và metrics từ validation trước test prediction đầu tiên. Custodian quản lý vật lý file nhãn; chỉ kiểm tra logic không bảo vệ nhãn nếu mọi người vẫn được đọc file.

**Không đánh dấu Xong cho cô, không giả lập dữ liệu thật, không tự nộp bài.**
