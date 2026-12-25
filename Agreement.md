# Đo đồng thuận lần đầu · WasteWise

Công cụ đọc hai file COCO JSON và danh sách phân công. Không cần tải ảnh lên GitHub. Kết quả chỉ có giá trị khi hai người đã vẽ độc lập, không xem nhãn của nhau và chưa sửa theo ý kiến chung. Kiểm thử tự động dùng box giả. Hiện chưa có điểm đồng thuận của nhóm.

## Gán thử 30 ảnh

Đối chiếu 30 tên file, kích thước và SHA-256 với [calibration-roster.csv](calibration-roster.csv). Dùng cùng bộ ảnh trong hai project riêng ww-thu-sv và ww-thu-co. Giữ mã ảnh, không resize, không augmentation, tắt gợi ý AI. Ghi giờ bắt đầu, giờ kết thúc và thời gian nghỉ của từng người. [Bảng theo dõi](calibration-time.csv) để trống cho người gán ghi. Không dùng thời gian chạy script làm thời gian gán.

Xuất bản đầu tiên trước khi họp chốt quy tắc. Kiểm tra 5 ảnh trên giao diện để loại lỗi xoay. Xác nhận các ảnh không có box đã được xem. Từ thư mục repo, chạy lệnh dưới đây sau khi cả hai hoàn tất.

```sh
python agreement.py pilot calibration-roster.csv local/ww-thu-sv.json local/ww-thu-co.json local/pilot-first
```

## Gán chéo 100 ảnh

Lập local/first.csv từ danh sách ảnh thực sự được duyệt và đã gán đủ trong ww-test. Mỗi ảnh một dòng với các cột sau.

|Cột|Giá trị|
|---|---|
|file|Tên gốc có mã wc_ và đuôi ảnh|
|width, height|Kích thước thật của ảnh đã gán|
|first_role|student hoặc supervisor theo người gán lần đầu|
|group_id|Mã nhóm đối chiếu với screening.csv|
|status|complete khi người gán xác nhận hoàn tất|

Chọn trước một seed và giữ nguyên. Số 17 dưới đây là ví dụ. Lấy mẫu đều không hoàn lại theo ảnh, mỗi người nhận 50 ảnh của người kia. Không chọn lại vì kết quả bất lợi. Lưu draw.json cùng danh sách gốc và bản xuất đầu tiên.

```sh
python cross_draw.py local/first.csv local/draw --seed 17
```

Chỉ dùng student.csv và supervisor.csv để phân công ảnh trắng cho từng người trong ww-cheo. Không chuyển nhãn gốc, không xem nhãn chéo trước khi cả hai hoàn tất. Sau đó xuất ww-cheo với đủ 100 ảnh và lấy bản ww-test trước phân xử.

```sh
python agreement.py cross local/draw/cross.csv local/ww-test.json local/ww-cheo.json local/cross-first
```

## Đọc kết quả

- first-pass.json lưu SHA-256 đầu vào, số ảnh và box, tỉ lệ ghép, IoU trung bình, Cohen’s kappa lần đầu, ma trận nhầm lẫn và cặp lớp hay nhầm. pairs.csv liệt kê từng cặp và các box chỉ một người vẽ. Script từ chối ghi đè thư mục kết quả.
- Ghép một-một theo IoU giảm dần từ 0,50 trở lên, không dùng nhãn. Khi hòa, dùng thứ tự ID của sinh viên rồi giảng viên. Mỗi hàng của ma trận là nhãn sinh viên, mỗi cột là nhãn giảng viên dù ai vẽ trước. Tính cả ignore.
- Trang 04 chưa quy định mẫu số. Đề xuất tỉ lệ đối xứng 2M/(S+C) với M là số cặp, S và C là số box của hai người. Báo kèm M/S và M/C. Kiểm tra kỹ nếu tỉ lệ đối xứng dưới 85%. Tính IoU trung bình và kappa trên M cặp đã ghép. Khi không thể tính, kết quả là null.
- Nếu kappa dưới 0,80, xem cặp nhãn nhầm nhiều nhất theo hai chiều, sửa quy tắc rồi rà toàn bộ ảnh thuộc hai lớp đó. Giữ nguyên điểm đầu tiên và các bản xuất gốc. Cô quyết định nhãn cuối.
- Kiểm tra riêng both_empty và identical_exports. Một file COCO không tự chứng minh ảnh rỗng đã được xem, thời gian làm việc hoặc tính độc lập. Chỉ khóa test sau phân xử. Danh sách gán thử và bảng phân công không thay thế manifest test đã duyệt.
