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
- Không dùng hai phép này để đổi mô hình, siêu tham số hoặc kết luận đã khóa trong D-011.
- Ghi rõ đây là phân tích hậu nghiệm; không diễn giải KTC như đã hiệu chỉnh cho nhiều phép so sánh.
- Khi chi phí hoặc một nhóm treatment/control không tồn tại trong tập được chọn, ghi `NaN` và báo lý do, không thay bằng giá trị 0 ngầm.

## Đối với Criteo

- Hai phép so sánh được **đăng ký trước** khi huấn luyện Criteo.
- Trước khi huấn luyện, ghi rõ định nghĩa chính sách, metric chênh lệch lợi nhuận, split, seed, mức ngân sách, chi phí và bootstrap.
- Criteo không được chọn so sánh hoặc tham số sau khi nhìn test.
