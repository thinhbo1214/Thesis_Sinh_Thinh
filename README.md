# DSS phân bổ ưu đãi khách hàng

Khóa luận: "Xây dựng hệ thống hỗ trợ ra quyết định phân bổ ưu đãi khách hàng dựa trên học máy nhân quả và phương pháp
vượt trội đa tiêu chí". Luồng: RFM → uplift (X-learner) → PROMETHEE I/II/III → quy hoạch tuyến tính, trên dữ liệu
Dunnhumby "The Complete Journey". Chi tiết: `docs/luong_he_thong.md`, `CLAUDE.md`.

Dữ liệu gốc **không** có trong repo: chép 8 CSV Dunnhumby vào `data/raw/dunnhumby/` và các file trung gian của phần A
vào `data/interim/dunnhumby_thinh/`.

## 1. Cài đặt (Windows, Python 3.13)

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
```

## 2. Tạo dữ liệu cho giao diện

```
.venv\Scripts\python -m src.run_all                 # cả luồng, khoảng 80 giây; bước cuối ghi data/processed/app/
```

Nếu các bước trước đã chạy rồi, chỉ cần xuất lại dữ liệu cho giao diện:

```
.venv\Scripts\python -m src.model_driven.app_data
```

`data/processed/app/` có dữ liệu từng hộ nên nằm trong `.gitignore`, không commit.

## 3. Chạy giao diện

Bấm đúp `run_app.bat`, hoặc:

```
.venv\Scripts\streamlit run app/streamlit_app.py
```

Trình duyệt mở `http://localhost:8501`. Thanh bên trái chỉnh trọng số PROMETHEE, ngân sách B, ngưỡng uplift, trọng số
RFM, mô hình uplift, hàm ưu tiên; 7 trang: Tổng quan, Phân khúc RFM, Mức ưu đãi, PROMETHEE, Phân bổ, Độ nhạy,
Kiểm chứng RFM. Hướng dẫn chi tiết: `notes/tuan-3/bao-cao-giao-dien.md`.

## 4. Kiểm tra

```
.venv\Scripts\python -m pytest tests -v             # gồm tests/test_app.py (giao diện, dữ liệu giả 200 hộ)
```
