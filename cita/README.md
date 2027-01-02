# CITA · Kiểm tra ba vòng trên TACO

Bản thử dùng 24 ảnh đã xuất hiện trong lần chạy kỹ thuật cũ, không chứa Metal lid. Chỉ dùng để kiểm tra quy trình. Các bảng field và cấu hình ở thư mục gốc thuộc đề xuất cũ. Tệp cita/protocol.json ghi phương án thử, chưa khóa tham số của thí nghiệm chính.

1. Chạy `python cita_data.py` và `python cita_pack.py` trên máy có TACO. Đối chiếu SHA-256 của ZIP với biến expected trong WasteWise-Colab.ipynb. Tệp ZIP nằm trong local/ và không đưa lên Git.
2. Notebook chạy lần lượt trên GPU Colab khi người dùng cho phép sử dụng dữ liệu. Mỗi lần thử có thư mục riêng theo giờ UTC. Chỉ dùng thư mục có completed.json và đủ chín lượt thử. File results.csv của Ultralytics có thể chứa số đo trên train, không dùng trong bài.
3. Sau khi có bản sao log, chạy lệnh dưới đây từ thư mục gốc của repo. Thay RUN bằng tên thư mục chứa input.sha256, completed.json, metadata detector và dự đoán JSON tương ứng.

```sh
python cita_crops.py local/WasteWise-smoke.zip local/RUN local/crops-RUN
```

| Vòng | Ảnh cắt train | Ảnh cắt test |
|---|---|---|
| 1 | 0 → 1 và 1 → 0 | 0 + 1 → 2 |
| 2 | 0 → 2 và 2 → 0 | 0 + 2 → 1 |
| 3 | 1 → 2 và 2 → 1 | 1 + 2 → 0 |

Mũi tên đi từ phần detector đã học sang phần nó dự đoán. Đề xuất thử chọn ngưỡng tối đa hóa F1 phát hiện rác gộp hai chiều train, ưu tiên ngưỡng cao nếu hòa. Tính cả other khi chấm detector một lớp. Ghép một-một ưu tiên IoU cao từ 0,5. Chưa có cặp train thì không chấm test. Giữ file dự đoán gốc ở ngưỡng 0,001 cho bước AP50 sau này.

Trong mỗi vòng, manifest.jsonl ghi các box ghép được, bị bỏ sót và phát hiện thừa. Chỉ tạo ảnh vật liệu cho năm lớp, giữ nhãn other trong biên bản. Tọa độ và lề 10 px của lần thử tính trên PNG cạnh dài tối đa 640 px. gt_index là số thứ tự trong gói thử, không phải ID annotation TACO. Kết quả chương trình này chưa có dự đoán bộ phân loại và chưa tính macro-F1.

## Mẫu nền trên danh sách TACO hiện tại

Chạy `python cita_background.py local/cita-bg-v1` với thư mục đầu ra mới. Kiểm tra hash và các cặp nghi trùng trước khi tạo tối đa một vùng mỗi ảnh. Mỗi vùng, kể cả lề 10 px, phải rời mọi box gốc. Cạnh hình vuông được chọn từ 32, 64, 96 và 128 px quy về cạnh dài 640. Tối đa 128 lần thử mỗi ảnh. Đây là quy tắc lấy mẫu dự thảo.

Mở review.html ngay trong thư mục kết quả, ghi đánh giá 100 ảnh vào review.csv. Cả hai tệp chỉ dùng nội bộ. Kết quả kiểm tra hình học không loại trừ rác chưa được đánh dấu. Không coi việc có đủ 100 mẫu là đã duyệt. Khi thay đổi dữ liệu, tạo thư mục mới để giữ lại biên bản cũ.

Mỗi vòng chỉ lấy nền từ hai phần train bằng training_pool. Hai ảnh không có đề xuất hợp lệ vẫn giữ lại khi train detector. Không trộn các tọa độ của ảnh gốc trong windows.jsonl với tọa độ PNG thu nhỏ của gói thử.

## Gói thử có đủ năm lớp (ưu tiên cho A–E)

Gói smoke ban đầu thiếu giấy và chỉ có thủy tinh ở phần 0. Giữ notebook cũ để đối chiếu thử detector. Dùng cặp WasteWise-five.ipynb và local/WasteWise-five.zip cho kiểm tra mới. Notebook chỉ chạy detector và lưu dự đoán, chưa thực hiện huấn luyện bộ phân loại. Mỗi phần chọn 8 ảnh trong 24 ảnh từng thử của phần đó theo độ phủ vật liệu và nhóm cảnh. Việc chọn mẫu có chủ đích khiến gói này chỉ thích hợp để kiểm tra kỹ thuật.

```sh
python cita_pack.py --balanced
python cita_schedule.py local/WasteWise-five.zip local/five-gt-v1
python cita_crops.py local/WasteWise-five.zip local/RUN local/crops-five
python cita_schedule.py local/WasteWise-five.zip local/five-paired --crops local/crops-five
```

Hai lệnh cuối cần dự đoán Colab đúng gói năm lớp. Dùng thư mục mới cho mỗi lần thử. Mỗi tệp lịch chứa hai batch thử mặc định, chưa cập nhật trọng số. Mỗi batch gồm 4 nền + 28 vật thể. B dùng toàn bộ GT. C, D, E cùng thay đúng 14 vị trí vật thể. D lấy cả vector sai lệch từ cảnh khác, cùng nhóm kích thước. Nếu thiếu lớp ghép được hoặc thiếu cảnh cho nhánh D thì dừng, không tự chèn dữ liệu. Nền được tìm lại trên tọa độ PNG và chỉ kiểm tra hình học. Cần duyệt mẫu trước thí nghiệm chính.
