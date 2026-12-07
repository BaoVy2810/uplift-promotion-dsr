# D-002: Lựa chọn và quản lý môi trường phân tích dữ liệu Python

Ngày: 26/11/2026 (Cập nhật: 07/12/2026) | Trạng thái: Đã cập nhật
Liên quan: G-24.11.26 (Mục 5, 6.2); Issue #2

## Bối cảnh
Nghiên cứu đòi hỏi sử dụng nhiều thư viện về suy luận nhân quả và học máy (scikit-learn, LightGBM, scikit-uplift, CausalML, EconML, SHAP) cùng các công cụ xử lý dữ liệu (DuckDB, Polars, PyArrow). Các thư viện causal machine learning có các phụ thuộc nhị phân C/C++ và OpenMP, dễ phát sinh xung đột phiên bản nếu không được quản lý chặt chẽ. Cần thiết lập môi trường chuẩn hóa, giảm thiểu rủi ro xung đột và có khả năng tái lập trên máy mới.

## Các phương án
1. **Python 3.11 qua Conda/Mamba kèm lock file:**
   - *Ưu điểm:* Quản lý tốt các thư viện phụ thuộc C/Fortran qua `conda-forge`; hỗ trợ xuất chính xác danh mục gói; phù hợp cho các gói Causal ML.
   - *Nhược điểm:* Dung lượng cài đặt môi trường ban đầu tương đối lớn.
2. **Python Virtualenv (venv/pip) đơn thuần:**
   - *Ưu điểm:* Nhẹ, tích hợp sẵn trong Python standard library.
   - *Nhược điểm:* Dễ gặp lỗi biên dịch C++ trên một số hệ điều hành khi cài đặt CausalML / EconML; khó quản lý xung đột binary.
3. **Docker Container toàn diện cho Data Science:**
   - *Ưu điểm:* Cô lập môi trường hệ điều hành.
   - *Nhược điểm:* Phức tạp hơn khi tương tác trực tiếp qua JupyterLab/IDE trên máy cá nhân trong giai đoạn EDA ban đầu.

## Quyết định
- Chọn **Python 3.11** quản lý qua Conda (`environment.yml`), ghim phiên bản cụ thể cho các gói cốt lõi và kết hợp `pip` cho các thư viện uplift (`scikit-uplift`, `lightgbm`, `shap`, `econml`, `causalml`).
- Khóa toàn bộ phiên bản phụ thuộc trong tệp lock phân định theo kiến trúc hệ điều hành: `environment-lock-osx-arm64.yml` (đã loại bỏ dòng prefix cục bộ).
- Cố định `SEED = 42` trên toàn bộ pipeline (NumPy, Scikit-learn, LightGBM).
- Tách biệt rõ ràng: code thí nghiệm trong `lab/notebooks/`, code dùng chung đóng gói vào thư viện `lab/src/uplift_lab/` với cấu hình `pyproject.toml` và `pytest.ini`.

## Lý do và bằng chứng
- **Smoke tests:** [`lab/tests/test_smoke_uplift.py`](../lab/tests/test_smoke_uplift.py) có kiểm tra scikit-uplift/LightGBM, EconML và CausalML trên dữ liệu nhỏ. Thư viện tùy chọn hiện `SKIPPED` trong Python tối giản; nếu thiếu trong môi trường dự án `uplift-promotion-dsr`, test thất bại thay vì báo đạt giả. Chưa xác nhận kết quả chạy sau lần cập nhật 07/12.
- `pyproject.toml` khai báo `duckdb`, `polars`, `pyarrow` và `huggingface-hub`; `environment.yml` là môi trường khóa cho các gói causal-ML và phiên bản runtime.
- Các gói cốt lõi (scikit-uplift 0.5.1, LightGBM, SHAP, DuckDB, Polars) chạy ổn định trong quá trình thực hiện EDA Hillstrom (kết quả tính toán khớp hoàn toàn với kiểm tra độc lập của Thầy).
- Việc ghim phiên bản cụ thể trong `environment.yml` giúp giảm thiểu rủi ro trôi dạt phiên bản (version drift) khi cài đặt trên môi trường mới.

## Hệ quả
- Khi thiết lập trên máy mới cùng kiến trúc macOS arm64, môi trường có thể tái tạo bằng lệnh `conda env create -f environment-lock-osx-arm64.yml`.
- Với các hệ điều hành khác (Linux/Windows), sử dụng `environment.yml` để tạo môi trường tương đương.
- Nếu CausalML và EconML phát sinh xung đột ở các giai đoạn sau (Giai đoạn 2), sẽ tách nhánh môi trường thử nghiệm riêng cho Causal Forest mà không ảnh hưởng pipeline chính.

## Tham chiếu
G-24.11.26 (Mục 5); Issue #2.
