# Kế hoạch phân tích thực nghiệm trước khi mô hình hóa (Pre-Analysis Plan)

**Dự án:** Cá nhân hóa khuyến mãi dựa trên mô hình Uplift trong Thương mại điện tử theo tiếp cận Khoa học thiết kế (DSR)  
**Tài liệu:** `docs/analysis_plan.md`  
**Phiên bản:** v2.7 | **Ngày cập nhật:** 07/12/2026
**Trạng thái:** Bản v2.6 được Thầy duyệt có điều kiện ngày 02/12/2026; phần bổ sung dữ liệu/EDA v2.7 cập nhật ngày 07/12/2026. Chưa huấn luyện mô hình uplift. Chỉ bắt đầu giai đoạn mô hình từ 14/12/2026 sau khi em rà soát và commit bản v2.7 theo góp ý của Thầy.
**Căn cứ:** Ý kiến hướng dẫn của Thầy G-24.11.26 (Mục 3, Mục 4) và G-26.11.26 (Mục 2-5); Decision Log D-001; Notebook `01_hillstrom_eda.ipynb`

---

## 1. Mục tiêu và Nguyên tắc nghiêm ngặt (Preregistration Principle)

Theo chuẩn mực nghiên cứu thực nghiệm và suy luận nhân quả (Kohavi et al., 2020), kế hoạch phân tích này được thiết lập và **commit có dấu thời gian** lên Git repository trước khi huấn luyện bất kỳ mô hình uplift nào.

Mục tiêu cốt lõi:
1. Cố định các quyết định phân tích (chiến lược chia dữ liệu, tham số chi phí, công thức đo lường lợi nhuận quan sát, các mức ngân sách, chính sách so sánh) nhằm giảm rủi ro thiên lệch chọn lọc sau thực nghiệm (post-hoc selection bias, p-hacking).
2. Trả lời trực tiếp các câu hỏi nghiên cứu của khóa luận:
   - **RQ1:** Trong cùng ràng buộc ngân sách và ở các cấu trúc chi phí khác nhau, chính sách nhắm mục tiêu nào (ngẫu nhiên, propensity, uplift, uplift có tính lợi nhuận) tạo ra chuyển đổi và lợi nhuận gia tăng quan sát được cao nhất?
   - **RQ1 bổ sung:** Chính sách xếp hạng theo uplift của biến đại diện (proxy) `visit` có mang lại lợi nhuận gia tăng thực tế trên `conversion` và `spend` hay không?
   - **RQ2:** Các phương pháp ước lượng uplift khác nhau thế nào về hiệu quả và độ ổn định trên các bộ dữ liệu có cấu trúc khác nhau? Đặc trưng hành vi nào giải thích mức độ đáp ứng với khuyến mãi?
   - **RQ3:** Artefact hỗ trợ ra quyết định khuyến mãi cá nhân hóa có hữu ích, dễ sử dụng và đáng tin cậy đối với chuyên gia marketing/thương mại điện tử không; những nguyên tắc thiết kế nào có thể rút ra từ đánh giá đó?

### 1.1. Đánh giá artefact cho RQ3 (Giai đoạn triển khai, chưa thực hiện)
- **Đối tượng/địa điểm đánh giá:** chuyên gia marketing và thương mại điện tử; tập trung vào khu vực quản trị `/admin` theo G-24.11.26 Mục 5.1. Cửa hàng `/store` chỉ cung cấp bối cảnh mô phỏng cần thiết.
- **Nội dung đánh giá:** mức hữu ích cho quyết định chiến dịch, mức dễ hoàn thành tác vụ, độ tin cậy/khả năng hiểu các khuyến nghị và giới hạn của dashboard.
- **Người tham gia/phương pháp:** dự kiến 8–15 chuyên gia marketing, vận hành thương mại điện tử hoặc phân tích dữ liệu; đánh giá qua kịch bản tác vụ.
- **Bằng chứng cần thu:** hoàn thành các tác vụ mô phỏng (tạo chiến dịch, đặt ngân sách/chi phí, chọn chính sách, đọc kết quả), bảng hỏi System Usability Scale (SUS), thang đo tính hữu ích/tính dễ sử dụng theo TAM và phỏng vấn ngắn.
- **Báo cáo:** tổng hợp kết quả định lượng và định tính để đánh giá tính hữu ích, dễ sử dụng, độ tin cậy và rút ra nguyên tắc thiết kế; nêu giới hạn mẫu nhỏ. Không suy rộng đánh giá chuyên gia thành hiệu quả nhân quả của chính sách.
- **Trạng thái:** chưa xây dựng/đánh giá artefact trong giai đoạn EDA; hoàn thiện prototype, kịch bản và biểu mẫu trước khi tuyển người tham gia.

