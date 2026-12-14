# Kế hoạch phân tích thực nghiệm trước khi mô hình hóa (Pre-Analysis Plan)

**Dự án:** Cá nhân hóa khuyến mãi dựa trên mô hình Uplift trong Thương mại điện tử theo tiếp cận Khoa học thiết kế (DSR)  
**Tài liệu:** `docs/analysis_plan.md`  
**Phiên bản:** v2.8 | **Ngày cập nhật:** 14/12/2026  
**Trạng thái:** **Khóa ngày 14/12/2026** trước khi huấn luyện mô hình uplift (gắn tag `analysis-plan-v2.8`). Chưa huấn luyện bất kỳ mô hình uplift nào.  
**Căn cứ:** Ý kiến hướng dẫn của Thầy G-24.11.26 (Mục 3, Mục 4), G-26.11.26 (Mục 2–5), G-02.12.26 (Mục 2–4, 6), G-10.12.26 (Mục 4.2–4.4) và phản hồi Report-13.12.26 (Mục 8); Decision Log D-001, D-005, D-006, D-007.

---

## 1. Mục tiêu và Nguyên tắc nghiêm ngặt (Preregistration Principle)

Theo chuẩn mực nghiên cứu thực nghiệm và suy luận nhân quả (Kohavi et al., 2020), kế hoạch phân tích này được thiết lập, khóa và **commit kèm Git tag có dấu thời gian** trước khi huấn luyện bất kỳ mô hình uplift nào.

Mục tiêu cốt lõi:
1. Cố định toàn bộ các quyết định phân tích (chiến lược chia dữ liệu, tham số chi phí, công thức đo lường lợi nhuận quan sát, các mức ngân sách, chính sách so sánh và chỉ số công bằng) nhằm giảm rủi ro thiên lệch chọn lọc sau thực nghiệm (post-hoc selection bias, p-hacking).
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
  - *Biến mục tiêu cho RQ2 (Phương pháp & độ ổn định):* `visit` (2.262 lượt trong 21.306 khách đối chứng; tổng 9.394 lượt trên 64.000 khách theo `hillstrom_outcomes_by_group.csv`), cung cấp nhãn dày hơn `conversion`.
  - *Biến mục tiêu cho RQ1 (Hiệu quả kinh tế & lợi nhuận):* `conversion` (tỷ lệ 0,90%) và `spend` (doanh số thực tế).

### 2.2. Chiến lược chia dữ liệu theo từng bộ dữ liệu
1. **Đối với bộ dữ liệu Hillstrom (Cross-Fitting theo Chernozhukov et al., 2018):**
   - Do tỷ lệ mua hàng trên Hillstrom chỉ đạt 0,57% ở nhóm đối chứng (nếu chia test 20% thì nhóm đối chứng chỉ có khoảng 24 đơn mua), áp dụng **$K$-Fold Cross-Fitting** với $K = 5$ phần phân tầng 2 chiều theo `treatment` × `visit`.
   - Mỗi lần lặp, mô hình huấn luyện trên 4 folds và chấm điểm ngoài mẫu (out-of-fold scoring) trên fold còn lại, giúp toàn bộ 42.613 khách hàng có điểm ngoài mẫu hợp lệ để đánh giá trên cỡ mẫu tối đa.
   - Quy trình cross-fitting được **lặp lại trên 5 random seeds** (`SEED` $\in \{42, 101, 202, 303, 404\}$). Độ dao động giữa các lần lặp là thước đo độ ổn định cho RQ2.
   - Siêu tham số cố định trước hoặc tinh chỉnh bằng cross-validation lồng bên trong (nested CV trên tập huấn luyện của từng fold).
