# D-011: Cấu hình lượt mô hình X5 đầu tiên

Ngày: 24/12/2026 | Trạng thái: Accepted; lượt X5 chính thức hoàn tất ngày 28/12/2026

## Căn cứ và phạm vi

G-23.12.26 Mục 2 yêu cầu bắt đầu X5 sau Hillstrom, dựng cấu hình trước khi huấn luyện, chạy từ commit sạch và ghi nhận MLflow. Lượt này dùng `analysis-plan-v2.8`, D-005, D-007; không chỉnh Analysis Plan đã khóa. X5 dùng 200.039 khách có nhãn, `treatment_flg` là can thiệp, `target` là outcome; feature chỉ từ hồ sơ và lịch sử mua trước can thiệp. Không dùng `first_redeem_date` hoặc biến phái sinh của trường này.

## Chia dữ liệu và mô hình

- Chia một lần theo D-005: 60% train (120.023), 20% validation (40.008), 20% test khóa (40.008), seed 42, phân tầng theo treatment × target. Test chỉ mở sau khi chọn cấu hình trên validation; không dùng test để chọn siêu tham số.
- Chạy hai cấu hình D-007: **Primary** bỏ `age`/`gender` và mọi dẫn xuất tuổi; **Reference** thêm `gender` và `age_band` với các khoảng đã ghi ở Analysis Plan. Hai cấu hình có cùng split, learner, ngân sách và điều kiện đánh giá.
- Learners: response baseline, S/T/X-Learner, class transformation và Causal Forest; cùng baseline ngẫu nhiên khi đánh giá chính sách. Mỗi learner được chọn siêu tham số riêng trên validation theo hệ số Qini chuẩn hóa; không xếp hạng hoặc chọn learner bằng test.
- Lưới LightGBM validation khóa trước: `n_estimators ∈ {100, 200}`, `learning_rate=0.05`, `num_leaves ∈ {7, 15}`, `min_child_samples=50`, `reg_lambda=1.0`. Causal Forest giữ cấu hình D-008 (`n_estimators=100`, `subforest_size=4`, `min_samples_leaf=50`, `max_samples=0.45`, `cv=2`). Seed mô hình và tie handling cố định trong script.
- Sau khi chọn trên validation, refit learner bằng train + validation rồi chấm test một lần. Lưu checksum ba CSV đầu vào và commit SHA sạch trong MLflow; không lưu/push điểm cá nhân hay dữ liệu thô.

## Đầu ra và đánh giá

- RQ2: hệ số Qini chuẩn hóa, AUUC và uplift@k trên test; báo cáo riêng Primary và Reference. Với từng uplift learner, chia 10 nhóm điểm dự đoán và ghi uplift dự đoán trung bình so với uplift quan sát cùng sai số chuẩn.
- RQ1: bốn họ chính sách (random, theo xác suất mua, uplift, uplift có lợi nhuận), mỗi learner là một dòng; lợi nhuận tính trên `target` quan sát. Dùng lưới ngân sách 5%, 10%, 20%, 30%, 40%, 50%, 100%, `m=10`, `c={0.01,0.05,0.1,0.5}`, `delta={0,0.25,0.5,0.75,1,2,3,5}`.
- Paired bootstrap dùng cùng mẫu khách cho mọi chính sách ở `c=0.05`, `delta ∈ {0.5, 1}`, trên mọi mức ngân sách, 1.000 lần lặp. Bổ sung `delta=0.5` trước lượt huấn luyện chính thức theo G-24.12.26 Mục 4.2. Với τ≈0,0332, m=10 và pT≈0,6365, ngưỡng hòa vốn xấp xỉ 0,44. Giữ `delta=1` để so với Hillstrom. Các ô còn lại chỉ có ước lượng điểm.
- Theo D-007, với cả hai cấu hình và từng mức ngân sách, xuất selection rate theo `gender`/`age_band`, tỷ số selection rate nhóm thấp nhất/cao nhất, uplift quan sát trong nhóm được chọn, và chênh lệch lợi nhuận Reference − Primary kèm paired bootstrap 1.000 lần.
- Ghi run ID, commit SHA, dataset checksums, siêu tham số validation đã chọn, chỉ số test và các bảng vào MLflow/CSV. Không diễn giải giá trị p hay khoảng bootstrap như đã hiệu chỉnh cho nhiều phép so sánh.

