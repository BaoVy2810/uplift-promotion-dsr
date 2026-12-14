# Báo cáo khám phá sơ bộ bộ dữ liệu Criteo Uplift

**Ngày tải và chạy EDA:** 07/12/2026 (cập nhật chia nhóm dị biệt theo giá trị ngày 14/12/2026)

**Trạng thái:** Đã tải và xác minh Criteo v2.1; EDA cập nhật hoàn tất theo G-10.12.26 Mục 4.2; chưa huấn luyện mô hình uplift.

**Căn cứ feedback:** G-24.11.26 Mục 3.3; G-26.11.26 Mục 4.3; G-02.12.26 Mục 2.1; G-10.12.26 Mục 4.2; D-006.

**Notebook:** [`03_criteo_eda.ipynb`](../../lab/notebooks/03_criteo_eda.ipynb) · **Data card:** [`criteo.md`](criteo.md)

> **Kết luận chính:** Đã tải được bản Criteo v2.1 từ dataset chính thức của Criteo trên Hugging Face. Tỷ lệ nhóm, outcome, ATE và SMD bên dưới được tính trên toàn bộ **13.979.592** dòng bằng DuckDB; các kiểm định nhanh và dị biệt theo tứ phân vị dùng mẫu phân tầng 10%. ITT được định nghĩa bằng `treatment`; `exposure` không thay thế biến can thiệp. EDA chưa huấn luyện hoặc so sánh mô hình uplift.

## 1. Đối chiếu yêu cầu của Thầy

| Yêu cầu | Trạng thái và cách thực hiện | Bằng chứng |
|---|---|---|
| Tải Criteo từ nguồn chính thức | Hoàn tất từ Hugging Face; revision, SHA-256, dung lượng, ngày tải được ghi trong manifest | `data/raw/criteo/source_manifest.json` (cục bộ) |
| Xác minh bản v2.1 | 13.979.592 dòng, đúng 16 cột `f0`–`f11`, `treatment`, `conversion`, `visit`, `exposure`; không có dòng thiếu | `criteo_quality.csv`, Parquet và loader |
| Dùng full file cho các tổng hợp cần thiết | Tỷ lệ nhóm, outcome, ATE, SMD lấy từ full Parquet bằng DuckDB | Các bảng scope `full_dataset` ở Mục 8 |
| Dùng sample 10% cho biểu đồ/thử nhanh | Mẫu phân tầng `treatment` × `visit`, 1.397.962 dòng; kiểm định cân bằng và nhóm con gắn nhãn riêng | Các bảng scope `stratified_10pct_sample` |
| Chốt ITT và tránh diễn giải sai đặc trưng | Dùng `treatment`; không dùng `exposure` làm $T$; không dùng SHAP để giải nghĩa f0–f11 | Mục 5–7 và D-006 |

## 2. Nguồn, phiên bản và giấy phép

