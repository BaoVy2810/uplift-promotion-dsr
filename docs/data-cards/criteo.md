# Data card: Criteo Uplift Prediction

> [!TIP]
> **Báo cáo EDA:** [`criteo_eda_summary.md`](criteo_eda_summary.md)  
> Notebook: [`../../lab/notebooks/03_criteo_eda.ipynb`](../../lab/notebooks/03_criteo_eda.ipynb)  
> Quyết định thiết kế: [`../decisions/D-006-criteo-design.md`](../decisions/D-006-criteo-design.md)

## 1. Nguồn
- Criteo. (n.d.). *criteo-uplift* [Data set]. Hugging Face. https://huggingface.co/datasets/criteo/criteo-uplift (ngày tải: được ghi trong manifest cục bộ khi tải).
- Tệp được dùng: `criteo-research-uplift-v2.1.csv.gz`; revision đã xác minh: `2424920019e49d52d72c13ac1143ec5d53af276b`.
- Công bố kèm nghiên cứu benchmark: Diemert, E., Betlei, A., Renaudin, C., & Amini, M.-R. (2018). *A large scale benchmark for uplift modeling*. AdKDD Workshop, KDD 2018. Bản mở rộng/arXiv: Diemert et al. (2021).
- Tập hợp nhiều thử nghiệm incrementality: một phần dân số bị ngăn không bị nhắm quảng cáo.
- **Giấy phép dữ liệu:** dataset card của Hugging Face ghi `cc-by-nc-sa-4.0` (Creative Commons Attribution-NonCommercial-ShareAlike 4.0 International). Khi sử dụng, ghi công Criteo và nguồn; không dùng thương mại; nếu chia sẻ bản chuyển đổi/phái sinh thì áp dụng cùng giấy phép. Repository này không phân phối dữ liệu: không commit CSV, Parquet hoặc bản trích xuất. [Dataset card và license](https://huggingface.co/datasets/criteo/criteo-uplift).
- MIT trong file `LICENSE` của repository chỉ áp dụng cho code gốc của repository, không thay thế hoặc mở rộng license dữ liệu Criteo.

## 2. Cách tải
- Loader dùng `huggingface_hub` để tải revision được ghim, lưu SHA-256, dung lượng, revision và thời điểm ghi nhận vào `data/raw/criteo/source_manifest.json` (manifest local, không commit). Khi nạp, loader đối chiếu CSV.GZ với SHA-256 chuẩn bên dưới kể cả khi Parquet đã được cache; nếu chỉ còn Parquet, loader yêu cầu manifest có checksum nguồn khớp.
- Loader tải revision được ghim, ghi manifest ngày 07/12/2026, SHA-256 `2716e1bf0fd157a93b5bf86924d9088419dfbac2022c6cd90030220634f616dc`, dung lượng 311.422.618 byte; xác nhận 13.979.592 dòng và 16 cột. Các phép tổng hợp tỷ lệ nhóm, outcome, ATE và SMD chạy trên full Parquet bằng DuckDB. Kiểm định nhanh và dị biệt theo tứ phân vị dùng mẫu phân tầng 10% theo `treatment` × `visit`.
- Cache cục bộ tại `data/raw/criteo/`, Parquet tại `data/interim/criteo/`. **Không commit dữ liệu.** EDA đã chạy; xem [`criteo_eda_summary.md`](criteo_eda_summary.md) và CSV trong `lab/reports/tables/criteo_eda/`.

## 3. Quy mô (mô tả gốc)
- Dòng (full): 13.979.592
- Tỷ lệ visit trung bình: khoảng 4,70%
- Tỷ lệ conversion trung bình: khoảng 0,29%
- Tỷ lệ can thiệp: khoảng 85% (nhóm đối chứng nhỏ)

Kết quả full dataset: treatment 85,000%; exposure 3,063%; visit 4,699%; conversion 0,2917%; không có dòng thiếu. Các tỷ lệ theo nhóm, ATE và SMD chi tiết được trình bày trong báo cáo EDA và các CSV, với `analysis_scope` ghi rõ phạm vi.

## 4. Can thiệp
| Cột | Ý nghĩa | Dùng trong khóa luận? |
|---|---|---|
| `treatment` | Công ty tham gia đấu giá RTB cho user (1) hay bị loại khỏi nhắm (0) | **Có  can thiệp ITT chính** |
| `exposure` | Công ty thắng đấu giá, user thực sự bị expose | **Không** dùng làm $T$ (không còn thuần RCT) |

Can thiệp là quảng cáo trực tuyến, không phải mã giảm giá. Chi phí chính là chi phí quảng cáo $c$; $\delta$ giả định khi phân tích độ nhạy.

## 5. Biến kết quả
- `visit`: có lượt ghé (label dày hơn) - **RQ2**
- `conversion`: có chuyển đổi - **RQ1** (lợi nhuận quan sát)

## 6. Đặc trưng
- `f0` … `f11`: 12 biến số ẩn danh.
- **Không dùng SHAP để diễn giải hành vi** trên Criteo (G-24.11.26 Mục 3.3). Phần “đặc trưng nào giải thích đáp ứng” của RQ2 chỉ trả lời bằng X5 và Hillstrom.

## 7. Hệ quả phương pháp
- $P(T=1) \approx 0,85$: transformed outcome phải dùng dạng có trọng số theo propensity can thiệp $e(X)$; kết quả $Z$ liên tục nên dùng hồi quy, không dùng biến đổi nhị phân/classification (Athey & Imbens, 2016; G-02.12.26).
- Nhóm đối chứng nhỏ: khoảng tin cậy conversion có thể rộng; EDA ghi nhận điều này trước khi mô hình hóa.

## 8. Hạn chế
- Đặc trưng ẩn danh: không gắn được ý nghĩa marketing.
- Tỷ lệ conversion rất thấp; nhóm đối chứng chiếm ~15% (chỉ 4.063 lượt chuyển đổi ở control trên toàn bộ dữ liệu), nên phương sai có thể dồn vào số ít quan sát này khi dùng biến đổi nhãn có trọng số.
- Dữ liệu ghép từ nhiều incrementality test: giả định SUTVA/khái quát cần nêu rõ.
- Mẫu phân tầng 10% dùng hàm `hash` của Polars (`pl.struct(...).hash(seed=42)`), mà Polars không bảo đảm giá trị băm giống hệt giữa các phiên bản khác nhau; các phiên bản gói đã được ghim trong `environment.yml` và `environment-lock-osx-arm64.yml` để tái lập (G-10.12.26 Mục 4.2).
- Điều kiện xác minh tải trước 08/12/2026 trong feedback G-02.12.26 đã đạt ngày 07/12/2026. Ảnh HTTP 403 cũ thuộc URL mirror X5 của scikit-uplift, không phải lỗi Criteo.

## 9. Xử lý trước khi dùng
- Báo cáo EDA hiện có bảng chia 60/20/20 phân tầng `treatment` × `visit`, seed 42, trên mẫu EDA 10%; tập mô hình hóa sau này phải được chia theo analysis plan trên phạm vi dữ liệu đã chốt.
- Không huấn luyện mô hình ở giai đoạn EDA.
