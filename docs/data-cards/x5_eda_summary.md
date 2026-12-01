# Báo cáo khám phá sơ bộ X5 RetailHero

**Ngày:** 01/12/2026  
**Căn cứ:** G-24.11.26 Mục 3.3 và 6.3; D-005  
**Notebook:** [`../../lab/notebooks/02_x5_eda.ipynb`](../../lab/notebooks/02_x5_eda.ipynb)

> **Trạng thái:** Pipeline và notebook đã sẵn sàng, nhưng chưa xuất bảng/hình vì các tệp dữ liệu gốc chưa có trong `data/raw/x5/`. Những đường dẫn CSV bên dưới là danh sách đầu ra dự kiến; chưa phải kết quả đã tính.

Số liệu định lượng lấy từ các bảng CSV, không chép tay:

| Nội dung | Bảng / hình |
|---|---|
| Chất lượng và cỡ mẫu | `lab/reports/tables/x5_eda/x5_quality.csv` |
| Phân bổ nhóm | `x5_group_distribution.csv` |
| SMD | `x5_smd.csv`, `figures/x5_eda/x5_smd.png` |
| Kiểm định cân bằng | `x5_balance_tests.csv` |
| Kết quả theo nhóm | `x5_outcomes_by_group.csv`, `x5_outcomes.png` |
| ATE | `x5_ate.csv` |
| Dị biệt (thăm dò) | `x5_subgroup_ate.csv`, `x5_interaction_tests.csv`, `x5_subgroup_forest.png` |
| Chia 60/20/20 | `x5_split_summary.csv` |

## Checklist theo tinh thần Mục 6.3
1. Data card nguồn và điều khoản: `x5.md`.
2. Kiểm tra ngẫu nhiên hóa trên đặc trưng trước can thiệp.
3. Tỷ lệ `target` theo nhóm + ATE và KTC 95%.
4. Đặc điểm outcome (tỷ lệ mua, khách không có lịch sử trước can thiệp).
5. Quyết định thiết kế ghi ở D-005.
6. Tóm tắt + hình trong thư mục reports.
7. Analysis plan đã khóa chia mẫu X5 60/20/20 trước khi huấn luyện.

Dị biệt hiệu ứng là phân tích thăm dò: không dùng p-value nhóm con để chọn biến.