---

## 2. Thiết kế dữ liệu và Chiến lược Phân chia tập mẫu (Data Protocol)

### 2.1. Cặp so sánh và Biến mục tiêu cho bộ dữ liệu Hillstrom (theo D-001)
- **Tổng quy mô mẫu:** 64.000 khách hàng.
- **Cặp so sánh chính (Primary Pair):** Email hàng nam so với đối chứng (`men vs control`, tổng $N = 42.613$).  
  *Lý do học thuật:* Nhóm email nam ghi nhận nhiều sự kiện chuyển đổi hơn (267 đơn mua so với 189 đơn ở email nữ), giúp các ước lượng thống kê ổn định hơn với cùng quy mô mẫu.
- **Cặp so sánh phụ (Robustness Check):** Email hàng nữ so với đối chứng (`women vs control`, $N = 42.693$) được chạy và báo cáo đầy đủ để kiểm tra tính khái quát, tránh thiên lệch chọn kết quả tốt.
- **Phân định vai trò biến kết quả:**
  - *Biến mục tiêu cho RQ2 (Phương pháp & độ ổn định):* `visit` (khoảng 2.262 lượt ở nhóm đối chứng trong 21.306 khách; khoảng 9.394 lượt trên toàn bộ mẫu), cung cấp nhãn dày hơn `conversion`. Số liệu cần lấy từ bảng kết quả Hillstrom, không ghi chép tay.
  - *Biến mục tiêu cho RQ1 (Hiệu quả kinh tế & lợi nhuận):* `conversion` (tỷ lệ 0,90%) và `spend` (doanh số thực tế).

### 2.2. Chiến lược chia dữ liệu: Cross-Fitting cho Hillstrom (Chernozhukov et al., 2018)
Do tỷ lệ mua hàng trên Hillstrom chỉ đạt 0,57% ở nhóm đối chứng, nếu chia tập test cố định 20% thì nhóm đối chứng trong test chỉ có khoảng 24 đơn mua. Điều này khiến khoảng tin cậy của Qini và lợi nhuận trên conversion quá rộng, làm giảm lực thống kê của RQ1.

Do đó, nghiên cứu áp dụng chiến lược phân chia phân định theo từng bộ dữ liệu:
1. **Đối với bộ dữ liệu Hillstrom:**
   - Sử dụng phương pháp **$K$-Fold Cross-Fitting** (Chernozhukov et al., 2018) với $K = 5$ phần.
   - Dữ liệu được chia thành 5 folds phân tầng 2 chiều theo `treatment` và `visit`. Mỗi lần lặp, mô hình được huấn luyện trên 4 folds và dự đoán điểm ngoài mẫu (out-of-fold scoring) trên fold còn lại.
   - Nhờ đó, toàn bộ 42.613 khách hàng đều có điểm dự đoán ngoài mẫu (out-of-sample) hợp lệ để đánh giá trên cỡ mẫu tối đa.
   - Quy trình cross-fitting được **lặp lại trên 5 random seeds** (`SEED` $\in \{42, 101, 202, 303, 404\}$). Độ dao động giữa các lần lặp cung cấp bằng chứng định lượng về độ ổn định cho RQ2.
   - Siêu tham số của mô hình được cố định trước hoặc tinh chỉnh bằng cross-validation lồng bên trong (nested CV trên tập huấn luyện của từng fold).