2. **Đối với bộ dữ liệu X5 RetailHero (bộ dữ liệu chính, theo D-005):**
   - Chỉ dùng 200.039 khách có nhãn. Đặc trưng chỉ tính từ lịch sử mua trước thời điểm liên lạc, tổng hợp theo hóa đơn rồi theo khách bằng DuckDB/Polars trên Parquet; loại bỏ `first_redeem_date` và các trường phái sinh sau audit rò rỉ thời gian.
   - Chia cố định: 60% Train (120.023), 20% Validation (40.008 — tinh chỉnh siêu tham số), 20% Test (40.008 — khóa kín, chỉ mở 1 lần duy nhất khi đánh giá), phân tầng `treatment` × `target`, seed 42.
   - Biến kết quả: `target` (mua sau liên lạc) cho cả RQ2 và RQ1. SHAP hành vi được phép trên X5.
3. **Đối với bộ dữ liệu Criteo Uplift (mở rộng và độ ổn định, theo D-006):**
   - Can thiệp ITT: cột `treatment` (tham gia đấu giá / không bị ngăn nhắm). Không dùng `exposure` làm biến can thiệp.
   - RQ2 dùng `visit`; RQ1 đánh giá $\Pi(S)$ trên `conversion`.
   - Chia cố định 60/20/20 phân tầng `treatment` × `visit`, seed 42. EDA chạy tổng hợp chính trên toàn bộ 13.979.592 dòng và kiểm định thăm dò trên mẫu phân tầng 10%; đánh giá mô hình sau này trên toàn bộ tệp chính thức (chỉ bắt đầu mô hình hóa Criteo sau khi hoàn tất sửa lỗi chia nhóm ở Mục 4.2 của G-10.12.26).
   - Không dùng SHAP để diễn giải 12 đặc trưng ẩn danh `f0`–`f11`. Phần “đặc trưng hành vi nào giải thích đáp ứng” của RQ2 chỉ trả lời bằng X5 và Hillstrom.
   - $P(T=1)\approx 0,85$: áp dụng dạng có trọng số theo $e(X)$ hoặc trọng số mẫu $0,5/e$ và $0,5/(1-e)$ (G-10.12.26 Mục 3.2).

---

## 3. Các mô hình và Phương pháp ước lượng

### 3.1. Nhóm Baselines
1. **Random Targeting (Chính sách ngẫu nhiên):** Chọn ngẫu nhiên khách hàng theo tỷ lệ ngân sách.
2. **Propensity Targeting (Chính sách phản hồi mua hàng):** Huấn luyện mô hình phân loại dự đoán xác suất $P(Y=1 | X, T=1)$ **trên nhóm nhận can thiệp ($T=1$)** bằng LightGBM. Xếp hạng khách hàng theo điểm xác suất giảm dần (mô phỏng cách làm truyền thống của doanh nghiệp).

### 3.2. Nhóm Uplift Modeling (Ước lượng CATE: $\tau(X) = E[Y|X, T=1] - E[Y|X, T=0]$)
1. **S-Learner (Single Model):** Huấn luyện 1 mô hình LightGBM trên toàn bộ tập dữ liệu với đặc trưng $X$ và biến can thiệp $T$. Điểm uplift: $\hat{\tau}(X) = \hat{\mu}(X, 1) - \hat{\mu}(X, 0)$.
2. **T-Learner (Two Models):** Huấn luyện 2 mô hình độc lập $\hat{\mu}_1(X)$ trên $T=1$ và $\hat{\mu}_0(X)$ trên $T=0$. Điểm uplift: $\hat{\tau}(X) = \hat{\mu}_1(X) - \hat{\mu}_0(X)$.
3. **X-Learner (Künzel et al., 2019):** Mô hình hai giai đoạn với hàm trọng số propensity score weighting, thích hợp khi có sự chênh lệch phân tán tín hiệu.
4. **Class Transformation & Transformed Outcome (Jaśkowski & Jaroszewicz, 2012; Athey & Imbens, 2016):**
   - Khi xác suất phân nhóm cân bằng $P(T=1)=0,5$ (Hillstrom cặp chính, X5), sử dụng biến đổi nhị phân $Z_i = Y_iT_i + (1-Y_i)(1-T_i)$ để phân loại và tính $\hat{\tau}(X_i) = 2P(Z_i=1|X_i) - 1$.
   - Khi $P(T=1)\neq 0,5$ (Criteo với $e \approx 0,85$), sử dụng: (a) transformed outcome tổng quát $Z_i=Y_i\frac{T_i-e(X_i)}{e(X_i)(1-e(X_i))}$ với learner hồi quy, hoặc (b) phân loại có trọng số mẫu $0,5/e$ cho nhóm can thiệp và $0,5/(1-e)$ cho nhóm đối chứng (G-10.12.26 Mục 3.2), ghi rõ hạn chế phương sai do nhóm đối chứng nhỏ trên Criteo.
