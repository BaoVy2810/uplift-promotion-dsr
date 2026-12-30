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
- **Trạng thái:** lượt chính thức đã chạy.

## Kết quả lượt chính thức X5 (31/12/2026)

- MLflow `7fe92391c2c747358859db682e89b7a6` (FINISHED); commit sạch `ef04557f590df43f99910700ab0bbe25c7700ffc`; SHA-256 ba tệp đầu vào trùng D-011. Chính sách huấn luyện lại khớp bảng RQ1 chính thức; tệp kết quả trùng từng byte với lượt nháp.
- Bảng có 420 dòng, không có `NaN`, mỗi dòng đủ 1.000 lượt bootstrap hợp lệ. KTC 95% chưa hiệu chỉnh cho nhiều phép so sánh.

Số ô có KTC nằm hoàn toàn trên 0, ở sáu mức ngân sách 5%–50% (5 learner × 6 mức = 30 ô mỗi cột). Không ô nào có KTC nằm hoàn toàn dưới 0.

| Phép so sánh | Primary δ=0,5 | Primary δ=1 | Reference δ=0,5 | Reference δ=1 |
|---|---:|---:|---:|---:|
| uplift − random kỳ vọng (mốc chính) | 27/30 | 28/30 | 24/30 | 30/30 |
| uplift − một lần xếp ngẫu nhiên (mốc phụ) | 21/30 | 26/30 | 14/30 | 23/30 |
| profit-uplift − uplift | 0/30 | 12/30 | 2/30 | 14/30 |

- **Uplift so với random:** ở Primary, xếp hạng uplift cho lợi nhuận cao hơn random kỳ vọng ở hầu hết các ô; năm ô còn lại đều của T-Learner. Ví dụ ở δ=0,5, ngân sách 20%, S-Learner hơn 2.639 (KTC 1.075; 4.172), còn T-Learner hơn 932 (KTC −555; 2.457). Ở ngân sách 100%, hai chính sách trùng nhau nên chênh lệch bằng 0.
- **Profit-uplift so với uplift:** ở Primary, δ=0,5, không ô nào dưới 100% có KTC tách khỏi 0. Ở δ=1, phần hơn chỉ xuất hiện từ ngân sách 20% (1 ô) và rõ dần ở 30%–50%, là vùng ngưỡng ΔΠ̂ > 0 đã giới hạn số khách được chọn. Ở ngân sách 100%, profit-uplift hơn uplift với KTC dương ở 4/5 learner (δ=0,5) và 5/5 learner (δ=1).
- **Cách đọc:** kết quả phù hợp với việc phần hơn của profit-uplift chủ yếu đến từ quy tắc dừng, không phải từ việc xếp hạng lại; hai thành phần này chưa được tách bằng một phép so sánh riêng. Kết quả phụ thuộc giả định `m=10`, `c=0,05`.

## Đối với Criteo

- Hai phép so sánh được **đăng ký trước** khi huấn luyện Criteo.
- Trước khi huấn luyện, ghi rõ định nghĩa chính sách, metric chênh lệch lợi nhuận, split, seed, mức ngân sách, chi phí và bootstrap.
- Criteo không được chọn so sánh hoặc tham số sau khi nhìn test.
