# Đối chiếu nguồn cho WasteWise

Đọc theo số [1]–[12] của trang 6 trong bản scan 14490015.pdf. Số trong bản thảo mới đã đổi. Bảng này phân biệt việc xác định công trình với việc xác nhận dữ liệu đã dùng. Phạm vi tra cứu gồm nguồn nhà xuất bản, bài tác giả công bố, arXiv, cổng trường và hồ sơ sáng chế. Đây là rà soát có chủ đích, chưa đủ để tuyên bố ưu tiên khoa học.

## Mười hai tài liệu trong bài cũ

|Cũ|Kiểm tra và nguồn|Quyết định|
|---|---|---|
|1|[Classification of Trash for Recyclability Status](https://cs229.stanford.edu/proj2016/report/ThungYang-ClassificationOfTrashForRecyclabilityStatus-report.pdf), Stanford CS229, 2016. Bản trích xuất PDF liệt kê Mindy Yang và Gary Thung. Chưa thấy DOI. Cần kiểm lại thứ tự thị giác trên bản gốc nếu trích lại.|Bỏ khỏi phương pháp chính. TrashNet chỉ có nhãn ảnh.|
|2|P. F. Proença và P. Simões, [TACO](https://arxiv.org/abs/2003.06975), arXiv, 2020. DOI 10.48550/arXiv.2003.06975.|Giữ ở III-A. Giới hạn cho phát triển.|
|3|S. Majchrowska và cộng sự, [Deep learning-based waste detection in natural and urban environments](https://www.sciencedirect.com/science/article/pii/S0956053X21006474), Waste Management 138, 274–284, 2022. DOI 10.1016/j.wasman.2021.12.001.|Giữ ở II-A. Abstract của nhà xuất bản xác nhận EfficientDet-D2 định vị rác và EfficientNet-B2 học bán giám sát với ảnh không nhãn. Phần II-A chỉ dùng hai chi tiết đó. Phần giải thích của tác giả và báo cáo dự án có thêm chi tiết về nhãn giả, chưa đối chiếu trực tiếp toàn văn bài tạp chí trong lần rà này.|
|4|[Bản ICMLA của tác giả](https://www.sce.carleton.ca/faculty/huang/2023-ICMLA-Final.pdf) ghi Hongbo Pang trước Changcheng Huang. ICMLA 2023, 2014–2021. DOI 10.1109/ICMLA58977.2023.00304.|Dùng Pang and Huang ở II-A. Họ cắt vùng dự đoán cho InceptionV3.|
|5|B. Cheng, Y. Wei, H. Shi, R. Feris, J. Xiong và T. Huang, [Revisiting RCNN](https://arxiv.org/abs/1803.06799), ECCV 2018, 473–490. [DOI 10.1007/978-3-030-01267-0_28](https://doi.org/10.1007/978-3-030-01267-0_28).|Tạm bỏ. Bài tập trung sửa lỗi phân loại của detector.|
|6|Z. Cai và N. Vasconcelos, [Cascade R-CNN](https://arxiv.org/abs/1906.09756), IEEE TPAMI 43(5), 1483–1498, 2021. [DOI 10.1109/TPAMI.2019.2956516](https://doi.org/10.1109/TPAMI.2019.2956516).|Tạm bỏ. Tránh đồng nhất chất lượng proposal trong cascade với thí nghiệm thay crop.|
|7|Z. Liu, H. Mao, C.-Y. Wu, C. Feichtenhofer, T. Darrell và S. Xie, [A ConvNet for the 2020s](https://arxiv.org/abs/2201.03545). [IEEE CVPR 2022](https://doi.org/10.1109/CVPR52688.2022.01167) ghi 11966–11976. Bản scan dùng 11976–11986 theo cách đánh số khác.|Giữ ở III-E theo metadata IEEE.|
|8|N. Dalal và B. Triggs, [Histograms of Oriented Gradients for Human Detection](https://mlanthology.org/cvpr/2005/dalal2005cvpr-histograms/), CVPR 2005, 886–893. DOI 10.1109/CVPR.2005.177. Đã kiểm qua chỉ mục, trang IEEE chưa mở được đầy đủ.|Bỏ do đã bỏ toàn bộ đặc trưng thủ công.|
|9|R. Sapkota và M. Karkee, [arXiv 2510.09653v1](https://arxiv.org/abs/2510.09653v1), 2025. [Bản v4](https://arxiv.org/abs/2510.09653v4) năm 2026 thêm YOLO27 trong tiêu đề. DOI 10.48550/arXiv.2510.09653.|Không dùng bài tổng quan làm bằng chứng cho cấu hình chạy. Lưu phiên bản Ultralytics, checkpoint và lệnh thật sau khi duyệt.|
|10|Sam Single, Saeid Iranmanesh và Raad Raad, [RealWaste](https://www.mdpi.com/2078-2489/14/12/633), Information 14(12), 633, 2023. DOI 10.3390/info14120633.|Ghi đầy đủ tên tác giả thứ hai là Saeid Iranmanesh nếu trích lại. Không đưa ảnh phân loại vào C1.|
|11|[Bài hệ thống](https://www.sciencedirect.com/science/article/pii/S1364815223001706) và [hồ sơ Wageningen](https://research.wur.nl/en/publications/the-plastopol-system-for-marine-litter-monitoring-by-citizen-scie/) xác nhận Di Wu là tác giả đầu. Environmental Modelling & Software 169, 105784, 2023. DOI 10.1016/j.envsoft.2023.105784.|Đúng tác giả của bài hệ thống. Để dẫn bộ dữ liệu hãy dùng Córdova và cộng sự bên dưới.|
|12|B. Barz và J. Denzler, [Do We Train on Test Data?](https://www.mdpi.com/2313-433X/6/6/41), Journal of Imaging 6(6), 41, 2020. DOI 10.3390/jimaging6060041.|Giữ ở III-A làm động cơ chống trùng. Bài này không xác nhận ngưỡng hash cho ảnh rác.|

## PlastOPol trong dự án

[Córdova và cộng sự](https://www.mdpi.com/1424-8220/22/2/548), “Litter Detection with Deep Learning: A Comparative Study”, Sensors 22(2), 548, 2022, DOI 10.3390/s22020548, giới thiệu 2.418 ảnh. [Hồ sơ bộ dữ liệu](https://research.wur.nl/en/datasets/plastopol-a-dataset-for-litter-detection/) ghi DOI 10.5281/zenodo.5829155. Phiên bản cụ thể trong registry FYP trỏ tới [Zenodo 5829156](https://zenodo.org/records/5829156), chưa đối chiếu trực tiếp checksum của archive.

docs/02_dataset_training/external_dataset_registry.json ghi nguồn thực là [Roboflow v4](https://universe.roboflow.com/gregorioha-naver-com/plastopol/dataset/4). Các số 1.686/248/484 khớp runs/audits/plastopol_leakage_audit.json. Ba nhóm có 15/1/5 ảnh bị cờ ở ngưỡng Hamming 6. Sau khi loại còn 2.397 ảnh và registry ghi 5.246 vật thể một lớp litter. Con số trùng khớp không chứng minh từng file đồng nhất với archive Zenodo. Không dùng một lớp litter làm sáu nhãn vật liệu. Nếu mô tả lại lịch sử, dẫn bài Sensors và bản xuất cụ thể, chỉ dẫn Wu khi đề cập hệ thống giám sát.

## Bổ sung vào phần II

- [Ferreira và cộng sự, 2026](https://www.mdpi.com/2504-4990/8/4/106), DOI 10.3390/make8040106. Ba đầu vào là ảnh đầy đủ, lá cắt tay và vùng detector. So sánh của ta bổ sung nhánh mô phỏng, giữ cùng vật và số bước học.
- [Esen và Üstün, 2026](https://www.mdpi.com/2075-4418/16/17/2877), DOI 10.3390/diagnostics16172877. Crop huấn luyện từ GT có lề 15%. Bài tách độ chính xác trên crop dự đoán và hiệu năng đầu cuối. Không chuyển mức hiệu ứng từ lĩnh vực khác sang rác.
- [Jeon và cộng sự, SODA](https://arxiv.org/html/2612.24339v1), arXiv 2612.24339, 2026. Phần thực nghiệm xác nhận train bằng GT rồi đánh giá trên crop dự đoán ghép một-một. Chỉ dùng như preprint. [Trang arXiv](https://arxiv.org/abs/2612.24339) có ghi DOI đang chờ đăng ký, nên cần kiểm lại trước nộp.
- [Bondugula và cộng sự, US11580333B2](https://patents.google.com/patent/US11580333B2/en), cấp 14.02.2023. Tra thông tin nhà sáng chế và mô tả quy trình 300 qua [bản lập chỉ mục](https://patents.glgoo.top/patent/US11580333B2/en). Trang trực tiếp không tải được toàn văn trong phiên này. Quy trình học box lệch trước rồi box tốt hơn với LR nhỏ hơn. Nhánh D bắt đầu từ checkpoint GT và thay từng lượt bằng box nhiễu thực nghiệm. Không coi bằng sáng chế là bằng chứng thực nghiệm.
- [Ma và cộng sự, 2024](https://pmc.ncbi.nlm.nih.gov/articles/PMC10803759/), DOI 10.1038/s41467-024-44824-z. Nhiễu vùng nhắc cho segmentation có mức 0–20 px. Đây là ví dụ lân cận về nhiễu hình học.
- [Bhaskar và cộng sự, 2025](https://arxiv.org/abs/2511.09955), DOI 10.48550/arXiv.2511.09955. Bài preprint lọc pseudo-box khi học detector. Mục tiêu của D là làm nhiễu đầu vào classifier bằng sai số box, vẫn giữ nhãn vật liệu gốc.

Từ khóa đã tra gồm “bounding box jittering”, “noisy bounding boxes”, “ground truth crops”, “detected crops”, “detector-predicted crops” và “classification”. Phân biệt công trình về box prompt, noise của nhãn detector và sai lệch đầu vào classifier. Chưa thực hiện tổng quan hệ thống hoặc kiểm tra đạo văn.

## Bổ sung v3 (25/12/2026)

Fang et al., *RMPE: Regional Multi-Person Pose Estimation*, ICCV 2017, [proceedings](https://openaccess.thecvf.com/content_ICCV_2017/html/Fang_RMPE_Regional_Multi-Person_ICCV_2017_paper.html), [author version](https://arxiv.org/pdf/1612.00137v5). Đối chiếu theo WasteWise-v3/Related-work.md: phân bố lỗi pose-conditioned và random jitter là tiền lệ của thiết kế so sánh, không phải kết quả waste classification. Không dùng hiệu ứng RMPE để dự đoán hiệu ứng C–E. Kiểm tra metadata/citations trước nộp.

Trong lần cập nhật bảng phương pháp, đã kiểm lại [abstract Majchrowska](https://www.sciencedirect.com/science/article/pii/S0956053X21006474), [mô-đun phân loại của Pang và Huang, trang 4](https://www.sce.carleton.ca/faculty/huang/2023-ICMLA-Final.pdf#page=4) và [benchmark của Ferreira](https://www.mdpi.com/2504-4990/8/4/106). Ferreira so sánh cả chế độ train và phân biệt ảnh ghép được với lỗi bỏ sót. [Hồ sơ RMPE](https://dblp.org/rec/conf/iccv/FangXTL17.html) xác nhận số trang IEEE 2353–2362 và DOI 10.1109/ICCV.2017.256.