2. **Đối với bộ dữ liệu X5 RetailHero (bộ dữ liệu chính):**
   - Chỉ dùng 200.039 khách có nhãn. Đặc trưng chỉ tính từ lịch sử mua trước thời điểm liên lạc, tổng hợp bằng DuckDB/Polars trên Parquet.
   - Do có quy mô lớn (200.039 khách hàng có nhãn và 45,8 triệu dòng lịch sử), áp dụng quy trình chia cố định: 60% Train, 20% Validation (tinh chỉnh siêu tham số), 20% Test (khóa kín, chỉ mở 1 lần duy nhất khi đánh giá), phân tầng `treatment_flg` × `target`, seed 42.
   - Biến kết quả: `target` (mua sau liên lạc) cho cả RQ2 và RQ1. SHAP hành vi được phép trên X5.
3. **Đối với bộ dữ liệu Criteo Uplift (mở rộng và độ ổn định):**
   - Can thiệp ITT: cột `treatment` (tham gia đấu giá / không bị ngăn nhắm). Không dùng `exposure` làm biến can thiệp.
   - RQ2 dùng `visit`; RQ1 đánh giá $\Pi(S)$ trên `conversion`.
   - Chia cố định 60/20/20 phân tầng `treatment` × `visit`, seed 42. EDA được phép chạy trên bản 10% hoặc mẫu phân tầng; đánh giá mô hình sau này trên file đầy đủ cùng schema.
   - Không dùng SHAP để diễn giải 12 đặc trưng ẩn danh. Phần “đặc trưng hành vi nào giải thích đáp ứng” của RQ2 chỉ trả lời bằng X5 và Hillstrom.
   - $P(T=1)\approx 0,85$: Class Transformation bắt buộc dùng dạng có trọng số theo $e(X)$.

---

## 3. Các mô hình và Phương pháp ước lượng

### 3.1. Nhóm Baselines
1. **Random Targeting (Chính sách ngẫu nhiên):** Chọn ngẫu nhiên khách hàng theo tỷ lệ ngân sách.
2. **Propensity Targeting (Chính sách phản hồi mua hàng):** Huấn luyện mô hình phân loại dự đoán xác suất $P(Y=1 | X, T=1)$ **trên nhóm nhận email ($T=1$)** bằng LightGBM. Xếp hạng khách hàng theo điểm xác suất giảm dần (mô phỏng cách làm truyền thống của doanh nghiệp).

### 3.2. Nhóm Uplift Modeling (Ước lượng CATE: $\tau(X) = E[Y|X, T=1] - E[Y|X, T=0]$)
1. **S-Learner (Single Model):** Huấn luyện 1 mô hình LightGBM trên toàn bộ tập dữ liệu với đặc trưng $X$ và biến can thiệp $T$. Điểm uplift: $\hat{\tau}(X) = \hat{\mu}(X, 1) - \hat{\mu}(X, 0)$.
2. **T-Learner (Two Models):** Huấn luyện 2 mô hình độc lập $\hat{\mu}_1(X)$ trên $T=1$ và $\hat{\mu}_0(X)$ trên $T=0$. Điểm uplift: $\hat{\tau}(X) = \hat{\mu}_1(X) - \hat{\mu}_0(X)$.
3. **X-Learner (Künzel et al., 2019):** Mô hình hai giai đoạn với hàm trọng số propensity score weighting, thích hợp khi có sự chênh lệch phân tán tín hiệu.
4. **Transformed outcome (Athey & Imbens, 2016):**
   - Với Hillstrom, biến đổi nhị phân chỉ có dạng đơn giản $Z_i = Y_iT_i + (1-Y_i)(1-T_i)$ khi xác suất phân nhóm $P(T=1)=0,5$. Mô hình hóa $Z$ khi đó là bài toán phân loại.
   - Với xác suất can thiệp không bằng 0,5, dùng transformed outcome tổng quát $Z_i=Y_i\frac{T_i-e(X_i)}{e(X_i)(1-e(X_i))}$. Vì $Z$ liên tục, learner phải là mô hình hồi quy; không gọi đây là Class Transformation của Lai. Criteo có $P(T=1)\approx0,85$ nên dùng dạng tổng quát nếu bộ dữ liệu được giữ trong phạm vi.
