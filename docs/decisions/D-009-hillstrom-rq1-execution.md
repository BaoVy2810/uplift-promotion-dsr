# D-009: Thực thi RQ1 Hillstrom

Ngày: 18/12/2026 | Trạng thái: Accepted cho lần chạy RQ1 Hillstrom theo `analysis-plan-v2.8`

## Căn cứ và phạm vi

G-18.12.26 yêu cầu tiếp tục hoàn tất Hillstrom RQ1 trước khi chuyển sang X5. Quyết định này chỉ khóa chi tiết thực thi còn thiếu; không sửa `docs/analysis_plan.md` v2.8. Cặp chính là `men` so với `control`; `women` so với `control` được báo cáo riêng như kiểm tra độ vững. Kết quả dùng `conversion` để huấn luyện và đánh giá lợi nhuận, đồng thời báo cáo chênh lệch `spend` quan sát được.

## Huấn luyện và xếp hạng

- Dùng cùng đặc trưng, LightGBM, CausalForest, 5-fold stratified cross-fitting và 5 seed đã khóa trong D-008. Phân tầng theo treatment × conversion; mọi điểm dùng để chọn khách là ngoài fold.
- Điểm của chính sách theo xác suất mua (response baseline) là \(P(Y=1 \mid X, T=1)\), tức xác suất conversion của nhóm được điều trị. Điểm uplift gồm S/T/X-Learner, class transformation và Causal Forest.
- Policy 1 xếp hạng ngẫu nhiên; Policy 2 xếp theo xác suất mua (response baseline); Policy 3 xếp theo từng điểm uplift; Policy 4 xếp theo `tau_hat * m - delta * pT_hat - c`, chỉ chọn khách có điểm dương. Mỗi họ uplift được giữ thành một dòng riêng, không chọn mô hình tốt nhất sau khi xem kết quả.
- Chữ “propensity” trong câu RQ1 của Analysis Plan v2.8 chỉ chính sách theo xác suất mua \(P(Y=1 \mid X, T=1)\). Plan đã khóa nên không sửa. Khóa luận dùng thuật ngữ của đề cương mục 3.2: “theo xác suất mua (response baseline)”.
- Với mỗi seed, tạo OOF score cho từng khách; điểm dùng để lập danh sách chính sách là trung bình OOF score qua năm seed. Ngân sách dùng lưới 5%, 10%, 20%, 30%, 40%, 50%, 100%; `m=10`, `c={0.01,0.05,0.1,0.5}`, `delta={0,1,2,3,5}` theo Analysis Plan.

## Đánh giá

- Trên từng tập khách được chọn, tính conversion uplift và lợi nhuận quan sát theo công thức trong Analysis Plan; không cộng các dự đoán lợi nhuận của mô hình để tự đánh giá chính sách.
- Với `spend`, báo cáo **gross incremental spend**: số khách được chọn nhân chênh lệch chi tiêu trung bình treatment–control trong nhóm đó. Không gọi đây là lợi nhuận ròng: Analysis Plan chưa ấn định biên lợi nhuận `g` hay tỷ lệ giảm giá `d` cho spend.
- Nếu Policy 4 không có khách nào có điểm dự đoán dương, `n_selected=0`, lợi nhuận và incremental spend được ghi là 0; uplift/rates không xác định được nếu không có cả hai nhánh trong nhóm được chọn thì để trống.
- Bootstrap ghép cặp 1.000 lần trên cùng các khách hàng, so chênh lệch từng chính sách với response baseline ở ngân sách 20%, `c=0.05`, `delta=1`. Điểm tham chiếu này được chọn ngày 18/12/2026 khi dựng lượt chạy: nó nằm trong lưới độ nhạy, và ngân sách 20% cũng là tình huống tác vụ G-18.12.26. Khoảng tin cậy 95% là mô tả bất định của chênh lệch trên mẫu này.
- Lưới độ nhạy đầy đủ được lưu dưới dạng ước lượng điểm. D-010 mở bootstrap cho cả lưới ngân sách tại đúng `c=0.05`, `delta=1`; các ô còn lại của lưới chi phí vẫn chỉ là ước lượng điểm.

## Tệp và truy xuất

- Mã: `lab/src/uplift_lab/rq1.py`, `lab/scripts/train_hillstrom_rq1.py`.
- Kết quả: `lab/reports/tables/hillstrom_modeling/hillstrom_rq1_policy_metrics.csv` và `hillstrom_rq1_paired_bootstrap.csv`.
- Lượt 18/12 (tham chiếu, working tree chưa commit): `abb842e43bb5411592ffd9fe87fa932d`, dựa trên commit `043c76a3a54a4cf89d17a574fd5f44719f059210`. Mã băm “source bundle” ghi kèm lượt đó không do `rq1.py` hay `train_hillstrom_rq1.py` tạo ra, nên không dùng làm căn cứ tái lập. Checksum dataset là `bab6578f60db5d792f1c2372c502f029152a5249cf5ea84390f3b7f885d7234f`.
- **Lượt chính thức thay thế (21/12/2026, chạy từ commit sạch, cùng seed, kèm bootstrap toàn lưới ngân sách D-010):** MLflow run `aa361ffbc5fd4ea1bd5a1a7e27e9d622`, commit SHA `bf3810867622d32fd40a7d57e1a532f7aeccd9e0` (`git status` sạch), dataset SHA-256 `bab6578f60db5d792f1c2372c502f029152a5249cf5ea84390f3b7f885d7234f`. Kết quả `hillstrom_rq1_policy_metrics.csv` và bootstrap tại điểm tham chiếu `k=20%, c=0.05, delta=1.0` **khớp hoàn toàn** với lượt `abb842e43bb5411592ffd9fe87fa932d`.
- Một số policy 4 chỉ chọn rất ít khách hoặc không có đủ cả treatment/control trong tập được chọn. Khi không chọn ai, lợi nhuận/spend tăng thêm bằng 0; khi không có đủ hai nhánh, uplift và lợi nhuận không ước lượng được và để trống trong CSV. Chỉ bắt đầu X5 sau khi hoàn tất và rà soát lượt Hillstrom RQ1.
