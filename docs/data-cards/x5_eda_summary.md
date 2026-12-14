# Báo cáo khám phá sơ bộ bộ dữ liệu X5 RetailHero

**Ngày chạy EDA:** 07/12/2026

**Trạng thái:** EDA hoàn tất; chưa huấn luyện mô hình uplift.

**Căn cứ feedback:** G-24.11.26 Mục 3.3 và 6.3; G-26.11.26 Mục 2; G-02.12.26 Mục 2.2–3; D-005 và D-007.

**Notebook:** [`02_x5_eda.ipynb`](../../lab/notebooks/02_x5_eda.ipynb) · **Data card:** [`x5.md`](x5.md)

> **Kết luận chính:** Trong EDA, tỷ lệ mua nền tăng rõ theo monetary và frequency, còn ATE của liên lạc giảm ở các tứ phân vị cao. Đây là tín hiệu thăm dò phù hợp với giả thuyết “sure things” mà Thầy góp ý: chính sách chỉ dự đoán xác suất mua có thể ưu tiên những khách vốn đã dễ mua, trong khi uplift của liên lạc ở họ thấp hơn. Đây chưa phải kết quả so sánh mô hình hay chính sách.

## 1. Đối chiếu các yêu cầu của Thầy

| Yêu cầu | Kết quả hiện tại | Bằng chứng |
|---|---|---|
| Ghi nguồn X5, ngày tải, tệp gốc và kiểm tra toàn vẹn | Dùng gói tải từ ODS.ai; ghi ngày tải, số dòng và SHA-256 từng CSV | [`x5.md`](x5.md), `data/raw/x5/source_manifest.json` (cục bộ) |
| Chỉ dùng khách có nhãn; tổng hợp giao dịch trước khi cộng tiền | Phân tích 200.039 khách trong `uplift_train`; gom theo hóa đơn rồi theo khách | `x5_quality.csv`; `features.py` |
| Kiểm tra cân bằng, outcome/ATE, dị biệt thăm dò | Đã xuất SMD, kiểm định cân bằng, outcome/ATE và các bảng nhóm con | Các CSV được liệt kê ở Mục 8 |
| Vẽ baseline control cùng ATE theo RFM | Đã vẽ hai bảng con monetary và frequency | `x5_rfm_baseline_ate.png` |
| Kiểm tra rò rỉ thời gian của `first_redeem_date` | Khác biệt tỷ lệ sau cutoff có ý nghĩa; loại các trường `first_redeem` khỏi tập đặc trưng | `x5_first_redeem_audit.csv`; chi tiết ở Mục 6 |
| Quyết định về age/gender | Giữ phân tích nhóm con ở mức thăm dò; D-007 đã **Accepted** (chốt hai cấu hình và chỉ số công bằng định trước) | [D-007](../decisions/D-007-sensitive-features-fairness.md) |

## 2. Nguồn dữ liệu, mẫu và chất lượng