5. **Causal Forest (Wager & Athey, 2018):** Rừng ngẫu nhiên nhân quả (qua EconML / CausalML) ước lượng phi tham số CATE.

### 3.3. Hiệu chỉnh xác suất và kiểm tra uplift theo nhóm điểm
- Reliability diagram/calibration curve chỉ áp dụng cho xác suất phản hồi dự đoán $p_T(X)$; nếu cần hiệu chỉnh, fit Isotonic Regression hoặc Platt Scaling trên dự đoán ngoài mẫu của validation.
- Không tuyên bố calibration cá nhân cho $\tau(X)$ vì không quan sát được uplift thật của từng khách. Xếp khách theo $\hat\tau$, chia thành 10 deciles, rồi so sánh uplift dự đoán trung bình với chênh lệch outcome quan sát giữa treatment và control trong từng decile. Báo cáo sai số/độ bất định, không xem chênh lệch này là nhãn cá nhân.

---

## 4. Mô hình Kinh tế và Bốn Chính sách Nhắm mục tiêu (Targeting Policies)

### 4.1. Công thức Lợi nhuận Kỳ vọng (Dùng để Xếp hạng ở Policy 4)
Theo khung lý thuyết của Haupt & Lessmann (2022) và Verbeke et al. (2023):
- $c$: Chi phí tiếp cận mỗi khách được chọn (gửi email, SMS, quảng cáo). Phát sinh cho mọi khách được chọn.
- $\delta$: Chi phí ưu đãi thực tế trên mỗi đơn hàng thành công có áp dụng khuyến mãi (tiền giảm giá, freeship). Chỉ phát sinh khi khách mua hàng dưới điều kiện can thiệp.
- $m$: Biên lợi nhuận gộp mỗi đơn hàng (trước khi trừ ưu đãi $\delta$).

Lợi nhuận gia tăng kỳ vọng của khách hàng $i$:
$$\Delta \hat{\Pi}(i) = \hat{\tau}(i) \cdot m - \delta \cdot \hat{p}_T(i) - c$$

*Lưu ý phương pháp luận:* $\Delta \hat{\Pi}(i)$ **CHỈ dùng để xếp hạng ưu tiên** khách hàng trong Policy 4. Tuyệt đối không dùng tổng các giá trị dự đoán này để đánh giá hiệu quả của chính sách (tránh sai lầm tự đánh giá chính mình).

Điểm xếp hạng phải là out-of-sample: Hillstrom dùng cross-fitting để mỗi khách được chấm bởi mô hình không huấn luyện trên chính khách đó; X5 dùng mô hình/siêu tham số đã khóa trước khi mở test. Nhờ vậy việc chọn $S$ không dựa trên chính $T,Y$ trong tập đánh giá, giữ cơ sở cho so sánh treatment-control ngẫu nhiên trong $S$ và ước lượng $\Pi(S)$.

