# WasteWise — chuẩn bị trước thực nghiệm (25/12/2026)

Đã rà toàn bộ 28 Tasks và 14 Decisions. Thực hiện phần chuẩn bị kỹ thuật, không xác nhận thay cô hoặc người gán nhãn. Chưa có dữ liệu gán độc lập, điểm đồng thuận hay kết quả classifier chính thức.

| Hạng mục | Bằng chứng |
|---|---|
| Bản protocol IEEE v3 | [PDF 4 trang](manuscript-v3/protocol.pdf), [bản đối chiếu reviewer](manuscript-v3/Reviewer-map.md), [kiểm PDF](manuscript-v3/pdf-check.json); 12 nguồn và hình vector 5 nhánh |
| Rà soát 28 Tasks | [READINESS-28.md](READINESS-28.md): 5 chờ duyệt, 3 đang làm, 1 bị chặn, 19 chưa làm; điều kiện nghiệm thu từng việc |
| 14 Decisions | [DECISIONS-REVIEW.md](DECISIONS-REVIEW.md): 5 đã chốt, 9 chờ quyết; khuyến nghị và các policy cần duyệt |
| Related Work | [Related-work-verification.md](Related-work-verification.md): 9 công trình, ghi rõ giới hạn abstract và bản tiền thân Majchrowska; sinh viên vẫn cần đọc tài liệu gốc |
| Scene/TACO | [Scene-readiness.md](Scene-readiness.md), [checker](scene_readiness.py): 1.389 ảnh, 95 nhóm tạm, 284 cạnh phân biệt, 0 cắt nhóm/fold; 1173/1305 trùng pixel nhưng khác ignore, cần người phân xử |
| Gán nhãn mù | [Blind-annotation.md](Blind-annotation.md), [utility](blind_annotation.py): chỉ tiếp nhận hàng đủ điều kiện đã được người duyệt, alias ngẫu nhiên, khóa hash, phân gán chéo 50/50; chưa chạy trên nhãn thật |
| Diễn tập A–E | [smoke_pipeline.py](smoke_pipeline.py): 9 ảnh tổng hợp, 3 OOF + 1 final, 3 seed × 5 nhánh với model mock, 540 prediction / 21 ledger / 11 bảng cho từng validation và synthetic test; kiểm cổng approval và release, không train/inference thật |

## Kiểm tra chạy lại trên Mac

- `python -B -m unittest -q`: 52/52 PASS (bao gồm 6 test annotation mới và 3 test scene mới).
- `python -B smoke_pipeline.py`: PASS, dữ liệu tổng hợp, không phải kết quả nghiên cứu, đầu ra tạm tự xóa.
- `python -B scene_readiness.py`: 284 cạnh ghi nhận, 0 cắt, chưa xác minh scene thật.
- `run-template.json`: approved_by_supervisor, part_a_reviewed, provenance_reviewed, split_locked đều false.

## Việc cần cô và sinh viên

Cô duyệt quy tắc ca khó (gồm Metal lid đang map plastic với 10 box), loss ignore, D/E, số seed, tiêu chí C−B, cách giữ test. Hai người gán pilot 30 ảnh độc lập; sinh viên lọc field thủ công (688 ứng viên, 402 nhóm, chưa duyệt), hoàn tất phần gán và gán chéo 100 ảnh. Thiếu manifest train Windows, cặp gần trùng và trùng pixel cần giải quyết. Khóa nhãn và chọn ngưỡng chỉ trên validation, rồi mới chạy chính thức theo thiết kế đã duyệt; không nộp bài khi chưa có bằng chứng.

Cập nhật sau rà soát · Runner dùng test-index.jsonl trước khi mở test. Sau khi kiểm tra hồ sơ validation và bản duyệt, runner đối chiếu SHA-256, metadata và đủ 5 lớp. Xem [quy trình bàn giao](README.md#withhold-test-labels). Bản AI riêng đã sinh gợi ý cho 688 ảnh. Cần xác minh ai đã xem và xin quyết định của cô về tư cách tập test.
