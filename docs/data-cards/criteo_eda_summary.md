# Báo cáo khám phá sơ bộ Criteo Uplift

**Ngày:** 01/12/2026  
**Căn cứ:** G-24.11.26 Mục 3.3; G-26.11.26 Mục 4.3; D-006  
**Notebook:** [`../../lab/notebooks/03_criteo_eda.ipynb`](../../lab/notebooks/03_criteo_eda.ipynb)

> **Trạng thái:** Pipeline và notebook đã sẵn sàng, nhưng chưa xuất bảng/hình vì dữ liệu Criteo chưa có trong `data/raw/criteo/`. Những đường dẫn CSV bên dưới là danh sách đầu ra dự kiến; chưa phải kết quả đã tính.

Số liệu định lượng lấy từ các bảng CSV, không chép tay:

| Nội dung | Bảng / hình |
|---|---|
| Chất lượng, tỷ lệ T, visit, conversion | `lab/reports/tables/criteo_eda/criteo_quality.csv` |
| Phân bổ nhóm | `criteo_group_distribution.csv` |
| SMD 12 đặc trưng | `criteo_smd.csv`, `figures/criteo_eda/criteo_smd.png` |
| Kiểm định cân bằng | `criteo_balance_tests.csv` |
| Kết quả theo nhóm | `criteo_outcomes_by_group.csv` |
| ATE visit/conversion | `criteo_ate.csv` |
| Dị biệt thăm dò f0–f3 | `criteo_subgroup_ate.csv`, `criteo_interaction_tests.csv` |
| Chia 60/20/20 | `criteo_split_summary.csv` |

## Điểm phương pháp cần giữ
- ITT trên `treatment`, không dùng `exposure` làm $T$.
- RQ2: `visit`. RQ1: `conversion` và $\Pi(S)$ quan sát.
- Không SHAP hành vi trên đặc trưng ẩn danh.
- Class transformation có trọng số vì $P(T=1)\approx 0,85$.
- EDA trên bản 10%; full file dành cho giai đoạn mô hình hóa sau khi analysis plan được duyệt.
