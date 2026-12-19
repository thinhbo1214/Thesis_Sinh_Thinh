"""Đường dẫn dùng chung, tính theo gốc repo (không phụ thuộc thư mục hiện tại)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]  # src/paths.py -> gốc repo

DATA_RAW = ROOT / "data" / "raw"                       # dữ liệu gốc, không đẩy lên GitHub
DATA_DUNNHUMBY = DATA_RAW / "dunnhumby"                # 8 CSV gốc Dunnhumby "The Complete Journey" (gitignore)
DATA_THINH = ROOT / "data" / "interim" / "dunnhumby_thinh"  # file trung gian của Thịnh (gitignore)
DATA_PROCESSED = ROOT / "data" / "processed"           # dữ liệu do code sinh ra; chỉ CSV tổng hợp được commit
DATA_HO = DATA_PROCESSED / "ho"                        # kết quả TỪNG HỘ (có household_key) - gitignore, chỉ để local
DATA_APP = DATA_PROCESSED / "app"                      # dữ liệu cho giao diện (có household_key) - gitignore
FIGURES = ROOT / "outputs" / "figures"


def tao_thu_muc() -> None:
    """Tạo các thư mục đầu ra nếu chưa có."""
    for d in (DATA_PROCESSED, DATA_HO, DATA_APP, FIGURES):
        d.mkdir(parents=True, exist_ok=True)
