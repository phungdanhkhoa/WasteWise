# WasteWise · Đối chiếu nguồn trước khi lọc field

25/12/2026 · Chưa khóa test. Kiểm tra này dùng metadata và hash có sẵn. Chưa chạy mô hình trên ảnh field. Danh sách 688 ảnh và bộ gán thử 30 ảnh vẫn giữ nguyên.

## Việc cần cô quyết

**Có tiếp tục dùng tác giả làm khóa nhóm chung cho pilot và field không?** Mã tạo manifest gốc dùng cả tác giả, nguồn và quan hệ gần trùng. Nếu áp dụng cùng quy tắc giữa hai tập, có thêm các liên kết cần xử lý. Tên tác giả giống nhau có thể đại diện cho nhiều cảnh, thậm chí nhiều người. Chưa có căn cứ để loại ảnh chỉ từ tên.

|Phạm vi|Kết quả|Cách dùng|
|---|---|---|
|861 ảnh field ban đầu|89 trùng trang nguồn với pilot và 84 ảnh cùng nhóm đã cách ly|Giữ [173 ảnh cách ly](excluded.csv) ngoài hàng chờ.|
|688 ảnh còn lại so với 400 pilot|Không có cặp trùng SHA file, SHA pixel hoặc dHash ≤6. Có 295 cặp cùng tên tác giả chuẩn hóa, liên quan đến 84 ảnh field thuộc 21 nhóm và 48 ảnh pilot.|[Danh sách cần xem](source-review.csv). 84 ảnh này thuộc 688 ảnh còn lại, khác 84 ảnh đã cách ly.|
|30 ảnh gán thử|Một ảnh cùng tên tác giả với 3 ảnh field thuộc một nhóm.|Xem cụ thể ở dưới trước khi đưa 30 ảnh vào validation.|
|Trong nội bộ 688 ảnh|236.328 cặp, 688 SHA file và 688 SHA pixel khác nhau. Có 6 cặp dHash ≤6, trong đó 1 cặp khác nhóm.|[Đối chiếu bằng mắt](field-neighbors.csv).|
|688 ảnh với TACO|Một cặp dHash 6, không trùng SHA.|Xem wc_org_36544443 cùng batch_5/000100.JPG.|

## Ba tình huống cần kiểm tra trước

1. Ảnh gán thử ww_84799985 và các ảnh wc_car_119124420, wc_car_135537544, wc_car_138400915 cùng tên tác giả. Ba ảnh field đều ở grp_e93804321b58c36f. Nếu giữ quy tắc tác giả tuyệt đối cho 30 ảnh, tạm giữ riêng nhóm này sẽ còn 685 ảnh trong 401 nhóm trước lọc. Nếu áp dụng với toàn bộ pilot 400, tạm giữ riêng 21 nhóm sẽ còn 604 ảnh trong 381 nhóm. Đây là hai kịch bản thay thế. Chưa áp dụng kịch bản nào.
2. Hai ảnh wc_pap_33060197 và wc_pap_45046898 có dHash cách nhau 5 bit, khác nhóm. Nếu là cùng cảnh, cần gộp nhóm trước khi tính số nhóm mỗi lớp. Nếu là bản sao, ghi rõ mã giữ và mã loại.
3. Bộ gán thử giữ nguyên để hai người thao tác độc lập. Trong 370 ảnh pilot còn lại, 197 ứng viên không liên kết với field theo các khóa đã kiểm và thuộc diện cần xem hoặc kiểm tra toàn ảnh. Các hàng có cờ riêng tư hay lệch chủ đề được để riêng. 197 là số ứng viên trước QC, chưa bảo đảm đủ 170 ảnh. Trong đó ww_203437786 từng bị gắn cờ dHash khi so với ba ảnh Glass của kho phát triển RealWaste, cần xem trước khi chọn. [Trạng thái pilot](pilot-status.csv).

## Đối chiếu với train cũ

Trong 90 commit tra được ở checkout FYP, chưa tìm thấy danh sách đầy đủ kèm hash ảnh của train gốc trên Windows. [Bảng phạm vi](historical-coverage.csv) đếm các đường dẫn train xuất hiện trong những cặp đã được báo cáo tại [bản FYP 9fd8641](https://github.com/khoaph0712/Final-Year-Project-PDK/blob/9fd864159c7498bcad6ecf8bafdcb433a78fbe53/runs/audits/model_risk_audit.json). Riêng hardcase có 1.681 đường dẫn trong 4.809 cặp giữa các split. Các dòng chỉ chứa đường dẫn, split và có thể có khoảng cách Hamming. Hậu tố tên file do [script ghép dữ liệu](https://github.com/khoaph0712/Final-Year-Project-PDK/blob/9fd864159c7498bcad6ecf8bafdcb433a78fbe53/scripts/merge_yolo_hardcase_dataset.py#L44-L46) tạo từ chuỗi đường dẫn. Không thể dùng nó làm hash nội dung ảnh.

[So sánh với arm_a_train](audit.csv) bao phủ 3.336 ảnh phát triển. Chưa xác nhận mức trùng với tập Windows. Cần manifest gốc chứa ID, SHA-256 file, SHA-256 pixel sau EXIF và dHash64 cùng quy ước, hoặc ảnh gốc để tính lại.

## Tái lập

- Chạy python pilot_audit.py để tạo lại hai bảng liên kết từ metadata/source-keys.csv. Mỗi tên tác giả chuẩn hóa được đổi thành mã nội bộ. Các tên rỗng hoặc không xác định không được nối với nhau.
- Với dữ liệu gốc, thêm --extract để đọc manifest và lập bảng cặp nội bộ, sau đó chạy python review.py. Mở Review.html trên máy, chọn **Ảnh cần đối chiếu** để đi qua 13 ảnh có ảnh tham chiếu. Sao lưu JSON giữ quyết định và tên người lọc. Khôi phục chỉ bổ sung các hàng trống. Dùng **Xuất CSV** để bàn giao.
- Chạy python historical_evidence.py với checkout FYP để tái lập bảng phạm vi. Chạy python -m unittest -q cho kiểm tra dữ liệu và node check-review.cjs với Playwright cùng Chrome để kiểm thử giao diện trên dữ liệu giả.