### 4.2. Bốn Chính sách Nhắm mục tiêu So sánh
1. **Policy 1 - Ngẫu nhiên (Random):** Xếp ngẫu nhiên danh sách khách hàng.
2. **Policy 2 - Thiên hướng mua (Propensity-based):** Xếp hạng giảm dần theo $\hat{p}_T(i)$.
3. **Policy 3 - Hiệu ứng gia tăng (Conventional Uplift):** Xếp hạng giảm dần theo $\hat{\tau}(i)$.
4. **Policy 4 - Uplift tối ưu lợi nhuận (Profit-driven Uplift):** Xếp hạng giảm dần theo $\Delta \hat{\Pi}(i)$.  
   *Cơ chế dừng ở ngưỡng (Threshold cutoff):* Nếu ngân sách cho phép chọn tỷ lệ $k$, nhưng số khách hàng có $\Delta \hat{\Pi}(i) > 0$ ít hơn chỉ tiêu ngân sách, chính sách 4 **phải dừng lại ở ngưỡng $\Delta \hat{\Pi}(i) = 0$**, không tiếp tục chọn các khách hàng gây lỗ kỳ vọng.

---

## 5. Đánh giá Khách quan bằng Kết quả Quan sát Thực tế (Observed Profit Evaluation)

Theo chỉ dẫn của Thầy (G-24.11.26 Mục 4.1), mọi chính sách đều phải được đánh giá dựa trên **kết quả quan sát thực nghiệm** trên tập mẫu kiểm tra.

### 5.1. Công thức Lợi nhuận Gia tăng Quan sát được ($\Pi(S)$)
Với tập $S$ gồm top $k$ khách hàng được lựa chọn bởi một chính sách bất kỳ:
Trong $S$, nhờ thử nghiệm ngẫu nhiên, ta có cả khách hàng thuộc nhóm nhận can thiệp ($T=1$) và nhóm đối chứng ($T=0$). Gọi $r_T(S)$ và $r_C(S)$ là tỷ lệ mua hàng quan sát được của hai nhóm trong $S$:

$$\Pi(S) = |S| \times \left[ \left( r_T(S) - r_C(S) \right) \cdot m - \delta \cdot r_T(S) - c \right]$$

Với biến chi tiêu liên tục (`spend`), thay tỷ lệ mua bằng chi tiêu trung bình quan sát được $\bar{s}_T(S), \bar{s}_C(S)$, thay $m$ bằng tỷ suất lợi nhuận biên $g$ và $\delta$ bằng tỷ lệ chiết khấu $d$:

$$\Pi_{spend}(S) = |S| \times \left[ g \cdot \left( \bar{s}_T(S) - \bar{s}_C(S) \right) - d \cdot \bar{s}_T(S) - c \right]$$

Đây là ước lượng không chệch (unbiased estimator) của lợi nhuận gia tăng thực tế nếu doanh nghiệp triển khai chính sách cho toàn bộ tệp $S$.

### 5.2. Các chỉ số đánh giá khác
1. **Đường cong Qini và Hệ số Qini chuẩn hóa:** Đo lường chuyển đổi gia tăng tích lũy.
2. **Diện tích dưới đường cong Uplift (AUUC):** Năng lực phân tách tổng thể.
3. **Uplift tại phân vị cố định (Uplift@k%):** $k \in \{5\%, 10\%, 20\%, 30\%, 50\%\}$.
4. **Bootstrap ghép cặp (Paired Bootstrap):** Thực hiện 1.000 lần lấy mẫu lại có lặp lại trên cùng tập khách hàng để tính khoảng tin cậy 95% và kiểm định chênh lệch lợi nhuận giữa các chính sách.

### 5.3. Ma trận Phân tích Độ nhạy (Sensitivity Analysis Grid)
- $m = 10.0$ (hoặc giá trị đơn hàng trung bình từ `spend`).
- Chi phí tiếp cận: $c \in \{0.01, 0.05, 0.1, 0.5\}$.
- Chi phí ưu đãi: lưới chung $\delta \in \{0.0, 1.0, 2.0, 3.0, 5.0\}$; riêng X5 bổ sung $\delta \in \{0.25,0.50,0.75\}$ để khảo sát vùng hòa vốn đã gợi ra từ EDA.
- Các mức ngân sách: Cutoff $k \in \{5\%, 10\%, 20\%, 30\%, 40\%, 50\%, 100\%\}$.
- Với X5, dùng EDA làm phép kiểm tra sơ bộ: $\delta^*=(\tau m-c)/p_T\approx(0.0332\times10-0.01)/0.6365\approx0.51$. Đây là giá trị tham khảo để chọn lưới độ nhạy, không phải kết quả mô hình. Khi $c=0.5$, lợi nhuận trung bình theo giả định này âm ngay cả tại $\delta=0$.

