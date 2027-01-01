# Đối chiếu phản biện và điều kiện chuyển sang thí nghiệm – v3

Thiết kế trước thí nghiệm, KHÔNG dùng để nộp hội nghị. Bản gốc đối chiếu [Proposal.md](../Proposal.md) và [protocol.json](../protocol.json) ngày 25/12/2026. Bản cập nhật dùng hai nguồn này, [kiểm chứng Related Work](../Related-work-verification.md) và các bảng kiểm kê cục bộ.

| Phản biện | Bản mới | Bằng chứng còn cần |
|---|---|---|
| R1, R2, R3 thiếu GT cùng budget | III-E, Fig. 1, IV-A | A dùng toàn bộ GT hợp lệ; B–E cùng tập ghép. Kiểm tra hash A theo seed, ID, số bước, negatives, augmentation, cờ thay crop và lịch LR B–E. |
| R3, R1 đóng góp chưa rõ | I, II-C, III-D, IV-A | C−B là chính; C−D và C−E kèm CI. E không hiệu chỉnh bằng lỗi detector nhưng pool chung vẫn cần detector; B−A chỉ mô tả. |
| R2 động lực và khoảng trống | I, II | Minh họa vật thể bị mất chi tiết; thêm tiền lệ RMPE, không tuyên bố ưu tiên khoa học. |
| R2 thiếu so sánh từng lớp | IV-A; WasteWise-v3/metrics.py | Bảng A–E trên cùng GT/DET, 5 lớp, số mẫu, F1, từ chối nhầm; misses/FP và AP50 riêng. |
| R3 tái lập | III, IV, VI; WasteWise-v3/protocol.json, analyze.py | Lưu split, model hash, lệnh, phiên bản và log. Test giả lập và TACO rehearsal không chứng minh hiệu quả classifier. |
| R3 hình mờ | Fig. 1, design.pdf; WasteWise-v3/distribution.py | Sơ đồ vector 5 nhánh tách hai quần thể đánh giá để tránh hiểu nhầm AP50 chỉ dùng crop ghép được. Chờ crop OOF cùng vật thật, histogram train–validation và hình kết quả. |
| R3 bảng I và III | IV-A, Bảng I (kế hoạch đo) | Bảng tách ba mẫu số: vật ghép được, toàn bộ vật liệu có GT và false positive đã duyệt độc lập. Điền bảng kết quả sau khi có đo lường thật. |
| R3 giải thích lọc ảnh | III-A; WasteWise-v3/Field-audit.md, Scenes.md | 861 ứng viên trừ 89 trùng trang nguồn và 84 cùng nhóm còn 688 ảnh, 402 nhóm tạm. Đã có gợi ý AI riêng cho 688 ảnh. Chưa có bằng chứng người sàng lọc đã thấy hoặc dùng gợi ý. Cần xác minh trước khi gọi sàng lọc là độc lập. |
| R3 khoanh GT-Crop ở VII | III-C, IV-A | GT và DET cạnh nhau trên tập ghép; rejection tách riêng. |

## Các điều kiện phải chốt

1. Phê duyệt mapping năm lớp, mixed packaging/lids/foam và loss vùng ignore. Human review các nhóm TACO và hàng chờ pilot/field; chốt quy tắc tác giả và cặp cần xem. Không xác nhận xóa trùng lịch sử khi thiếu manifest cũ.
2. Gán thử mù 30 ảnh, gán chéo 100 ảnh, giữ bản đầu và đo 2M/(S+C), M/S, M/C, IoU và kappa; duyệt mẫu số đề xuất và phân xử. Chưa có điểm đồng thuận. Kiểm tra số nhóm độc lập từng lớp; khóa manifest SHA-256.
3. Cô duyệt E, biên 0.10, image-only, ngân sách seed, C−B ≥ 2 điểm, lower CI > 0 và GT loss ≤ 1 điểm so B. C−D/C−E chỉ là ước lượng khác biệt, không kiểm định tương đương; B−A không phải hiệu ứng thuần tối ưu.
4. Duyệt checkpoint, GPU/detector, ngưỡng/luồng AP, hiệu chỉnh train OOF vs validation; rehearsal end-to-end, provenance. Không xem field prediction trước lock và validation freeze; cần release riêng.
5. Không tự xác nhận thay giảng viên. Chưa có số liệu classifier chính thức; không đưa điểm RIVF hay rehearsal vào abstract/Results.

## Xuất bản nội bộ

IEEEtran conference. Nguồn protocol.tex, sources.tex, draw.py. Dùng Python ReportLab tạo design.pdf, Tectonic để biên dịch protocol.pdf và check.py để kiểm font nhúng, trang, metadata ẩn danh, tài liệu tham khảo và sơ đồ. Nếu có kết quả chính thức mới thêm abstract, bảng lớp/IoU, AP50, FN/FP, CI, kiểm citations, authorship, ethics và disclosure. Không nộp hoặc gửi song song.

### Rà soát dữ liệu ngày 01/01/2027

Mục III-A phân biệt 1.389 bản ghi với 1.388 mã pixel và ghi rõ chênh lệch vùng ignore. Xem [đối chiếu gốc](../Scene-readiness.md) và [37 cặp kiểm tra nền](../scene-background.csv). Ở biên 5%, 26 cặp vẫn đạt ngưỡng, 8 dưới ngưỡng và 3 thiếu điểm. Không suy ra 26 cặp cùng cảnh.

Bản lọc tạm có 34 quyết định, trong đó 24 ảnh chỉ có ignore. CSV và JSON khớp nhưng chưa xác nhận việc tiếp xúc gợi ý AI. Chưa dùng các số này làm thống kê của test. Abstract mô tả protocol, cần cập nhật sau khi có kết quả chính thức.
