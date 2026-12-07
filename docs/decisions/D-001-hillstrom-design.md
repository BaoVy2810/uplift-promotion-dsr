# D-001: Thiết kế so sánh cho bộ Hillstrom

Ngày: 26/11/2026 (Cập nhật: 02/12/2026) | Trạng thái: Đã chốt theo góp ý của Thầy  
Liên quan: G-24.11.26 (Mục 3); G-26.11.26 (Mục 2–4); notebook `01_hillstrom_eda.ipynb`; RQ1, RQ2; Issue #1

## Bối cảnh
Hillstrom có 3 nhóm (email hàng nam, email hàng nữ, không gửi email / đối chứng) và 3 biến kết quả (visit, conversion, spend). Cần chốt cặp so sánh nhị phân và vai trò của từng biến kết quả cho RQ1, RQ2 trước khi huấn luyện mô hình.

## Các phương án
1. **Email nam vs đối chứng**
2. **Email nữ vs đối chứng**
3. **Gộp hai email vs đối chứng**

## Quyết định
- **Cặp so sánh chính:** Email hàng nam so với đối chứng (`men vs control`).
- **Cặp so sánh phụ:** Email hàng nữ so với đối chứng (`women vs control`) để kiểm tra tính khái quát và độ ổn định (robustness check), tránh thiên lệch cherry-picking.
- **Không gộp hai loại email:** Hai chiến dịch email quảng bá hai danh mục sản phẩm khác nhau và hướng đến hành vi khác nhau; gộp chung sẽ vi phạm giả định can thiệp đồng nhất.
- **Phân định vai trò biến kết quả:**
  - **RQ2 (So sánh phương pháp uplift và độ ổn định):** Dùng biến `visit` làm mục tiêu huấn luyện và đánh giá (Qini, AUUC trên visit).
  - **RQ1 (Chính sách nào tạo ra lợi nhuận cao nhất):** Đánh giá bắt buộc dựa trên kết quả quan sát của `conversion` hoặc `spend` qua công thức lợi nhuận thực tế $\Pi(S)$.
  - **RQ1 bổ sung:** Khảo sát xem chính sách xếp hạng theo uplift của biến đại diện (proxy) `visit` có thực sự chuyển hóa thành lợi nhuận gia tăng trên conversion và spend hay không.

## Lý do và bằng chứng (Cập nhật theo góp ý của Thầy)
1. **Lý do chọn cặp email nam:**
   - Trong bài toán uplift, tiêu chí quan trọng để chọn can thiệp không phải là ATE lớn, mà là tính ổn định của ước lượng.
   - Nhóm email nam ghi nhận **nhiều sự kiện mua hàng thực tế hơn** (267 đơn so với 189 đơn ở nhóm email nữ), giúp giảm phương sai và cho ước lượng uplift ổn định hơn với cùng quy mô mẫu (~21.300 khách mỗi nhóm).
   - Cặp email nữ vẫn được thực nghiệm và báo cáo đầy đủ như đã cam kết.
2. **Bằng chứng kiểm tra dị biệt hiệu ứng (Subgroup Analysis & Interaction Tests):**
   - Theo G-26.11.26, EDA báo cáo ATE theo `mens`, `womens`, `newbie`, `channel`, `zip_code`, `history_segment` cho cả `men vs control` và `women vs control`, trên `visit` và `conversion`, kèm KTC 95% và kiểm định tương tác HC1.
   - Nguồn số liệu duy nhất: [`hillstrom_subgroup_ate.csv`](../../lab/reports/tables/hillstrom_eda/hillstrom_subgroup_ate.csv) và [`hillstrom_interaction_tests.csv`](../../lab/reports/tables/hillstrom_eda/hillstrom_interaction_tests.csv). Forest plot được tạo riêng cho mỗi cặp trong `lab/reports/figures/hillstrom_eda/`.
   - Đây là phân tích thăm dò nhiều phép kiểm định; không dùng p-value nhóm con để chọn biến hay chọn cặp. Kết quả nhóm con của cặp chính gợi ý dị biệt ở mức vừa phải; Hillstrom là bộ đối chiếu, còn **X5 RetailHero** là bộ chính nhờ lịch sử giao dịch phong phú.
3. **Lý do chọn biến visit cho RQ2 và conversion/spend cho RQ1:**
   - Tỷ lệ conversion toàn bộ tập chỉ đạt 0,90% (đối chứng chỉ có 122 đơn). Nếu huấn luyện uplift trực tiếp trên conversion, tín hiệu rất yếu, phương sai mô hình lớn, khó so sánh công bằng giữa các thuật toán ở RQ2. Biến `visit` (14,7%; khoảng 2.262 lượt ở nhóm đối chứng gồm 21.306 khách và khoảng 9.394 lượt toàn mẫu) cung cấp nhãn dày hơn cho so sánh phương pháp. Xem số đếm trong bảng EDA, không chép số từ bản nháp cũ.
   - Tuy nhiên, trong công thức lợi nhuận $\Delta \Pi(i) = \tau(i) m - \delta p_T(i) - c$, $\tau$ và $p_T$ phải gắn với việc mua hàng. Do đó, đánh giá kinh tế ở RQ1 bắt buộc phải quy đổi và đo lường trên `conversion` và `spend` quan sát được.

## Hệ quả và hạn chế
- Cặp chính `men vs control` được kiểm tra chéo bằng phương pháp Cross-fitting (5 folds, 5 seeds) theo `docs/analysis_plan.md`.
- Chính sách dùng proxy `visit` được gọi đúng tên là "Proxy-based uplift policy" trong phần thảo luận của Chương 5 và 6.

## Tham chiếu
G-24.11.26 (Mục 2, Mục 3); Hevner et al. (2004); Chernozhukov et al. (2018).
