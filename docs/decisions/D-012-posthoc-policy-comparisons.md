# D-012: Hai phép so sánh chính sách bổ sung

Ngày: 30/12/2026 | Trạng thái: Accepted

## Phạm vi

Hai phép so sánh sau không nằm trong D-011 ban đầu và được bổ sung sau khi xem kết quả test X5:

1. chính sách `uplift` so với `random`;
2. chính sách `profit-uplift` so với chính sách `uplift`.

Mục đích là tách hai câu hỏi: xếp hạng uplift có vượt xếp hạng ngẫu nhiên không; tối ưu theo lợi nhuận có mang lại giá trị vượt xếp hạng uplift thuần không.

## Đối với X5

- Hai phép so sánh là **bổ sung hậu nghiệm** vì D-011 không đăng ký trước.
- So sánh chênh lệch lợi nhuận quan sát giữa `uplift` và `random`, và giữa `profit-uplift` và `uplift`.
- Chạy paired bootstrap 1.000 lần trên cùng mẫu khách, báo cáo ước lượng chênh lệch và KTC 95% riêng cho Primary/Reference.
- Dùng `c=0,05`, `δ∈{0,5;1}` và cùng các mức ngân sách trong lượt chính thức D-011.
- Mốc `random` được báo cáo theo hai cách (làm rõ ngày 31/12/2026, xem mục dưới): giá trị kỳ vọng là mốc chính, một lần xếp ngẫu nhiên của D-011 là mốc phụ.
- Không dùng hai phép này để đổi mô hình, siêu tham số hoặc kết luận đã khóa trong D-011.
- Ghi rõ đây là phân tích hậu nghiệm; không diễn giải KTC như đã hiệu chỉnh cho nhiều phép so sánh.
- Khi chi phí hoặc một nhóm treatment/control không tồn tại trong tập được chọn, ghi `NaN` và báo lý do, không thay bằng giá trị 0 ngầm.

## Làm rõ ngày 31/12/2026: mốc random và cách chạy

- **Lý do:** D-011 chỉ xếp ngẫu nhiên một lần. Ở Primary, δ=0,5, ngân sách 20%, lần đó cho +261, trong khi 1.000 lần xếp khác có trung bình −239 và độ lệch chuẩn 776. So uplift với một lần xếp sẽ trộn nhiễu của lần xếp đó vào kết quả.
- **Mốc chính `uplift_minus_random_expected`:** lợi nhuận kỳ vọng của random bằng tỷ lệ khách được chọn nhân với lợi nhuận quan sát khi gửi cho tất cả; trong bootstrap, đại lượng này được tính lại trên từng mẫu.
- **Mốc phụ `uplift_minus_random_draw`:** so với đúng lần xếp ngẫu nhiên trong bảng chính thức D-011. Báo cáo cả hai mốc.
- **Phép thứ hai:** `profit_uplift_minus_uplift`, cùng learner và cùng mức ngân sách.
- **Minh bạch:** phần làm rõ này được viết sau khi đã xem một lượt chạy nháp của cả ba phép so sánh ngày 31/12/2026, nên toàn bộ vẫn là phân tích hậu nghiệm.
- **Cách chạy:** D-011 không lưu điểm từng khách, nên script huấn luyện lại bằng đúng siêu tham số đã chọn ở D-011, không tinh chỉnh thêm. Script dừng nếu số khách hoặc lợi nhuận khác bảng RQ1 chính thức ở `c=0,05`, `δ∈{0,5;1}`. Bootstrap dùng cùng seed `20261228` với D-011.
- **Tệp:** `lab/src/uplift_lab/x5_posthoc.py`, `lab/scripts/compare_x5_policies.py`, `lab/tests/test_x5_posthoc.py`; đầu ra `lab/reports/tables/x5_modeling/x5_posthoc_policy_comparisons.csv`.
- **Trạng thái:** code đã có test và chạy nháp được; lượt chính thức chưa chạy, cần commit sạch.

## Đối với Criteo

- Hai phép so sánh được **đăng ký trước** khi huấn luyện Criteo.
- Trước khi huấn luyện, ghi rõ định nghĩa chính sách, metric chênh lệch lợi nhuận, split, seed, mức ngân sách, chi phí và bootstrap.
- Criteo không được chọn so sánh hoặc tham số sau khi nhìn test.
