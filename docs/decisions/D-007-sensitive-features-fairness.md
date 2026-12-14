# D-007: Độ nhạy fairness khi dùng age và gender

**Ngày:** 10/12/2026 (khóa kèm analysis plan v2.8 ngày 14/12/2026)  
**Trạng thái:** Accepted  
**Related:** G-02.12.26 Mục 3; G-10.12.26 Mục 4.3; `docs/analysis_plan.md` (v2.8, Mục 5.5); D-005; RQ1, RQ2

## Context

EDA X5 cho thấy outcome và mức đáp ứng có thể khác nhau theo nhóm tuổi và giới. Research Brief định hướng không dùng thuộc tính được bảo vệ theo nghĩa công bằng (`age`, `gender`) để nhắm mục tiêu trong chính sách triển khai. Cần chốt cách xử lý hai biến này trước khi khóa `analysis_plan.md` và bắt đầu huấn luyện mô hình từ 14/12/2026.

## Alternatives Considered

1. **Dùng `age` và `gender` trong mọi mô hình:** có thể cải thiện xếp hạng nhưng trực tiếp dùng thuộc tính được bảo vệ để quyết định ai được liên lạc.
2. **Loại `age` và `gender` khỏi mọi mô hình:** nhất quán với cam kết thiết kế, nhưng không lượng hóa được ảnh hưởng kinh tế và không kiểm tra được lệch gián tiếp qua các biến tương quan (như RFM).
3. **Phân tích độ nhạy hai cấu hình có chỉ số công bằng định trước:** cấu hình chính (dùng cho kết luận RQ1, RQ2 và artefact) loại `age`, `gender`; cấu hình đối chiếu (chỉ trên X5) bổ sung `gender` và `age` theo khoảng chỉ để đo độ nhạy và "cái giá của công bằng".

## Decision

Chấp thuận **Phương án 3** (theo chốt của Thầy tại G-10.12.26 Mục 4.3) với đầy đủ các điều kiện sau:

1. **Cấu hình chính (Primary — dùng cho kết luận RQ1, RQ2 và triển khai trong artefact):**
   - Không sử dụng `age` (`age_clean`, `age_invalid`, `age_band`) và `gender`. Chỉ dùng các đặc trưng hành vi lịch sử mua hàng trước communication (RFM, giỏ hàng).
2. **Cấu hình đối chiếu (Reference — chỉ chạy trên X5, chỉ để đo độ nhạy):**
   - Bổ sung `gender` và `age` chia theo khoảng (`age_band`: `14-24`, `25-34`, `35-44`, `45-54`, `55-90`), trong đó tuổi ngoài khoảng hợp lệ hoặc thiếu được gán vào một nhóm riêng (`unknown`).
   - Không dùng cấu hình đối chiếu để đề xuất làm chính sách triển khai, và không chọn cấu hình sau khi đã xem kết quả tập test.
3. **Chỉ số công bằng định trước (báo cáo cho CẢ HAI cấu hình tại mỗi mức ngân sách $k$):**
   - **(i) Tỷ lệ được chọn (selection rate):** tính tỷ lệ khách được chọn trong $S_k$ theo từng nhóm `gender` và từng khoảng `age_band`, kèm tỷ số giữa nhóm có tỷ lệ chọn thấp nhất và nhóm cao nhất ($\min / \max$).
   - **(ii) Uplift quan sát trong $S_k$ theo nhóm:** báo cáo $r_T - r_C$ quan sát được bên trong tập $S_k$ cho từng nhóm giới và khoảng tuổi.
   - Lý do báo cáo cho cả cấu hình chính: loại bỏ `age`/`gender` khỏi đầu vào không bảo đảm không chọn lệch gián tiếp, vì các đặc trưng RFM có thể tương quan với tuổi và giới.
4. **Đo "cái giá của công bằng" (Price of Fairness):**
   $$\Delta \Pi_{\text{fairness}}(S_k) = \Pi(S_k)_{\text{đối chiếu}} - \Pi(S_k)_{\text{chính}}$$
   - Đánh giá trên **tập test đã khóa** của X5 (40.008 khách).
   - Ước lượng khoảng tin cậy 95% bằng **bootstrap ghép cặp (paired bootstrap)** tương tự so sánh giữa các chính sách trong `docs/analysis_plan.md`.
5. **Chuẩn hóa thuật ngữ pháp lý và công bằng:**
   - Trong khóa luận, `age` và `gender` được gọi là **thuộc tính được bảo vệ theo nghĩa công bằng** (*protected attributes for fairness*).
   - Phân biệt rõ với khái niệm **"dữ liệu cá nhân nhạy cảm"** theo Luật Bảo vệ dữ liệu cá nhân 91/2025/QH15 và Nghị định 356/2025/NĐ-CP; khi viết Chương 4 sẽ đối chiếu trực tiếp điều khoản luật để không dùng lẫn hai khái niệm.

## Rationale and Evidence

- G-10.12.26 Mục 4.3 đã chốt phương án 3 kèm các chỉ số định trước và yêu cầu chuyển D-007 sang `Accepted` trước khi khóa `analysis_plan.md` v2.8 và bắt đầu huấn luyện mô hình.
- Quyết định này bảo toàn cam kết thiết kế tuân thủ quyền riêng tư/công bằng cho artefact (RQ3), đồng thời cung cấp bằng chứng định lượng minh bạch về đánh đổi kinh tế (nếu có) khi loại bỏ `age` và `gender`.

## Consequences

- Đưa toàn bộ tiêu chí và chỉ số của D-007 vào Mục 5.5 của `docs/analysis_plan.md` (v2.8) trước khi khóa và gắn tag Git.
- Pipeline đánh giá mô hình X5 sẽ cài đặt tính sẵn 2 chỉ số công bằng (selection rate + min/max ratio; subgroup observed uplift) và paired bootstrap cho $\Delta \Pi_{\text{fairness}}(S_k)$.
- Nếu phát hiện sai lệch chọn gián tiếp ở cấu hình chính (ví dụ tỷ số min/max lệch rõ giữa các nhóm tuổi thông qua RFM), đây là phát hiện quan trọng cho phần thảo luận Chương 5–6.
