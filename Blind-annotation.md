# Gán chéo bằng mã ảnh ẩn · công cụ dự thảo

Công cụ này **chưa được cô duyệt**. Đây là một đường dẫn thay thế riêng cho cross_draw.py hiện tại, không thay đổi proposal, không tự gán nhãn, không tự lọc ảnh và không tạo trạng thái duyệt. Các kiểm thử dùng dữ liệu giả. Chờ kết quả lọc thực, giải quyết chồng lấp nguồn/nhóm và phê duyệt trước khi áp dụng.

## 1. Khóa nguồn đủ điều kiện

Người điều phối thu thập:

- local/field-review.csv: bản xuất đầy đủ từ Review-fast.html hoặc Review.html do người lọc điền, giữ nguyên quyết định keep/drop và mã nhóm sau rà soát. Queue chính thức là screening.csv.
- local/first-assignment.csv: các ảnh được chọn từ các hàng keep, với cột file,width,height,sha256,first_role,group_id. Nếu ảnh nằm trong thư mục con của thư mục nguồn, thêm cột relative_path. Dùng file gốc wc_...jpg; first_role là student hoặc supervisor. Cần ít nhất 50 ảnh mỗi người.
- local/blind-approval.json: do người điều phối lưu sau khi cô xác nhận chính xác queue, bản lọc, danh sách phân công và nguồn. Các khóa bắt buộc gồm approved_by_supervisor (boolean true), approval_reference (tham chiếu xác nhận thật), screening_sha256, review_sha256, assignment_sha256. Ba hash lần lượt từ screening.csv, field-review.csv, first-assignment.csv. Chỉ là bản ghi người dùng cung cấp, không phải chữ ký số hoặc bằng chứng tự động về phê duyệt. Không lập bản này nếu chưa có xác nhận.

Công cụ từ chối nguồn chưa được lọc hết, người lọc hoặc lý do trống, ảnh không nằm trong queue, ảnh bị drop, mã nhóm không khớp, hash phê duyệt cũ và danh sách không đủ người/ảnh. Chính sách nhóm hoặc nguồn thay đổi phải cập nhật queue chính thức và xác nhận lại trước khi chạy.

```sh
python -B blind_annotation.py prepare local/field-review.csv local/first-assignment.csv local/blind-approval.json local/opaque-first
```

Mỗi ảnh được gán một tên ngẫu nhiên riêng. Danh sách được sắp theo mã ngẫu nhiên để ẩn thứ tự nguồn. Giữ nguyên tên và vị trí các CSV theo vai trò trong thư mục của từng lượt. Thư mục private chứa khóa đối chiếu, hash và tham chiếu phê duyệt. **Chỉ người điều phối giữ private/; không gửi cả thư mục đầu ra, không đưa lên GitHub, không cung cấp file khóa/vị trí/tên ảnh nguồn, CSV lọc có lớp, nhãn cũ hoặc gợi ý AI cho người gán.** Giữ khóa cố định cho hai lần gán, không tạo lại khi có kết quả không thuận lợi.

```sh
python -B blind_annotation.py package local/opaque-first/private local/opaque-first/student.csv SOURCE_ROOT local/student-first-images
python -B blind_annotation.py package local/opaque-first/private local/opaque-first/supervisor.csv SOURCE_ROOT local/supervisor-first-images
```

SOURCE_ROOT là thư mục chứa tệp ghi trong first-assignment.csv. Mỗi gói chỉ chứa bản sao ảnh nguyên byte, đúng SHA-256; không chuyển nhãn. Alias chỉ che tên tệp, **không** xóa metadata EXIF/tác giả hoặc watermark và không bảo đảm độc lập hành vi. Không tra ảnh gốc hoặc thuộc tính nguồn khi gán. Tắt gợi ý AI, resize và augmentation. Nếu có yêu cầu xóa metadata hoặc xoay ảnh, chốt chính sách/hàm hash mới với cô trước khi khóa và áp dụng như nhau cho hai lượt. Không tải các ảnh lên dịch vụ mới mà chưa xác nhận quyền.

## 2. Gán chéo khi đã có bản đầu thật

Người điều phối xuất COCO lần đầu, với các tên alias, lưu riêng không chỉnh sửa. Ghi local/complete.csv gồm alias,status cho toàn bộ danh sách first assignment. Chỉ điền complete khi người gán đã xác nhận thật sự xem và hoàn tất, kể cả ảnh không box. Các hàng chưa xong là pending. COCO chứa ảnh không tự chứng minh ảnh đã được xem; công cụ chỉ kiểm tra ID và kích thước tương ứng.

Chốt seed trước khi nhìn kết quả, ghi cùng biên bản; 17 chỉ là ví dụ.

```sh
python -B blind_annotation.py draw local/opaque-first/private local/complete.csv local/first-original-alias.json local/opaque-cross --seed 17
python -B blind_annotation.py package local/opaque-first/private local/opaque-cross/student.csv SOURCE_ROOT local/student-cross-images --cross
python -B blind_annotation.py package local/opaque-first/private local/opaque-cross/supervisor.csv SOURCE_ROOT local/supervisor-cross-images --cross
```

Công cụ lấy 50 ảnh complete của mỗi người rồi phân công người kia. draw.json lưu SHA-256 của khóa, danh sách complete, COCO đầu và cross.csv. Biên bản và bản xuất đầu chỉ dành cho điều phối, không cung cấp cho người gán chéo. Nếu phải đổi seed, ghi lý do trước khi xem nhãn. Giữ project gán chéo trắng; không nhập nhãn lần đầu.

## 3. Phục hồi tên cho agreement.py

Sau khi có cả hai bản xuất độc lập, điều phối viên giữ nguyên COCO gốc và tạo bản khôi phục tên.

```sh
python -B blind_annotation.py restore local/opaque-first/private local/first-original-alias.json local/opaque-cross/private/draw.json local/first-restored.json
python -B blind_annotation.py restore local/opaque-first/private local/cross-original-alias.json local/opaque-cross/private/aliases.csv local/cross-restored.json
python -B agreement.py cross local/opaque-cross/private/cross.csv local/first-restored.json local/cross-restored.json local/cross-first
```

Lệnh đầu đối chiếu SHA-256 của COCO đầu với draw.json, kể cả khi chỉ xuất những ảnh đã hoàn tất. Lệnh sau kiểm tra danh sách 100 ảnh đã rút. Các hash giúp phát hiện sửa nhầm nếu biên bản được giữ nguyên. Với bản xuất riêng cho từng người, cần hợp nhất trước khi rút mẫu. Chỉ tính trên bản gán đầu trước phân xử. Công cụ phục hồi không sửa COCO gốc; từ chối tên lạ, ID lặp, thiếu ảnh hoặc kích thước thay đổi. Báo match-rate hai chiều, IoU, kappa trên box đã ghép và các box một người bỏ sót như Agreement.md. Không tuyên bố kết quả thật cho đến khi hai người gán độc lập và cô phân xử. Không sinh test-release tự động.

## Kiểm thử

```sh
python -B -m unittest -v test_blind_annotation
```
