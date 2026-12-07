# D-006: Thiết kế sử dụng bộ Criteo Uplift

**Ngày:** 07/12/2026
**Trạng thái:** Accepted; nguồn Criteo v2.1 đã tải và xác minh ngày 07/12/2026; EDA đã hoàn tất
**Related:** G-12.11.26 Bảng 7; G-24.11.26 Mục 3.3; G-26.11.26 Mục 4.3; notebook `03_criteo_eda.ipynb`

## Context
Criteo dùng để kiểm tra khả năng mở rộng và độ ổn định. Có lệch tỷ lệ can thiệp (~85%), conversion rất hiếm, và 12 đặc trưng ẩn danh. Cần chốt cột can thiệp, vai trò outcome, phạm vi mẫu EDA và cấm diễn giải SHAP.

## Alternatives Considered
1. **Dùng `exposure` làm treatment** - thắng đấu giá phụ thuộc mô hình bidding, không còn ITT của incrementality test.
2. **Dùng full 14 triệu dòng cho mọi bước EDA trên pandas** - nặng máy, không cần cho khám phá sơ bộ.
3. **Dùng `treatment` (ITT), tải bản chính thức Hugging Face, EDA mô tả full file bằng phép tổng hợp phù hợp và dùng mẫu phân tầng 10% cho biểu đồ** - tránh phụ thuộc mirror scikit-uplift.

## Decision
- Can thiệp chính: `treatment` (tham gia RTB / không bị ngăn nhắm quảng cáo). Không dùng `exposure` làm $T$.
- Nguồn: [Criteo Uplift trên Hugging Face](https://huggingface.co/datasets/criteo/criteo-uplift), do tài khoản CRITEO phát hành; dùng tệp `criteo-research-uplift-v2.1.csv.gz`. Trang hiện công bố 13.979.592 dòng, 16 cột, định dạng CSV và giấy phép CC BY-NC-SA 4.0. Loader ghim revision SHA của repo lúc tải, kiểm tra SHA-256 từ metadata Hub khi có, và ghi ngày kiểm tra, revision, dung lượng vào manifest cục bộ.
- Nạp bằng `huggingface_hub` (`HfApi` + `hf_hub_download`), chuyển CSV.GZ sang Parquet theo luồng. Không dùng `sklift.datasets.fetch_criteo` làm nguồn chính.
- RQ2: huấn luyện/so sánh trên `visit`. RQ1: lợi nhuận quan sát trên `conversion`.
- EDA: chuyển file chính thức sang Parquet; tính group rate, outcome, ATE và SMD trên full dataset bằng DuckDB; dùng mẫu phân tầng 10% theo `treatment` × `visit` cho biểu đồ/thử nhanh về cân bằng và dị biệt. Khi mô hình hóa, tuân theo phạm vi và chia mẫu trong analysis plan.
- Class Transformation: dạng có trọng số theo $e(X)$, vì $P(T=1) \neq 0,5$.
- Không SHAP / không diễn giải hành vi `f0`–`f11`. Heterogeneity EDA chỉ là tứ phân vị thăm dò.
- Chia 60/20/20 phân tầng `treatment` × `visit`, seed 42.
- Chưa huấn luyện mô hình uplift.

## Rationale and Evidence
G-02.12.26 Mục 2.1: dùng nguồn Hugging Face chính thức, xác minh revision, SHA-256, số dòng, license và trích Diemert et al. (2018, 2021). Đã xác minh revision `2424920019e49d52d72c13ac1143ec5d53af276b`, SHA-256 `2716e1bf0fd157a93b5bf86924d9088419dfbac2022c6cd90030220634f616dc`, 13.979.592 dòng và 16 cột. Tỷ lệ nhóm, outcome, ATE và SMD đã tính trên full dataset; các kiểm tra nhanh/nhóm con dùng sample 10%. Ảnh HTTP 403 cũ hiển thị URL mirror X5 của scikit-uplift, không phải lỗi Criteo.

Dataset card Hugging Face ghi license dữ liệu `CC BY-NC-SA 4.0`; MIT trong `LICENSE` của repository chỉ áp dụng cho code gốc, không áp dụng cho Criteo. Xem [data card Criteo](../data-cards/criteo.md) để biết điều kiện và trích dẫn nguồn.

## Consequences
- Lợi ích: tránh nhầm exposure, tránh overclaim giải thích đặc trưng ẩn danh.
- Hạn chế: conversion hiếm và nhóm control nhỏ hơn treatment; đặc trưng bị ẩn danh. Các nhóm con sample có thể thiếu overlap (ví dụ f1/f2 Q1 không có control; f3 Q2 chỉ 14 control), nên không diễn giải như phát hiện chắc chắn.
- Điều kiện phạm vi trong feedback G-02.12.26 đã đạt trước hạn 08/12/2026; Criteo được giữ làm bộ dữ liệu mở rộng. X5 vẫn là bộ dữ liệu chính.
- MIT trong repository chỉ áp dụng cho code, không áp dụng cho dữ liệu Criteo; dataset card Hugging Face ghi CC BY-NC-SA 4.0.