## Tệp dự kiến

Code: `lab/src/uplift_lab/x5_modeling.py`, `lab/scripts/train_x5.py`. Kết quả tổng hợp nằm trong `lab/reports/tables/x5_modeling/`. Script phải dừng nếu working tree không sạch. Chạy lượt chính thức từ commit chứa D-011 và code này, bắt đầu từ 28/12/2026 theo lịch G-23.12.26.

## Lượt chính thức 28/12/2026

- MLflow `914db85e1f5444f4aec2c93584b8c9b0` (FINISHED); commit sạch `b005030e6938ed26a33c4c5a9b92ae87a6a03da0`.
- SHA-256: clients `0135e7a3dfb2174c0fff4033cc895c070794e3c19bf5a6b2a685f4acde32e7ba`; purchases `a9e132e3dde95655a0074622bb93af0616b7c4f047e71c4ce7322e2fe6d262c1`; uplift_train `ae3dc4c17e98426fa4233fa03421328d259b8720e56ad0380b260ca2edd19bd4`.
- Split 120.023 / 40.008 / 40.008. Đã xuất bảng validation, tham số, RQ1, RQ2, decile, fairness và paired bootstrap trong thư mục kết quả. Hai mức delta 0,5 và 1 có đủ 1.000 lượt bootstrap hợp lệ mỗi dòng.
- Primary: các learner có Qini chuẩn hóa 0,0043–0,0102; random 0,0009; response baseline −0,0059. Reference: các learner có Qini chuẩn hóa 0,0047–0,0104; random 0,0009; response baseline −0,0063. Không gộp các nhóm kết quả này thành một khoảng chung.
- Uplift@5% của các learner ở Primary là 0,072–0,106, so với tác động trung bình test 0,033; tức nhóm 5% đầu có tác động quan sát cao gấp khoảng 2–3 lần tác động trung bình.
- Phần thưởng của uplift, dù nhỏ về giá trị tuyệt đối, có tín hiệu xếp hạng dương. Response baseline thua random ở mọi ngân sách dưới 100%; ở δ=0,5 và ngân sách 20%, response baseline cho lợi nhuận −3.700, trong khi chính sách xếp hạng ngẫu nhiên +261. Lưu ý (31/12/2026): +261 là kết quả của một lần xếp ngẫu nhiên (seed 42); giá trị kỳ vọng của random ở ô này là −287 (20% của −1.435 khi gửi cho tất cả), nên không đọc +261 như lợi nhuận điển hình của random; response baseline vẫn thấp hơn cả hai mốc. Kết quả cho thấy targeting theo xác suất mua có thể chọn khách chắc mua và làm mất lợi nhuận do chiết khấu.
- Tại δ=1, gửi cho tất cả khách lỗ 14.168; profit-uplift chọn 4.310–8.053 khách (11–20% tập test) và bốn learner có lãi 207–1.266; T-learner lỗ 458 nhưng ít lỗ hơn gửi cho tất cả. Tại δ=0,5, profit-uplift chọn 16.500–17.876 khách (41–45%) và cả năm learner có lãi 511–3.150.
- Với δ=5, CSV có 42 ô lợi nhuận `NaN`, tất cả ở các chính sách profit-uplift T/X-Learner khi tập chọn không có đủ cả treatment lẫn control. Primary T-learner có trường hợp chọn 2 khách và `NaN`. Đây là lợi nhuận không xác định, không thay bằng 0 hoặc diễn giải như ước lượng hợp lệ.

## Bổ sung sau lượt chính thức

Hai phép so sánh sau là hậu nghiệm, không thuộc các giả thuyết đã đăng ký trước lượt chính thức X5:

1. uplift so với random;
2. profit-uplift so với uplift.

Chúng được ghi đầy đủ trong D-012 để phân biệt giá trị xếp hạng uplift khỏi giá trị tránh khách sure-things, và để kiểm tra phần giá trị thêm của tối ưu lợi nhuận. Không xem test X5 như cơ sở để bổ sung hoặc đổi các giả thuyết đã đăng ký trước.