5. **Causal Forest (Wager & Athey, 2018):** Rừng ngẫu nhiên nhân quả (qua EconML / CausalML) ước lượng phi tham số CATE.

### 3.3. Hiệu chỉnh xác suất và kiểm tra uplift theo nhóm điểm
- Reliability diagram / calibration curve chỉ áp dụng cho xác suất phản hồi dự đoán $p_T(X)$ (Niculescu-Mizil & Caruana, 2005); nếu cần hiệu chỉnh, fit Isotonic Regression hoặc Platt Scaling trên dự đoán ngoài mẫu của tập validation.
- Không tuyên bố calibration cá nhân cho $\tau(X)$ vì không quan sát được uplift thật của từng khách. Xếp khách theo $\hat{\tau}$, chia thành 10 deciles, rồi so sánh uplift dự đoán trung bình với chênh lệch outcome quan sát giữa treatment và control trong từng decile kèm sai số/độ bất định.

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

Điểm xếp hạng phải là out-of-sample: Hillstrom dùng cross-fitting để mỗi khách được chấm bởi mô hình không huấn luyện trên chính khách đó; X5 và Criteo dùng mô hình/siêu tham số đã khóa trước khi mở test. Nhờ vậy việc chọn $S$ không dựa trên chính $T, Y$ trong tập đánh giá, giữ cơ sở cho so sánh treatment–control ngẫu nhiên trong $S$ và ước lượng $\Pi(S)$.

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
1. **Đường cong Uplift $U(S) = |S|[r_T(S) - r_C(S)]$, đường cong Qini $Q(S) = N_T(S)[r_T(S) - r_C(S)]$ và hệ số Qini chuẩn hóa / AUUC:**  
   *Lưu ý thang đo (G-10.12.26 Mục 3.1):* Không so sánh trực tiếp giá trị Qini giữa các bộ dữ liệu có tỷ lệ can thiệp khác nhau; khi báo cáo "số đơn tăng thêm ở mức ngân sách $k\%$", dùng $U(S)$ thay vì $Q(S)$.
2. **Uplift tại phân vị cố định (Uplift@k%):** $k \in \{5\%, 10\%, 20\%, 30\%, 50\%\}$.
3. **Bootstrap ghép cặp (Paired Bootstrap):** Thực hiện 1.000 lần lấy mẫu lại có lặp lại trên cùng tập khách hàng để tính khoảng tin cậy 95% và kiểm định chênh lệch lợi nhuận giữa các chính sách.

### 5.3. Ma trận Phân tích Độ nhạy (Sensitivity Analysis Grid)
- $m = 10.0$ (hoặc giá trị đơn hàng trung bình từ `spend`).
- Chi phí tiếp cận: $c \in \{0.01, 0.05, 0.1, 0.5\}$.
- Chi phí ưu đãi: lưới chung $\delta \in \{0.0, 1.0, 2.0, 3.0, 5.0\}$; riêng X5 bổ sung $\delta \in \{0.25, 0.50, 0.75\}$ để khảo sát vùng hòa vốn đã gợi ra từ EDA.
- Các mức ngân sách: Cutoff $k \in \{5\%, 10\%, 20\%, 30\%, 40\%, 50\%, 100\%\}$.
- Với X5, kiểm tra sơ bộ từ EDA cho thấy $\delta^*=(\tau m-c)/p_T\approx(0,0332\times 10-0,01)/0,6365\approx 0,51$; đây chỉ là giá trị tham khảo để đặt lưới độ nhạy, không phải kết quả mô hình.