### 5.4. Giả thuyết thăm dò sau EDA X5
EDA cho thấy tỷ lệ mua nền tăng theo monetary/frequency trong khi ATE giảm ở các tứ phân vị cao. Vì đây là phân tích thăm dò với nhiều phép so sánh, ghi nhận trước mô hình hóa giả thuyết rằng chính sách propensity có thể ưu tiên nhóm “sure things” và kém chính sách uplift về lợi nhuận quan sát. Đây là giả thuyết cần kiểm định trên tập đánh giá đã khóa, không phải kết luận từ EDA.

### 5.5. Độ nhạy khi loại thuộc tính nhạy cảm
Theo D-007 (đề xuất), so sánh hai cấu hình X5: mô hình có `age`/`gender` và mô hình loại cả hai. Báo cáo chênh lệch lợi nhuận quan sát cùng chỉ số công bằng phù hợp; cấu hình chính vẫn phải nhất quán với cam kết không dùng thuộc tính nhạy cảm để nhắm mục tiêu. Chốt thiết kế trước khi huấn luyện.

### 5.6. Phạm vi Criteo
Criteo đã được tải và xác minh từ Hugging Face ngày 07/12/2026, trước hạn 08/12/2026 trong feedback của Thầy; do đó được giữ làm bộ dữ liệu mở rộng theo D-006. Tỷ lệ nhóm, outcome, ATE và SMD được tổng hợp trên toàn bộ 13.979.592 dòng bằng DuckDB; mẫu phân tầng 10% chỉ dùng cho biểu đồ và kiểm tra nhanh. X5 vẫn là bộ dữ liệu chính; chưa huấn luyện mô hình.

---

## 6. Lịch sử Sửa đổi (Revision History)

