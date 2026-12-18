# D-008: Thực thi lượt huấn luyện Hillstrom đầu tiên

Ngày: 17/12/2026 | Trạng thái: Accepted cho lượt thực nghiệm Hillstrom theo `analysis-plan-v2.8`

## Bối cảnh

Analysis Plan v2.8 đã khóa trước khi huấn luyện. G-16.12.26/G-17.12.26 cho phép bắt đầu Hillstrom và yêu cầu ghi MLflow run ID cùng mã commit vào W51. Repo chưa có pipeline huấn luyện; quyết định này ghi lại các chi tiết triển khai cần thiết mà kế hoạch chưa cố định, không thay đổi RQ, treatment, outcome, tập dữ liệu, cách chia mẫu hay chỉ số đã đăng ký.

## Phạm vi lượt đầu

- Bộ dữ liệu: Hillstrom, nạp bằng `load_hillstrom_data` từ `scikit-uplift`.
- Cặp chính: `men` so với `control`; cặp `women` so với `control` là kiểm tra độ vững.
- Outcome huấn luyện và đánh giá RQ2: `visit`.
- Đặc trưng: `recency`, `history_segment`, `history`, `mens`, `womens`, `zip_code`, `newbie`, `channel`. Không đưa `segment`, `group`, treatment hoặc outcome vào X.
- Cross-fitting: StratifiedKFold 5 folds theo treatment × visit, lặp với seeds 42, 101, 202, 303, 404. Mỗi khách nhận một dự đoán ngoài fold trong mỗi seed.
- Learners: response baseline (chỉ trên T=1), S-Learner, T-Learner, X-Learner, class transformation và EconML CausalForestDML; thêm xếp hạng ngẫu nhiên làm baseline chính sách.
- Chỉ số: hệ số Qini chuẩn hóa, AUUC và uplift@5/10/20/30/50%, tóm tắt trung bình và độ lệch chuẩn qua năm seeds. Theo scikit-uplift, đây là các diện tích chuẩn hóa so với đường ngẫu nhiên và đường tối ưu; không gọi là “Qini AUC”.

## Chi tiết tính toán cố định cho lượt khởi đầu

Analysis Plan chỉ nêu LightGBM nhưng chưa khóa siêu tham số. Để lượt đầu tái lập được mà không tinh chỉnh theo kết quả, các LightGBM dùng `n_estimators=200`, `learning_rate=0.05`, `num_leaves=15`, `min_child_samples=50`, `reg_lambda=1.0`; biến thể hồi quy X-Learner và nuisance outcome model dùng cùng cấu hình cơ sở. CausalForestDML dùng `n_estimators=100`, `subforest_size=4`, `min_samples_leaf=50`, `max_samples=0.45`, `cv=2`, `random_state` theo seed và `n_jobs=1`. Không chọn siêu tham số dựa trên kết quả tập đánh giá trong lượt này.

## Phạm vi diễn giải

Đây là lượt RQ2 đầu tiên với outcome `visit`. Không diễn giải các chỉ số này như lợi nhuận RQ1; đánh giá chính sách bằng conversion/spend và lợi nhuận quan sát sẽ được thực hiện theo các phần tương ứng của Analysis Plan. Kết quả cặp phụ được báo cáo riêng, không dùng để thay cặp chính.

## Bằng chứng

Run ID, commit SHA, checksum nguồn, bảng chỉ số và trạng thái hoàn tất được ghi trong `docs/research-log/2026-W51.md` và MLflow. Tracking dùng SQLite cục bộ (file `mlflow.db`, artifacts tại `mlartifacts/`); cả hai đều bị Git ignore.
