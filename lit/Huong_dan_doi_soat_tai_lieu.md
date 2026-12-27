# Đối soát tìm kiếm tài liệu

Chạy từ thư mục gốc repo. Thay đường dẫn tệp nguồn và workbook bằng đường dẫn trên máy. Ví dụ dưới đây lưu kết quả trong `Documents/Thesis_private`, bên ngoài repo.

```bash
EXPORTS_DIR="/duong-dan-den/csv & ris"
MATRIX_FILE="/duong-dan-den/Matrix.xlsx"
PRIVATE_DIR="$HOME/Documents/Thesis_private"
mkdir -p "$PRIVATE_DIR"
python lit/dedup.py "$EXPORTS_DIR" "$PRIVATE_DIR/doi-soat" --expected "$PRIVATE_DIR/expected_counts.csv"
python lit/screening_match.py "$PRIVATE_DIR/doi-soat/screening_base.csv" "$MATRIX_FILE" "$PRIVATE_DIR/so-sanh"
```

`expected_counts.csv` có hai cột `run_id,exported` lấy từ các lượt chính thức trong Search_log. Có thể truyền ZIP thay cho thư mục. S57 có 0 bản xuất. Script dừng nếu thiếu tệp hoặc số xuất lệch.

Xem `dedup_review.csv`, các cặp cùng tiêu đề khác năm và hai tệp so sánh trước khi chốt. `screening_to_base.csv` đối chiếu các dòng cơ sở dữ liệu; `base_not_in_screening.csv` liệt kê bản ghi mới chưa tìm thấy trong Screening. So khớp theo DOI hoặc tiêu đề là gợi ý cần rà lại khi mơ hồ.

Sau khi xem cặp trùng, có thể truyền `--overrides "$PRIVATE_DIR/dedup_overrides.csv"` với cột `source,target,reason`. Vị trí có dạng `S15:1` (tính từ bản ghi đầu tiên, trước khi lọc); target phải đứng trước source theo thứ tự giao thức. Target trống để giữ riêng. Không đưa dữ liệu xuất, tóm tắt hoặc danh sách đối soát lên Git.