| Ngày | Phiên bản | Nội dung sửa đổi chính | Lý do sửa đổi | Trạng thái huấn luyện |
|---|:---:|---|---|:---:|
| 26/11/2026 | v1.0 | Khởi tạo Kế hoạch phân tích thực nghiệm ban đầu. | Thiết lập khung nghiên cứu DSR và preregistration. | **Chưa huấn luyện mô hình nào** |
| 29/11/2026 | v2.0 | 1. Sửa công thức đánh giá lợi nhuận sang **kết quả quan sát thực tế $\Pi(S)$** thay vì dùng dự đoán mô hình.<br>2. Chuyển thiết kế phân chia Hillstrom sang **5-Fold Cross-Fitting (5 seeds)** (Chernozhukov et al., 2018) do số đơn mua ở test quá ít.<br>3. Làm rõ mô hình Propensity huấn luyện trên nhóm nhận email ($T=1$).<br>4. Bổ sung kiểm tra hiệu chỉnh xác suất (calibration) và cơ chế dừng ở ngưỡng $\Delta \Pi = 0$ cho Policy 4.<br>5. Bổ sung công thức Class Transformation có trọng số khi $P(T=1) \ne 0.5$. | Tiếp thu đầy đủ ý kiến hướng dẫn của Thầy (G-24.11.26 Mục 4). Đảm bảo tính khách quan và nghiêm ngặt học thuật. | **Xác nhận: Vẫn chưa huấn luyện bất kỳ mô hình uplift nào. Bản sửa đổi này được khóa trước khi chạy mô hình.** |
| 01/12/2026 | v2.1 | Bổ sung giao thức dữ liệu cho X5 (200.039 khách có nhãn, Parquet/DuckDB, RFM trước communication, 60/20/20) và Criteo (ITT `treatment`, EDA 10%/mẫu phân tầng, cấm SHAP hành vi, class transformation có trọng số). | G-24.11.26 Mục 3.3; triển khai EDA hai bộ còn lại trước khi mô hình hóa. | **Xác nhận: Vẫn chưa huấn luyện bất kỳ mô hình uplift nào.** |
| 01/12/2026 | v2.2 | Ghi rõ thứ tự RQ2/RQ1; bổ sung RQ1 proxy `visit`; khóa Criteo class transformation có trọng số; gắn pipeline EDA Hillstrom/X5/Criteo và báo cáo dị biệt trước mô hình hóa. | G-26.11.26 Mục 2–5. Các thay đổi được ghi trước mọi huấn luyện mô hình. | **Chưa huấn luyện mô hình uplift nào; chờ giảng viên duyệt analysis plan.** |
| 02/12/2026 | v2.3 | Cập nhật Criteo sang bản v2.1 chính thức; mẫu EDA 10% được rút phân tầng theo `treatment` × `visit`. X5 cho phép dùng CSV giải nén từ ODS khi mirror scikit-uplift trả lỗi. | Liên kết cũ của Criteo trả 404 và mirror X5 trả 403 trong lần chạy; cập nhật giao thức tải để tránh dùng nhầm nguồn lỗi. | **Chưa huấn luyện mô hình uplift nào; chờ giảng viên duyệt analysis plan.** |
| 02/12/2026 | v2.4 | Đưa RQ3 thành câu hỏi rõ trong analysis plan; bổ sung phạm vi chuyên gia, tác vụ mô phỏng, bằng chứng cần thu và giới hạn suy luận cho giai đoạn đánh giá artefact. | G-12.11.26 yêu cầu đánh giá artefact bởi chuyên gia; G-24.11.26 Mục 5.1 xác định trọng tâm `/admin`. | **RQ3 chưa triển khai; chưa tuyển người tham gia hoặc đánh giá chuyên gia.** |
| 02/12/2026 | v2.5 | Chốt nguồn nạp X5/Criteo qua API `fetch_x5`/`fetch_criteo` của scikit-uplift theo notebook thư viện; cập nhật giao thức RQ3 thành 8–15 chuyên gia, kịch bản tác vụ, SUS, TAM và phỏng vấn ngắn. | Làm theo notebook EDA scikit-uplift và chi tiết đánh giá chuyên gia trong Research Brief v2. | **Chưa có EDA X5/Criteo do mirror package không tải được; RQ3 chưa bắt đầu.** |
| 07/12/2026 | v2.6 | Sửa số lượt `visit` Hillstrom; gọi transformed outcome đúng tên, phân biệt trường hợp nhị phân cân bằng với biến liên tục cần hồi quy; chỉ calibration $p_T$ và kiểm tra uplift theo decile; giải thích điểm ngoài mẫu trong $\Pi(S)$; thêm lưới $\delta$ X5, giả thuyết sau EDA, nguồn ODS/Hugging Face và nhánh fairness. | G-02.12.26 Mục 2–4, 6; G-05.12.26 và EDA X5 đã có. | **Chưa huấn luyện uplift; em cần rà soát và commit v2.6 theo góp ý của Thầy. Dự kiến bắt đầu từ 14/12/2026.** |
| 07/12/2026 | v2.7 | Bổ sung kết quả X5 `first_redeem_date` audit (loại trường do khác biệt sau cutoff); xác nhận Criteo v2.1 và ghi rõ full-data summaries cùng sample 10% exploratory checks. Không thay đổi giao thức huấn luyện/mô hình của v2.6. | G-02.12.26 Mục 2.1–2.3; lần chạy pipeline X5/Criteo ngày 07/12/2026. | **Chưa huấn luyện uplift; em cần rà soát và commit v2.7 trước giai đoạn mô hình từ 14/12/2026.** |
