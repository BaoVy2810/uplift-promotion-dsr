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

## Kết quả chạy lại từ commit sạch (21/12/2026)

- **MLflow run ID:** `aa361ffbc5fd4ea1bd5a1a7e27e9d622`
- **Commit SHA:** `bf3810867622d32fd40a7d57e1a532f7aeccd9e0` (`git status` sạch trước khi chạy)
- **Dataset SHA-256:** `bab6578f60db5d792f1c2372c502f029152a5249cf5ea84390f3b7f885d7234f`
- **Đối chiếu khớp lượt 18/12:** `hillstrom_rq1_policy_metrics.csv` khớp hoàn toàn và bootstrap tại `k=20%, c=0.05, delta=1` khớp hoàn toàn với lượt `abb842e43bb5411592ffd9fe87fa932d`; D-009 đã dẫn sang run mới này.
- **Tóm tắt trên lưới ngân sách (`5%`–`100%` tại `c=0.05, delta=1`, KTC 95% chưa hiệu chỉnh nhiều phép so sánh):**
  - Tại ngân sách nhỏ (`5%`, `10%`, `20%`) trên `men vs control`, không chính sách uplift nào vượt `response_baseline` với KTC 95% không chứa 0; một số chính sách thấp hơn rõ (`uplift:t_learner` và `profit_uplift:t_learner` ở `5%`; `uplift:s_learner`, `uplift:class_transformation`, `uplift:causal_forest`, `profit_uplift:causal_forest` ở `10%`; `profit_uplift:s_learner`, `uplift:class_transformation`, `profit_uplift:class_transformation` ở `20%`). Ở `women vs control` tại `20%`, mọi KTC đều chứa 0.
  - Tại ngân sách `40%` và `50%` trên `men vs control`, `uplift:s_learner`, `uplift:t_learner`, `profit_uplift:t_learner` (ở `40%`–`50%`) và `uplift:causal_forest` (ở `50%`) vượt `response_baseline` với KTC dương (từ `+0,97` đến `+795,41`).
  - Tại `100%` trên `women vs control`, cả năm chính sách `profit_uplift` đều cao hơn `response_baseline` (KTC từ `+242,89` đến `+1.716,96`) nhờ cơ chế dừng ở ngưỡng $\Delta \hat{\Pi} > 0$, trong khi `men vs control` không có khác biệt có ý nghĩa ở `100%`.

## Bảng tổng hợp bổ sung (26/12/2026)

`lab/reports/tables/hillstrom_modeling/hillstrom_rq1_bootstrap_summary.csv` ghép bảng bootstrap với số khách được chọn và ước lượng điểm, tạo bằng `lab/scripts/summarize_hillstrom_rq1_bootstrap.py`; không huấn luyện lại và không sửa tệp chính thức. Cột `difference_mean` của tệp bootstrap là trung bình bootstrap, không phải ước lượng điểm. Ở ngân sách `100%`, các chính sách `profit_uplift` chỉ chọn 16.823–22.967 khách ở cặp men và 6.026–20.036 khách ở cặp women, nên đây là phép so “chọn theo ngưỡng $\Delta \hat{\Pi} > 0$” với “gửi cho tất cả”, dưới giả định `m=10, c=0.05, delta=1`.

## Truy vết commit

Ngày 24/12/2026, lịch sử nhánh `main` bị viết lại nên commit gốc của lượt chính thức không còn trên `main`; nội dung không đổi. Commit của lượt MLflow `aa361ffbc5fd4ea1bd5a1a7e27e9d622` là `bf3810867622d32fd40a7d57e1a532f7aeccd9e0`. Commit `cdce47c` trên main có cùng tree `b88495f61c1fdeb5d8fa38ef17c655672e2d7a13`. SHA trong MLflow được giữ theo lượt chạy thực tế.

Tag `rq1-official-bf38108` trỏ tới commit gốc `bf3810867622d32fd40a7d57e1a532f7aeccd9e0` của lượt MLflow `aa361ffbc5fd4ea1bd5a1a7e27e9d622`.