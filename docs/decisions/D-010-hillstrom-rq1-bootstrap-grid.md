# D-010: Bootstrap RQ1 Hillstrom trên lưới ngân sách

Ngày: 21/12/2026 | Trạng thái: Accepted cho lượt chạy lại RQ1 Hillstrom theo `analysis-plan-v2.8`

## Căn cứ

G-20.12.26 Mục 6 yêu cầu mở bootstrap ghép cặp ra cả lưới ngân sách đã khóa, rồi chạy lại RQ1 từ một commit sạch. Analysis Plan v2.8 không sửa. Điểm tham chiếu ngân sách 20%, `c=0.05`, `delta=1` được chọn ngày 18/12/2026 khi dựng lượt chạy (D-009): điểm đó nằm trong lưới độ nhạy và trùng tình huống tác vụ 20% của G-18.12.26.

## Quyết định

- Giữ nguyên learner, siêu tham số, 5 seed, 5-fold cross-fitting và cách tính lợi nhuận quan sát của D-008 và D-009.
- Tại `c=0.05`, `delta=1`, bootstrap ghép cặp 1.000 lần cho mọi mức ngân sách `5%, 10%, 20%, 30%, 40%, 50%, 100%`, trên cả hai cặp `men vs control` và `women vs control`. Mỗi lần lấy mẫu dùng chung cho mọi chính sách và mọi mức ngân sách.
- Phần còn lại của lưới độ nhạy (`c` và `delta` khác) giữ ước lượng điểm. Không diễn giải các ô đó như đã có khoảng tin cậy.
- Lượt chính thức chỉ chạy khi `git status` sạch. `lab/scripts/train_hillstrom_rq1.py` dừng nếu còn thay đổi chưa commit và ghi commit SHA vào MLflow. Không ghi mã băm “source bundle” ngoài git.
- Cùng seed với lượt 18/12. Nếu ước lượng điểm và khoảng tin cậy tại điểm tham chiếu khớp lượt `abb842e43bb5411592ffd9fe87fa932d`, D-009 dẫn run mới.

## Diễn giải

Khoảng tin cậy mô tả bất định trên mẫu Hillstrom và chưa hiệu chỉnh cho nhiều phép so sánh. Tóm tắt phải nêu mọi chính sách, không chỉ chính sách có điểm cao nhất.