Dữ liệu lấy từ [Criteo Uplift Prediction trên Hugging Face](https://huggingface.co/datasets/criteo/criteo-uplift), do tài khoản Criteo phát hành. Tệp sử dụng là `criteo-research-uplift-v2.1.csv.gz`.

| Thuộc tính kiểm tra | Giá trị |
|---|---|
| Revision Hugging Face | `2424920019e49d52d72c13ac1143ec5d53af276b` |
| SHA-256 của CSV.GZ | `2716e1bf0fd157a93b5bf86924d9088419dfbac2022c6cd90030220634f616dc` |
| Dung lượng | 311.422.618 byte |
| Số dòng và cột | 13.979.592 dòng; 16 cột |
| License ghi trên dataset card | CC BY-NC-SA 4.0 |

License dữ liệu Criteo yêu cầu ghi công, giới hạn sử dụng phi thương mại và áp dụng cùng license khi phân phối bản phái sinh. MIT trong `LICENSE` của repository chỉ áp dụng cho code gốc, không áp dụng cho dataset. CSV và Parquet được giữ cục bộ, không commit. Tệp benchmark được mô tả cùng nghiên cứu của Diemert et al. (2018; bản mở rộng 2021); trích dẫn và điều khoản được ghi trong [data card](criteo.md).

## 3. Quy mô, phân nhóm và chất lượng

| Chỉ số trên full dataset | Giá trị |
|---|---:|
| Tổng số dòng | 13.979.592 |
| Treatment | 11.882.655 (85,000%) |
| Control | 2.096.937 (15,000%) |
| Tỷ lệ `exposure` | 3,063% |
| Tỷ lệ `visit` | 4,699% |
| Tỷ lệ `conversion` | 0,292% |
| Dòng có thiếu dữ liệu | 0 |

Mẫu EDA phân tầng theo `treatment` × `visit` có 1.397.962 dòng (xấp xỉ 10%); đây không phải cơ sở cho các ATE/SMD tổng thể trong báo cáo. Bảng `criteo_quality.csv` ghi phạm vi từng chỉ số ở cột `analysis_scope`.

## 4. Cân bằng đặc trưng trước can thiệp

SMD được tính trên full dataset cho cả 12 đặc trưng. $|SMD|$ lớn nhất là **0,04884** (`f3`); mọi giá trị đều thấp hơn ngưỡng mô tả 0,10. Đây là đánh giá kích thước mất cân bằng, không chứng minh tất cả khác biệt bằng không.

Các kiểm định Kruskal–Wallis dưới đây chạy trên sample 10%. Có khác biệt thống kê với `f1` và `f3`–`f11` (10/12 đặc trưng, p < 0,05); `f0` và `f2` không có bằng chứng khác biệt ở ngưỡng này. Với cỡ mẫu lớn, p-value nhỏ có thể đi kèm SMD nhỏ; vì vậy báo cáo cả hai, không kết luận mất cân bằng thực tiễn lớn chỉ từ p-value.

![SMD 12 đặc trưng Criteo](../../lab/reports/figures/criteo_eda/criteo_smd.png)

*Hình 1. SMD theo 12 đặc trưng ẩn danh, tính trên toàn bộ dataset.*

## 5. Outcome và ATE ITT trên toàn bộ dataset

Can thiệp được định nghĩa theo phân công `treatment` (tham gia đấu giá RTB so với bị ngăn nhắm quảng cáo). `exposure` phản ánh thắng đấu giá, chịu ảnh hưởng của cơ chế bidding nên không được dùng làm treatment ITT.

| Outcome | Control, n = 2.096.937 | Treatment, n = 11.882.655 | ATE treatment − control (KTC 95%) |
|---|---:|---:|---:|
| `visit` | 3,820% [3,794%; 3,846%] | 4,854% [4,842%; 4,866%] | **+1,034 điểm %** [+1,006; +1,063] |
| `conversion` | 0,194% [0,188%; 0,200%] | 0,309% [0,306%; 0,312%] | **+0,115 điểm %** [+0,109; +0,122] |

Cả hai ATE đều có p < 0,001 theo ước lượng sai số chuẩn Neyman. Đây là chênh lệch trung bình trong dữ liệu thử nghiệm, không phải hiệu quả mô hình. `visit` là outcome dày hơn cho so sánh phương pháp RQ2; `conversion` dùng để tính lợi nhuận quan sát RQ1 theo các giả định chi phí đã đăng ký.

![Tỷ lệ visit Criteo theo nhóm](../../lab/reports/figures/criteo_eda/criteo_visit.png)

*Hình 2. Tỷ lệ visit và KTC 95% theo nhóm, tổng hợp từ full dataset.*

![Tỷ lệ conversion Criteo theo nhóm](../../lab/reports/figures/criteo_eda/criteo_conversion.png)

*Hình 3. Tỷ lệ conversion và KTC 95% theo nhóm, tổng hợp từ full dataset.*

## 6. Dị biệt thăm dò theo giá trị f0–f3

Các bảng nhóm con và tương tác HC1 dùng sample 10%. Các biến `f0`–`f11` bị ẩn danh, nên không gán ý nghĩa hành vi/marketing và không dùng SHAP để diễn giải.

**Sửa lỗi chia nhóm (G-10.12.26 Mục 4.2):** Kiểm tra trên sample cho thấy các biến có tỷ lệ trùng giá trị rất cao (`f1` có 33 giá trị phân biệt, giá trị phổ biến nhất chiếm **98,76%**; `f3` có 395 giá trị phân biệt, giá trị phổ biến nhất chiếm **81,84%**; `f2` chiếm **52,23%**; `f0` chiếm **26,50%**) trong khi thứ tự dòng gắn với khối `treatment`. Vì vậy, bảng này bỏ cách chia `rank(method="first")` và chuyển sang chia nhóm theo **giá trị thực** trên dữ liệu gộp (giá trị bằng nhau luôn cùng nhóm; giá trị chiếm $>25\%$ số dòng tách thành một nhóm riêng và chấp nhận ít hơn 4 nhóm).

Kết quả kiểm tra nhanh cho thấy mọi nhóm con đều duy trì tỷ lệ đối chứng quanh mức thiết kế 15% (từ **12,25%** đến **15,46%**), không còn hiện tượng thiếu overlap giả:
- `f0` (4 nhóm Q1–Q4): ATE `visit` cao nhất ở Q2 (**+3,54 điểm %**), các nhóm còn lại từ +0,08 đến +0,21 điểm %.
- `f1` (2 nhóm Q1–Q2): Q1 (`= 10,06`, 98,76% mẫu) đạt ATE +0,88 điểm %; Q2 (`> 10,06`, 1,24% mẫu, 2.125 control) đạt **+10,14 điểm %**.
- `f2` (3 nhóm Q1–Q3): Q1 (`= 8,21`, 52,23% mẫu) đạt +0,05 điểm %; Q2 đạt **+3,34 điểm %**; Q3 đạt +0,49 điểm %.
- `f3` (2 nhóm Q1–Q2): Q1 (`< 4,68`, 18,16% mẫu, 35.490 control) đạt **+4,39 điểm %**; Q2 (`= 4,68`, 81,84% mẫu) đạt +0,17 điểm %.

Các hệ số/p-value trên là phân tích khám phá nhiều phép so sánh, không dùng để chọn biến hoặc đưa ra chính sách nhắm mục tiêu.

![ATE visit theo giá trị đặc trưng f0–f3](../../lab/reports/figures/criteo_eda/criteo_subgroup_forest.png)

*Hình 4. ATE visit theo nhóm giá trị đặc trưng ẩn danh (chia theo giá trị thực, cô lập giá trị >25%); sample 10%, kết quả thăm dò.*

## 7. Hệ quả cho thiết kế nghiên cứu

| Thành phần | Quyết định |
|---|---|
| Treatment | `treatment` theo ITT; không dùng `exposure` làm $T$ |
| RQ2 | `visit` làm outcome dày hơn để so sánh phương pháp uplift |
| RQ1 | `conversion` cho lợi nhuận quan sát; chi phí quảng cáo và ưu đãi là giả định cần phân tích độ nhạy |
| Transformed outcome | Với $P(T=1) \approx 0,85$, dùng dạng có trọng số theo $e(X)$; $Z$ liên tục nên dùng hồi quy, không dùng công thức nhị phân cân bằng $P(T=1)=0,5$ (Athey & Imbens, 2016) |
| Giải thích đặc trưng | Không diễn giải hành vi hoặc dùng SHAP cho f0–f11 |
| Giai đoạn hiện tại | Chỉ EDA; chưa huấn luyện mô hình uplift |

Đã đạt điều kiện tải/xác minh Criteo trước hạn 08/12 nêu trong feedback G-02.12.26. Criteo có thể được giữ làm bộ dữ liệu mở rộng theo D-006. Đây không làm thay đổi hướng dùng X5 làm bộ dữ liệu chính.

## 8. Chia mẫu và đầu ra

Tóm tắt chia 60/20/20 dưới đây áp dụng cho sample EDA 10%, không phải phân chia cuối cùng cho mô hình trên full dataset.

| Phần | Số dòng | Tỷ lệ treatment | Tỷ lệ visit |
|---|---:|---:|---:|
| Train | 838.777 | 85,000% | 4,699% |
| Validation | 279.592 | 85,000% | 4,699% |
| Test | 279.593 | 85,000% | 4,699% |

CSV nằm trong `lab/reports/tables/criteo_eda/`: `criteo_quality.csv`, `criteo_group_distribution.csv`, `criteo_smd.csv`, `criteo_balance_tests.csv`, `criteo_outcomes_by_group.csv`, `criteo_ate.csv`, `criteo_feature_ties.csv`, `criteo_subgroup_ate.csv`, `criteo_interaction_tests.csv`, `criteo_split_summary.csv`. Mỗi bảng có `analysis_scope` để phân biệt `full_dataset` và `stratified_10pct_sample`.

## 9. Giới hạn

- Tỷ lệ control khoảng 15%, còn conversion hiếm; các bất định tương đối của conversion cao hơn `visit` dù cỡ mẫu tổng lớn.
- Đặc trưng ẩn danh không hỗ trợ giải thích hành vi khách hàng.
- Dataset ghép nhiều thử nghiệm incrementality; khả năng khái quát và các giả định nhân quả cần được thảo luận.
- Kết quả EDA không thay thế đánh giá Qini/AUUC, calibration uplift theo decile, lợi nhuận quan sát theo ngân sách, hay so sánh mô hình trên holdout.
- Tệp dữ liệu dùng license CC BY-NC-SA 4.0; không commit hoặc phân phối lại CSV/Parquet.
