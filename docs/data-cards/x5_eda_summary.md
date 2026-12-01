# Báo cáo EDA X5 RetailHero

**Ngày chạy:** 02/12/2026

**Căn cứ:** G-24.11.26 Mục 3.3 và 6.3; G-26.11.26 Mục 2; D-005

**Notebook:** [`../../lab/notebooks/02_x5_eda.ipynb`](../../lab/notebooks/02_x5_eda.ipynb)

> **Trạng thái:** EDA hoàn tất trên 200.039 khách có nhãn. Chưa huấn luyện mô hình uplift. Các kết quả bên dưới được tạo từ các CSV trong `lab/reports/tables/x5_eda/`; dữ liệu raw và Parquet nằm trong vùng Git ignore.

## Kết quả chính

- **Cỡ mẫu:** 200.039 khách; treatment 99.981 (49,98%), control 100.058 (50,02%). Không thiếu `client_id`; 0,46% hồ sơ có tuổi ngoài khoảng hợp lệ.
- **Outcome `target`:** control 60,33% (KTC 95%: 60,02–60,63%); treatment 63,65% (63,35–63,95%). ATE thô là **+3,32 điểm phần trăm** (KTC 95%: +2,90 đến +3,75 điểm phần trăm).
- **Cân bằng đặc trưng:** |SMD| lớn nhất là 0,0082 (`tenure_days`), nhỏ hơn ngưỡng mô tả 0,10. Kiểm định phi tham số đánh dấu một số khác biệt nhỏ (`monetary`, `total_units`); diễn giải cùng SMD và không xem p-value riêng lẻ là bằng chứng mất ngẫu nhiên hóa.
- **Lịch sử mua:** không có khách nào thiếu giao dịch trước communication trong biến tạo ở lần chạy này; biến `no_pre_purchase` hằng nên kiểm định cân bằng tương ứng không xác định.
- **Chia mẫu đã khóa:** train 120.023, validation 40.008, test 40.008; tỷ lệ treatment và outcome gần như đồng nhất giữa ba phần.
- **Dị biệt:** ATE theo nhóm tuổi/RFM và kiểm định tương tác HC1 chỉ mang tính thăm dò. Không dùng p-value nhóm con để chọn đặc trưng hoặc thiết kế.

## Hình

![Cân bằng đặc trưng trước can thiệp](../../lab/reports/figures/x5_eda/x5_smd.png)

![Outcome theo nhóm](../../lab/reports/figures/x5_eda/x5_outcomes.png)

![ATE thăm dò theo nhóm con](../../lab/reports/figures/x5_eda/x5_subgroup_forest.png)

## Bảng đầu ra

Các file nằm trong `lab/reports/tables/x5_eda/`: `x5_quality.csv`, `x5_group_distribution.csv`, `x5_smd.csv`, `x5_balance_tests.csv`, `x5_outcomes_by_group.csv`, `x5_ate.csv`, `x5_subgroup_ate.csv`, `x5_interaction_tests.csv`, `x5_split_summary.csv`.

## Nguồn và giới hạn truy xuất

Lần thử lấy dữ liệu qua mirror scikit-uplift báo HTTP 403. EDA này chạy trên ba CSV RetailHero local (`uplift_train.csv`, `clients.csv`, `purchases.csv`) mà sinh viên tải được; dữ liệu khớp schema X5 mà pipeline yêu cầu. URL ổn định của bản CSV local cần được ghi nhận/xác nhận với giảng viên trước khi chốt trích dẫn provenance trong luận văn. Kết quả là chênh lệch thô trên thử nghiệm, chưa phải đánh giá hiệu quả mô hình hay chính sách nhắm mục tiêu.
