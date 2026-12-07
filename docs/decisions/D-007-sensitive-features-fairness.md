# D-007: Độ nhạy fairness khi dùng age và gender

**Ngày:** 07/12/2026  
**Trạng thái:** Proposed - cần trao đổi với Thầy trước khi khóa analysis plan v2.7  
**Related:** G-02.12.26 Mục 3; `docs/analysis_plan.md`; D-005; RQ1, RQ2

## Context

EDA X5 cho thấy outcome có thể khác nhau theo nhóm tuổi và giới. Research Brief hiện định hướng không dùng thuộc tính nhạy cảm để nhắm mục tiêu. Cần tránh để quyết định đưa `age`/`gender` vào mô hình mâu thuẫn với cam kết này.

## Alternatives Considered

1. **Dùng age và gender trong mọi mô hình:** có thể cải thiện xếp hạng nhưng trực tiếp dùng thuộc tính nhạy cảm để quyết định ai được liên lạc.
2. **Loại age và gender khỏi mọi mô hình:** nhất quán với cam kết hiện tại, nhưng không lượng hóa ảnh hưởng kinh tế của việc loại biến.
3. **Phân tích độ nhạy hai cấu hình:** cấu hình chính không có age/gender; cấu hình đối chiếu có hai biến chỉ để đo độ nhạy và báo cáo chênh lệch lợi nhuận quan sát, không đề xuất cấu hình đối chiếu làm chính sách triển khai.

## Proposed Decision

Chọn phương án 3 để thảo luận với Thầy: khóa mô hình/policy chính không dùng `age`/`gender`; nếu được chấp thuận, chạy cấu hình đối chiếu có hai biến và báo cáo chênh lệch lợi nhuận quan sát cùng các chỉ số công bằng đã định trước. Không dùng kết quả kiểm định nhóm con để chọn cấu hình sau khi xem test.

## Rationale and Evidence

Đây là đề xuất theo G-02.12.26 Mục 3. Cần thống nhất chỉ số fairness phù hợp và cách diễn giải “cái giá của công bằng” trước khi huấn luyện.

## Consequences

- Nêu rõ hai cấu hình, biến được phép dùng và mục đích cấu hình đối chiếu trong v2.7.
- Đánh giá lợi nhuận bằng outcome quan sát trên tập đánh giá đã khóa; không cộng lợi nhuận dự đoán để kết luận.
- Nếu không có phê duyệt, chỉ dùng cấu hình không có age/gender và báo cáo tương tác EDA như kết quả thăm dò.
- Chưa chạy mô hình; quyết định này đang Proposed.
