# D-006: Thiết kế sử dụng bộ Criteo Uplift

**Ngày:** 01/12/2026  
**Trạng thái:** Accepted  
**Related:** G-12.11.26 Bảng 7; G-24.11.26 Mục 3.3; G-26.11.26 Mục 4.3; notebook `03_criteo_eda.ipynb`

## Context
Criteo dùng để kiểm tra khả năng mở rộng và độ ổn định. Có lệch tỷ lệ can thiệp (~85%), conversion rất hiếm, và 12 đặc trưng ẩn danh. Cần chốt cột can thiệp, vai trò outcome, phạm vi mẫu EDA và cấm diễn giải SHAP.

## Alternatives Considered
1. **Dùng `exposure` làm treatment** — thắng đấu giá phụ thuộc mô hình bidding, không còn ITT của incrementality test.
2. **Dùng full 14 triệu dòng cho mọi bước EDA trên pandas** — nặng máy, không cần cho khám phá sơ bộ.
3. **Dùng `treatment` (ITT), EDA trên bản 10% (có thể stratified), full file cho mô hình hóa sau này** — khớp góp ý Thầy.

## Decision
- Can thiệp chính: `treatment` (tham gia RTB / không bị ngăn nhắm quảng cáo). Không dùng `exposure` làm $T$.
- Nguồn và API nạp liệu: `sklift.datasets.fetch_criteo(target_col="all", treatment_col="all")`, theo notebook EDA chính thức của thư viện; dùng bản sao Criteo AI Lab do package phân phối.
- RQ2: huấn luyện/so sánh trên `visit`. RQ1: lợi nhuận quan sát trên `conversion`.
- EDA: chuyển file package cache sang Parquet, tạo mẫu phân tầng 10% theo `treatment` × `visit`; khi mô hình hóa, dùng file đầy đủ theo analysis plan.
- Class Transformation: dạng có trọng số theo $e(X)$, vì $P(T=1) \neq 0,5$.
- Không SHAP / không diễn giải hành vi `f0`–`f11`. Heterogeneity EDA chỉ là tứ phân vị thăm dò.
- Chia 60/20/20 phân tầng `treatment` × `visit`, seed 42.
- Chưa huấn luyện mô hình uplift.

## Rationale and Evidence
G-24.11.26 Mục 3.3: Criteo cho scale/stability; có thể lấy mẫu phân tầng; SHAP hành vi chỉ X5 và Hillstrom. G-26.11.26 Mục 4.3: class transformation có trọng số khi tỷ lệ can thiệp lệch. Diemert et al. mô tả incrementality test tương thích ITT trên `treatment`.

## Consequences
- Lợi ích: tránh nhầm exposure, tránh overclaim giải thích đặc trưng ẩn danh.
- Hạn chế: EDA 10% vẫn có sai số lấy mẫu so với full file; conversion hiếm + control nhỏ làm CI rộng. Trang Criteo công bố tỷ lệ can thiệp xấp xỉ 0,85 và các đặc trưng bị ẩn danh.
- Giám sát: khi sang mô hình hóa, chạy lại ATE/balance trên full Parquet bằng DuckDB và đối chiếu với bảng EDA 10%.
