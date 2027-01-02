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
