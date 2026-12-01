# D-005: Thiết kế sử dụng bộ X5 RetailHero

**Ngày:** 01/12/2026  
**Trạng thái:** Accepted  
**Related:** G-12.11.26 Bảng 7; G-24.11.26 Mục 3.3; G-26.11.26 Mục 2; notebook `02_x5_eda.ipynb`; RQ1, RQ2

## Context
X5 là bộ dữ liệu chính vì có lịch sử giao dịch trước can thiệp, cho phép tự xây đặc trưng hành vi. Cần chốt phạm vi mẫu, vai trò biến kết quả, cách đọc dữ liệu lớn và chia tập trước khi huấn luyện mô hình.

## Alternatives Considered
1. **Dùng cả 400.162 khách (kể cả không nhãn)** — không có `target`/`treatment` cho phần unlabeled; không đánh giá được uplift.
2. **Tự xử lý purchases trong pandas / MongoDB website** — không phù hợp quy mô và trộn dữ liệu nghiên cứu với CSDL minh họa, trái G-24.11.26.
3. **Dùng `fetch_x5` theo notebook scikit-uplift, sau đó Parquet + DuckDB/Polars và đặc trưng trước communication** — đúng nguồn thầy yêu cầu; API hiện tại tạm thời nạp purchases vào pandas trong bước fetch, nên máy chạy cần đủ RAM.

## Decision
- Chỉ phân tích 200.039 khách có nhãn trong `uplift_train`.
- Nguồn và API nạp liệu: `sklift.datasets.fetch_x5`; giữ đủ ba phần `train`, `clients`, `purchases`, cùng `target` và `treatment`. Cache theo data card X5, không chuyển dữ liệu gốc vào Git.
- Sau bước fetch, chuyển các CSV trong cache sang Parquet và dùng DuckDB/Polars cho lịch sử mua; không lưu dữ liệu X5 vào MongoDB ứng dụng.
- Can thiệp: `treatment_flg` (một lần liên lạc). Nhóm đối chứng: `treatment_flg = 0`.
- Biến kết quả: `target` (mua sau liên lạc) cho cả RQ2 (Qini/AUUC) và RQ1 (lợi nhuận quan sát $\Pi(S)$), vì X5 không có `visit`/`spend` tách riêng.
- Đặc trưng: RFM và hành vi giỏ hàng từ `purchases` (đã là lịch sử trước communication) + `age`/`gender` đã làm sạch. Gộp theo `transaction_id` trước khi cộng `purchase_sum`.
- Lưu Parquet tại `data/interim/x5/`; truy vấn DuckDB/Polars. Không đưa dữ liệu X5 vào MongoDB.
- Chia 60% train / 20% validation / 20% test, phân tầng `treatment` × `target`, seed 42. Test khóa đến khi đánh giá cuối.
- SHAP hành vi được phép trên X5.
- Chưa huấn luyện mô hình uplift.

## Rationale and Evidence
G-24.11.26 Mục 3.3 yêu cầu đúng các điểm trên. G-26.11.26 Mục 2 giải thích Hillstrom có dị biệt vừa phải, nên X5 là nơi kiểm tra RQ2 về đặc trưng hành vi. Pipeline và bảng EDA nằm ở `lab/reports/tables/x5_eda/`.

Lần chạy ngày 02/12/2026: endpoint `fetch_x5` của scikit-uplift trả HTTP 403. EDA đã hoàn tất trên ba CSV local cùng schema trong `data/raw/x5/`; URL provenance của bản local cần được xác nhận trước khi trích dẫn trong luận văn. ATE thô của `target` là +3,32 điểm phần trăm (KTC 95%: +2,90 đến +3,75); đây là EDA, chưa phải kết quả mô hình uplift.

## Consequences
- Lợi ích: tái lập được trên máy cá nhân, tránh leakage thời gian, đúng vai trò bộ chính.
- Hạn chế: `target` vừa là proxy kinh tế vừa là nhãn mô hình; biên lợi nhuận $m$ và $\delta$ vẫn giả định.
- Rủi ro: age bất thường, khách không có lịch sử mua. Đã gắn cờ `age_invalid` và `no_pre_purchase`.