### 5.4. Giả thuyết thăm dò sau EDA X5
EDA cho thấy tỷ lệ mua nền tăng theo monetary/frequency trong khi ATE giảm ở các tứ phân vị cao. Vì đây là phân tích thăm dò với nhiều phép so sánh, ghi nhận trước mô hình hóa giả thuyết rằng chính sách propensity có thể ưu tiên nhóm “sure things” và kém chính sách uplift về lợi nhuận quan sát. Đây là giả thuyết cần kiểm định trên tập đánh giá đã khóa, không phải kết luận từ EDA.

### 5.5. Độ nhạy công bằng khi loại thuộc tính được bảo vệ (theo D-007 đã Accepted)
Theo quyết định **D-007** (`Accepted`, ngày 10/12/2026; G-10.12.26 Mục 4.3), áp dụng thiết kế hai cấu hình trên tập dữ liệu X5:
1. **Cấu hình chính (Primary — dùng cho kết luận RQ1, RQ2 và triển khai trong artefact):**
   - Loại hoàn toàn `age` (`age_clean`, `age_invalid`, `age_band`) và `gender` khỏi tập đặc trưng đầu vào của mô hình và chính sách.
2. **Cấu hình đối chiếu (Reference — chỉ trên X5, chỉ để đo độ nhạy):**
   - Bổ sung `gender` và `age` theo khoảng (`age_band`: `14-24`, `25-34`, `35-44`, `45-54`, `55-90`, tuổi ngoài khoảng hợp lệ hoặc thiếu vào nhóm riêng `unknown`).
   - Không đề xuất cấu hình đối chiếu làm chính sách triển khai và không chọn cấu hình sau khi xem kết quả tập test.
3. **Chỉ số công bằng định trước (báo cáo cho CẢ HAI cấu hình tại mỗi mức ngân sách $k$):**
   - **(i) Tỷ lệ được chọn (Selection rate):** tỷ lệ khách được chọn trong $S_k$ theo từng nhóm `gender` và từng khoảng `age_band`, kèm tỷ số giữa nhóm thấp nhất và nhóm cao nhất ($\min / \max$).
   - **(ii) Uplift quan sát theo nhóm trong $S_k$:** chênh lệch tỷ lệ mua quan sát được $(r_T - r_C)$ bên trong $S_k$ cho từng nhóm giới và khoảng tuổi.
   - *(Phải báo cáo cho cả cấu hình chính vì việc loại bỏ `age`/`gender` không bảo đảm không chọn lệch gián tiếp qua các biến tương quan như RFM).*
4. **Cái giá của công bằng (Price of Fairness):**
   $$\Delta \Pi_{\text{fairness}}(S_k) = \Pi(S_k)_{\text{đối chiếu}} - \Pi(S_k)_{\text{chính}}$$
   - Tính trên **tập test khóa của X5** (40.008 khách) kèm khoảng tin cậy 95% bằng **bootstrap ghép cặp** (1.000 lần lặp).
5. **Thuật ngữ:**
   - Trong khóa luận, `age` và `gender` được gọi là **thuộc tính được bảo vệ theo nghĩa công bằng**, phân biệt rõ với khái niệm **"dữ liệu cá nhân nhạy cảm"** trong Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 và Nghị định 356/2025/NĐ-CP (sẽ đối chiếu trực tiếp điều khoản luật trong Chương 4).

### 5.6. Phạm vi và tiến độ mô hình hóa Criteo
Criteo đã được tải và xác minh từ Hugging Face ngày 07/12/2026 (13.979.592 dòng) và giữ làm bộ dữ liệu mở rộng theo D-006. Phần chia nhóm dị biệt EDA đã được sửa sang chia theo giá trị (G-10.12.26 Mục 4.2) trong `uplift_lab`. Từ 14/12/2026 bắt đầu huấn luyện Hillstrom và X5 theo bản kế hoạch đã khóa v2.8; Criteo bước vào giai đoạn mô hình hóa sau khi hoàn tất kiểm tra bản sửa EDA trên dữ liệu Criteo.