Nguồn là X5 Retail Group (2019), tải gói `retailhero-uplift.zip` từ [trang cuộc thi ODS.ai](https://ods.ai/competitions/x5-retailhero-uplift-modeling/data). Trang nguồn ghi gói dữ liệu 596 MB. Ngày tải được ghi trong data card là 02/12/2026; loader kiểm tra lại checksum ngày 07/12/2026.

| Tệp | Dòng dữ liệu | Vai trò |
|---|---:|---|
| `uplift_train.csv` | 200.039 | Nhãn `treatment_flg` và `target`; đây là mẫu phân tích |
| `clients.csv` | 400.162 | Hồ sơ khách |
| `purchases.csv` | 45.786.568 | Lịch sử giao dịch trước liên lạc |

Loader xác nhận số dòng và SHA-256 từng tệp; các giá trị đầy đủ nằm ở [data card X5](x5.md). ODS.ai không nêu license dataset. Vì vậy không gán MIT cho dữ liệu; MIT trong repository chỉ áp dụng cho code. Dữ liệu không được phân phối lại hoặc commit lên GitHub.

Trong 200.039 khách có nhãn, có 99.981 treatment (49,98%) và 100.058 control (50,02%). Không thiếu `client_id`; 0,464% hồ sơ bị gắn cờ tuổi ngoài khoảng 14–90. Lần chạy này không có khách nào thiếu lịch sử giao dịch trước liên lạc; vì vậy `no_pre_purchase` là hằng số và kiểm định của biến này không xác định.

## 3. Kiểm tra cân bằng trước can thiệp

| Kiểm tra | Kết quả | Diễn giải |
|---|---|---|
| SMD lớn nhất theo trị tuyệt đối | 0,00823 (`tenure_days`) | Nhỏ hơn ngưỡng mô tả 0,10 |
| Gender, Chi-square | p = 0,773 | Không phát hiện khác biệt phân phối |
| Monetary, Kruskal–Wallis | p = 0,0345 | Khác biệt thống kê nhỏ; SMD của monetary chỉ 0,00632 |
| Total units, Kruskal–Wallis | p = 0,0172 | Khác biệt thống kê nhỏ; SMD chỉ 0,00614 |

Các kiểm định trên so sánh hai nhóm và cần được đọc cùng kích thước hiệu ứng. Một vài p-value dưới 0,05 không đồng nghĩa với mất cân bằng thực tiễn lớn; các SMD đều rất nhỏ. `no_pre_purchase` không có phương sai nên không dùng p-value của biến này để kết luận.

![SMD các đặc trưng X5](../../lab/reports/figures/x5_eda/x5_smd.png)

*Hình 1. Chênh lệch trung bình chuẩn hóa của các đặc trưng trước can thiệp.*

## 4. Tỷ lệ kết quả và ATE tổng thể

Outcome `target` ghi nhận khách có mua sau lần liên lạc. Tỷ lệ ở control là 60,328% (KTC 95%: 60,025–60,631%); ở treatment là 63,651% (63,353–63,949%). ATE thô treatment trừ control là **+3,323 điểm phần trăm** (KTC 95%: +2,898 đến +3,748 điểm phần trăm; p < 0,001).

![Tỷ lệ mua theo nhóm X5](../../lab/reports/figures/x5_eda/x5_outcomes.png)

*Hình 2. Tỷ lệ mua sau liên lạc theo nhóm, kèm KTC 95%.*

Đây là hiệu ứng trung bình quan sát trong thử nghiệm X5, chưa phải hiệu quả của mô hình uplift hoặc chính sách nhắm mục tiêu. X5 không cung cấp riêng `visit` hay `spend`; `target` được dùng cho phân tích kết quả và là proxy khi xây dựng lợi nhuận, với chi phí/biên lợi nhuận giả định theo analysis plan.

## 5. Baseline mua hàng và ATE theo RFM

Bảng dưới đây lấy trực tiếp từ `x5_rfm_baseline_ate.csv`. “Baseline control” là tỷ lệ mua của nhóm đối chứng trong từng tứ phân vị; ATE là chênh lệch tỷ lệ treatment − control.

| Đặc trưng | Tứ phân vị | Baseline control | ATE | KTC 95% ATE |
|---|---|---:|---:|---:|
| Monetary | Q1 | 37,22% | +5,23 điểm % | [+4,38; +6,09] |
| Monetary | Q2 | 55,54% | +3,54 điểm % | [+2,67; +4,41] |
| Monetary | Q3 | 68,47% | +2,92 điểm % | [+2,12; +3,73] |
| Monetary | Q4 | 80,38% | +1,04 điểm % | [+0,35; +1,73] |
| Frequency | Q1 | 32,43% | +4,41 điểm % | [+3,60; +5,22] |
| Frequency | Q2 | 53,33% | +4,46 điểm % | [+3,57; +5,34] |
| Frequency | Q3 | 71,15% | +2,42 điểm % | [+1,64; +3,20] |
| Frequency | Q4 | 87,38% | +1,39 điểm % | [+0,81; +1,97] |

![Baseline control và ATE theo RFM](../../lab/reports/figures/x5_eda/x5_rfm_baseline_ate.png)

*Hình 3. Tỷ lệ mua nền của control và ATE theo tứ phân vị monetary/frequency.*

Ở cả hai chiều, tỷ lệ mua nền tăng từ Q1 lên Q4, trong khi ATE giảm ở các nhóm cao. Tín hiệu này ủng hộ **giả thuyết thăm dò** rằng mô hình propensity có thể ưu tiên “sure things”; cần kiểm định bằng so sánh chính sách trên tập đánh giá đã khóa, không kết luận từ EDA.

## 6. Dị biệt thăm dò và rủi ro thời gian

### 6.1. Age/gender và công bằng

ATE nhóm con khác nhau theo age và gender. Ví dụ, ATE ở nhóm 55–90 tuổi là +4,82 điểm phần trăm; hệ số tương tác của nhóm này so với nhóm tuổi tham chiếu là +3,43 điểm phần trăm (p < 0,001). Interaction với một mức gender cũng có p < 0,05. Đây là kết quả thăm dò nhiều phép kiểm định, không dùng làm quy tắc nhắm mục tiêu theo thuộc tính được bảo vệ.

Theo chốt của Thầy tại G-10.12.26 Mục 4.3, D-007 đã chuyển sang **Accepted**: cấu hình chính loại `age`/`gender`; cấu hình đối chiếu (chỉ trên X5) bổ sung `gender` và `age` theo khoảng để đo độ nhạy và "cái giá của công bằng" kèm paired bootstrap trên tập test khóa, đồng thời báo cáo hai chỉ số công bằng định trước cho cả hai cấu hình tại mỗi mức ngân sách $k$. Việc này được thực hiện ở giai đoạn mô hình hóa sau khi khóa `analysis_plan.md` v2.8.

![ATE thăm dò theo nhóm con X5](../../lab/reports/figures/x5_eda/x5_subgroup_forest.png)

*Hình 4. ATE theo nhóm con; kết quả mang tính khám phá, không dùng p-value để chọn biến.*

### 6.2. Kiểm tra `first_redeem_date`

Cutoff là thời điểm giao dịch cuối cùng trong `purchases`: **2019-03-18 23:40:03**. Tỷ lệ có `first_redeem_date` sau cutoff là 11,492% ở treatment và 11,104% ở control; chênh lệch **+0,389 điểm phần trăm** (KTC 95%: +0,111 đến +0,666; p = 0,0060).

Theo quy tắc Thầy hướng dẫn, khác biệt có ý nghĩa cho thấy biến có thể chứa thông tin hậu can thiệp. Pipeline vì vậy **loại `first_redeem_date` và không tạo các biến phái sinh từ ngày này làm đặc trưng**. Bảng audit: [`x5_first_redeem_audit.csv`](../../lab/reports/tables/x5_eda/x5_first_redeem_audit.csv).

## 7. Chia mẫu và quyết định phân tích

| Phần | Số khách | Tỷ lệ treatment | Tỷ lệ outcome |
|---|---:|---:|---:|
| Train | 120.023 | 49,980% | 61,989% |
| Validation | 40.008 | 49,983% | 61,988% |
| Test | 40.008 | 49,980% | 61,990% |

Chia 60/20/20 phân tầng theo `treatment` × `target`, seed 42. Chưa huấn luyện mô hình; tập test chưa được dùng để chọn mô hình.

| Quyết định | Căn cứ EDA/feedback |
|---|---|
| X5 là dataset chính cho RQ1/RQ2 | Có lịch sử mua trước liên lạc, 200.039 khách có nhãn và mức đáp ứng dị biệt theo RFM |
| Outcome phân tích là `target` | Bộ dữ liệu không tách visit/conversion/spend |
| Không dùng `first_redeem_date` làm feature | Chênh lệch tỷ lệ hậu-cutoff có ý nghĩa thống kê |
| Giữ giả thuyết propensity có thể chọn “sure things” | Baseline tăng cùng monetary/frequency trong khi ATE giảm; giả thuyết cần kiểm định trên test |
| Age/gender fairness | D-007 đã Accepted (cấu hình chính không `age`/`gender`, cấu hình đối chiếu đo độ nhạy trên X5) |

## 8. Đầu ra và giới hạn

Các bảng nằm ở `lab/reports/tables/x5_eda/`: quality, group distribution, SMD, balance tests, outcomes, ATE, RFM baseline/ATE, subgroup ATE, interaction tests, first-redeem audit và split summary. Hình nằm ở `lab/reports/figures/x5_eda/`.

EDA này không đánh giá Qini/AUUC hay lợi nhuận của chính sách. Chi phí liên lạc, ưu đãi và biên lợi nhuận chưa quan sát từ bộ X5; các giá trị đó phải được xem là giả định trong phân tích độ nhạy. ODS.ai không công bố license dataset; không phân phối lại dữ liệu. Nguồn, ngày tải và checksum được ghi riêng trong [data card X5](x5.md).
