# D-005: Thiết kế sử dụng bộ X5 RetailHero

**Ngày:** 07/12/2026
**Trạng thái:** Accepted (provenance và kiểm tra dữ liệu được cập nhật theo G-02.12.26)
**Related:** G-12.11.26 Bảng 7; G-24.11.26 Mục 3.3; G-26.11.26 Mục 2; notebook `02_x5_eda.ipynb`; RQ1, RQ2

## Context
X5 là bộ dữ liệu chính vì có lịch sử giao dịch trước can thiệp, cho phép tự xây đặc trưng hành vi. Cần chốt phạm vi mẫu, vai trò biến kết quả, cách đọc dữ liệu lớn và chia tập trước khi huấn luyện mô hình.

## Alternatives Considered
1. **Dùng cả 400.162 khách (kể cả không nhãn)** - không có `target`/`treatment` cho phần unlabeled; không đánh giá được uplift.
2. **Tự xử lý purchases trong pandas / MongoDB website** - không phù hợp quy mô và trộn dữ liệu nghiên cứu với CSDL minh họa, trái G-24.11.26.
3. **Dùng CSV từ trang cuộc thi ODS.ai, sau đó Parquet + DuckDB/Polars** - nguồn em đã tải; tránh mirror `fetch_x5` hiện trả HTTP 403 và tránh fetcher nạp toàn bộ `purchases` vào pandas.

## Decision
- Chỉ phân tích 200.039 khách có nhãn trong `uplift_train`.
- Nguồn chính: X5 Retail Group (2019), trang dữ liệu cuộc thi [ODS.ai](https://ods.ai/competitions/x5-retailhero-uplift-modeling/data), tệp `retailhero-uplift.zip` (596 MB theo trang nguồn). CSV giải nén đặt tại `data/raw/x5/`. `fetch_x5` chỉ là mirror dự phòng khi truy cập được và phải qua cùng kiểm tra số dòng/checksum.
- Loader ghi SHA-256 và số byte vào `data/raw/x5/source_manifest.json` (file local, không commit), đồng thời so checksum với giá trị đã kiểm tra. Kết quả hiện tại: `clients.csv` 400.162 dòng; `purchases.csv` 45.786.568 dòng; `uplift_train.csv` 200.039 dòng. SHA-256 lần kiểm tra: clients `0135e7a3dfb2174c0fff4033cc895c070794e3c19bf5a6b2a685f4acde32e7ba`; purchases `a9e132e3dde95655a0074622bb93af0616b7c4f047e71c4ce7322e2fe6d262c1`; uplift_train `ae3dc4c17e98426fa4233fa03421328d259b8720e56ad0380b260ca2edd19bd4`.
- Ngày tải bản CSV cần điền theo ngày em tải trong data card; ngày kiểm tra checksum tự động được ghi trong manifest.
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

Lần chạy EDA ngày 07/12/2026 trên CSV ODS.ai: outcome `target` có ATE thô +3,32 điểm phần trăm (KTC 95%: +2,90 đến +3,75), chưa phải kết quả mô hình uplift. Hình theo RFM cho thấy monetary Q4 có mức nền control 80,38% và ATE +1,04 điểm %; frequency Q4 có mức nền 87,06% và ATE +1,37 điểm %. Baseline tăng trong khi ATE giảm ở các tứ phân vị cao, phù hợp giả thuyết thăm dò “sure things” Thầy đã góp ý; cần kiểm định bằng so sánh chính sách trên tập đánh giá đã khóa.

Nguồn dữ liệu hiện được xác định là ODS.ai theo trang em cung cấp. Trang dữ liệu không nêu license; không gán MIT cho dataset. Ghi nhận 403 chỉ áp dụng cho mirror scikit-uplift (`sklift.s3.eu-west-2.amazonaws.com/uplift_train.csv.gz`), không phải trang ODS.ai.

## Consequences
- Lợi ích: tái lập được trên máy cá nhân, tránh leakage thời gian, đúng vai trò bộ chính.
- Hạn chế: `target` vừa là proxy kinh tế vừa là nhãn mô hình; biên lợi nhuận $m$ và $\delta$ vẫn giả định.
- Rủi ro dữ liệu đã kiểm tra: tuổi bất thường được gắn cờ `age_invalid`; `no_pre_purchase` không biến thiên ở mẫu hiện tại. `first_redeem_date` đã audit và bị loại vì tỷ lệ sau cutoff khác biệt có ý nghĩa.
- Audit `first_redeem_date` đã chạy với cutoff `2019-03-18 23:40:03`: tỷ lệ sau cutoff 11,492% treatment và 11,104% control; chênh lệch +0,389 điểm % (KTC 95%: +0,111 đến +0,666; p = 0,0060). Theo hướng dẫn G-02.12.26, loại trường này và không tạo biến phái sinh làm feature.
- Cân nhắc fairness với `age`/`gender` được tách thành D-007; quyết định dùng các biến này trong mô hình phải thống nhất với Research Brief.
- ODS.ai không nêu điều khoản cấp phép rõ trên trang dữ liệu. Chỉ sử dụng cho nghiên cứu học thuật, không phân phối lại dữ liệu; xác nhận cách diễn đạt này với giảng viên trước khi nộp luận văn.