---

## 6. Lịch sử Sửa đổi (Revision History)

| Ngày | Phiên bản | Nội dung sửa đổi chính | Lý do sửa đổi | Trạng thái huấn luyện |
|---|:---:|---|---|:---:|
| 26/11/2026 | v1.0 | Khởi tạo Kế hoạch phân tích thực nghiệm ban đầu. | Thiết lập khung nghiên cứu DSR và preregistration. | Chưa huấn luyện mô hình nào |
| 29/11/2026 | v2.0 | Chuyển đánh giá lợi nhuận sang kết quả quan sát $\Pi(S)$; dùng 5-Fold Cross-Fitting (5 seeds) cho Hillstrom; làm rõ propensity huấn luyện trên $T=1$; thêm hiệu chỉnh xác suất và ngưỡng dừng $\Delta \hat{\Pi}=0$. | G-24.11.26 Mục 4. | Chưa huấn luyện mô hình nào |
| 01/12/2026 | v2.1 | Bổ sung giao thức dữ liệu X5 và Criteo. | G-24.11.26 Mục 3.3. | Chưa huấn luyện mô hình nào |
| 01/12/2026 | v2.2 | Ghi rõ thứ tự RQ2/RQ1, RQ1 proxy `visit`, weighted transformed outcome cho Criteo. | G-26.11.26 Mục 2–5. | Chưa huấn luyện mô hình nào |
| 02/12/2026 | v2.3 | Cập nhật nguồn Criteo v2.1 và nguồn CSV X5 từ ODS.ai. | Liên kết mirror cũ lỗi 403/404. | Chưa huấn luyện mô hình nào |
| 02/12/2026 | v2.4 | Đưa RQ3 thành câu hỏi rõ kèm phạm vi đánh giá chuyên gia `/admin`. | G-12.11.26; G-24.11.26 Mục 5.1. | Chưa huấn luyện mô hình nào |
| 02/12/2026 | v2.5 | Cập nhật chi tiết đánh giá chuyên gia (8–15 chuyên gia, SUS, TAM, phỏng vấn). | Đồng bộ Research Brief v2. | Chưa huấn luyện mô hình nào |
| 07/12/2026 | v2.6 | Sửa số lượt `visit` Hillstrom; phân biệt transformed outcome nhị phân và liên tục; chỉ định decile check cho $\hat{\tau}$; bổ sung lưới $\delta$ X5 và giả thuyết sau EDA. | G-02.12.26 Mục 2–4, 6; G-05.12.26. | Chưa huấn luyện mô hình nào |
| 07/12/2026 | v2.7 | Ghi nhận loại `first_redeem_date` sau temporal audit X5; xác nhận Criteo v2.1 full-data summaries và sample 10% cho EDA. | G-02.12.26 Mục 2.1–2.3. | Chưa huấn luyện mô hình nào |
| 14/12/2026 | v2.8 | 1. Đưa quyết định **D-007 (Accepted)** vào Mục 5.5 kèm hai cấu hình (có/không `age`, `gender`), hai chỉ số công bằng định trước tại mỗi ngân sách $k$, paired bootstrap cho cái giá của công bằng và phân biệt thuật ngữ pháp lý.<br>2. Cập nhật lưu ý thang đo $U(S)$ vs $Q(S)$ (Mục 5.2), phương án weighted classification cho Criteo (Mục 3.2), và cập nhật trạng thái sửa lỗi chia nhóm EDA (Mục 5.6).<br>3. Khóa toàn bộ kế hoạch trước khi huấn luyện mô hình. | G-10.12.26 Mục 3.1–3.2, 4.2–4.4 và phản hồi Report-13.12.26 Mục 8. | **ĐÃ KHÓA (14/12/2026) — Chưa huấn luyện bất kỳ mô hình uplift nào trước thời điểm commit & tag `analysis-plan-v2.8`.** |
