# Data card: Criteo Uplift Prediction

> [!TIP]
> **Báo cáo EDA:** [`criteo_eda_summary.md`](criteo_eda_summary.md)  
> Notebook: [`../../lab/notebooks/03_criteo_eda.ipynb`](../../lab/notebooks/03_criteo_eda.ipynb)  
> Quyết định thiết kế: [`../decisions/D-006-criteo-design.md`](../decisions/D-006-criteo-design.md)

## 1. Nguồn
- Criteo AI Lab. Trang mô tả: https://ailab.criteo.com/criteo-uplift-prediction-dataset/
- Công bố kèm nghiên cứu benchmark: Diemert, E., Betlei, A., Renaudin, C., & Amini, M.-R. (2018). *A large scale benchmark for uplift modeling*. AdKDD Workshop, KDD 2018. Bản mở rộng/arXiv: Diemert et al. (2021).
- Tập hợp nhiều thử nghiệm incrementality: một phần dân số bị ngăn không bị nhắm quảng cáo.
- Điều khoản: dữ liệu công bố cho nghiên cứu. Chỉ dùng học thuật, không phân phối lại, không commit file gốc. Drive (nếu có) chỉ chia sẻ với Giảng viên hướng dẫn.

## 2. Cách tải
- Tải qua API chuẩn của scikit-uplift: `sklift.datasets.fetch_criteo(target_col="all", treatment_col="all", data_home="data/raw", dest_subdir="criteo")`. Gói phân phối mô tả đây là bản sao của Criteo AI Lab; API trả đủ 12 đặc trưng, hai outcome và hai cột treatment/exposure.
- Notebook tham khảo của thư viện: [EDA_Criteo_dataset.ipynb](https://github.com/maks-sh/scikit-uplift/blob/master/notebooks/EDA_Criteo_dataset.ipynb). API đọc dataset đầy đủ vào pandas khi nạp; pipeline chuyển file cache sang Parquet theo luồng và tạo mẫu EDA phân tầng 10% theo `treatment` × `visit`. Khi mô hình hóa sau này, dùng full Parquet.
- Cache cục bộ tại `data/raw/criteo/`, Parquet tại `data/interim/criteo/`. **Không commit dữ liệu.** Trong lần chạy hiện tại, mirror scikit-uplift không tải được nên chưa có kết quả EDA.

## 3. Quy mô (mô tả gốc)
- Dòng (full): 13.979.592
- Tỷ lệ visit trung bình: khoảng 4,70%
- Tỷ lệ conversion trung bình: khoảng 0,29%
- Tỷ lệ can thiệp: khoảng 85% (nhóm đối chứng nhỏ)

Số liệu EDA cụ thể lấy từ `lab/reports/tables/criteo_eda/`, không chép tay.

## 4. Can thiệp
| Cột | Ý nghĩa | Dùng trong khóa luận? |
|---|---|---|
| `treatment` | Công ty tham gia đấu giá RTB cho user (1) hay bị loại khỏi nhắm (0) | **Có — can thiệp ITT chính** |
| `exposure` | Công ty thắng đấu giá, user thực sự bị expose | **Không** dùng làm $T$ (không còn thuần RCT) |

Can thiệp là quảng cáo trực tuyến, không phải mã giảm giá. Chi phí chính là chi phí quảng cáo $c$; $\delta$ giả định khi phân tích độ nhạy.

## 5. Biến kết quả
- `visit`: có lượt ghé (label dày hơn) — **RQ2**
- `conversion`: có chuyển đổi — **RQ1** (lợi nhuận quan sát)

## 6. Đặc trưng
- `f0` … `f11`: 12 biến số ẩn danh.
- **Không dùng SHAP để diễn giải hành vi** trên Criteo (G-24.11.26 Mục 3.3). Phần “đặc trưng nào giải thích đáp ứng” của RQ2 chỉ trả lời bằng X5 và Hillstrom.

## 7. Hệ quả phương pháp
- $P(T=1) \approx 0,85$: Class Transformation phải dùng dạng có trọng số theo propensity can thiệp $e(X)$, không dùng $Z = YT + (1-Y)(1-T)$ của trường hợp $P(T=1)=0,5$ (G-26.11.26 Mục 4.3).
- Nhóm đối chứng nhỏ: khoảng tin cậy conversion có thể rộng; EDA ghi nhận điều này trước khi mô hình hóa.

## 8. Hạn chế
- Đặc trưng ẩn danh: không gắn được ý nghĩa marketing.
- Tỷ lệ conversion rất thấp.
- Dữ liệu ghép từ nhiều incrementality test: giả định SUTVA/khái quát cần nêu rõ.
- EDA trên bản 10% không thay thế đánh giá trên full file.

## 9. Xử lý trước khi dùng
- Chia 60/20/20 phân tầng `treatment` × `visit`, seed 42.
- Không huấn luyện mô hình ở giai đoạn EDA.
