"""Đọc dữ liệu Dunnhumby "The Complete Journey" (bản gốc, 8 CSV) và file trung gian của Thịnh.

- Thời gian là số thứ tự ngày `DAY` (1..711), không có ngày lịch.
- Bản gốc ghi giảm giá bằng SỐ ÂM (RETAIL_DISC, COUPON_DISC, COUPON_MATCH_DISC). Loader ĐỔI DẤU (x -> -x) để mọi chỗ
  sau đọc "giảm bao nhiêu tiền" trực tiếp. Dùng đổi dấu, không dùng abs(): bản gốc có 36 dòng RETAIL_DISC > 0
  (bất thường) - đổi dấu giữ chúng là số âm, đúng như công thức PRE_DISCOUNT_SHARE của Thịnh.
- transaction_data.csv (~135 MB): chỉ đọc cột cần, dtypes gọn (int32 / float32; BASKET_ID cần int64).
- causal_data.csv KHÔNG đọc.

Dùng:  from src import dunnhumby as dh;  tx = dh.doc_giao_dich();  d = dh.doc_tat_ca()
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

from src.paths import DATA_DUNNHUMBY, DATA_THINH

DISC_COLS = ("RETAIL_DISC", "COUPON_DISC", "COUPON_MATCH_DISC")

TX_DTYPES = {
    "household_key": "int32", "BASKET_ID": "int64", "DAY": "int32", "PRODUCT_ID": "int32",
    "QUANTITY": "int32", "SALES_VALUE": "float32", "STORE_ID": "int32", "RETAIL_DISC": "float32",
    "TRANS_TIME": "int32", "WEEK_NO": "int32", "COUPON_DISC": "float32", "COUPON_MATCH_DISC": "float32",
}
TX_COLS_MAC_DINH = ["household_key", "BASKET_ID", "DAY", "PRODUCT_ID", "SALES_VALUE",
                    "RETAIL_DISC", "COUPON_DISC", "COUPON_MATCH_DISC"]


def _file(ten: str, thu_muc: Path) -> Path:
    p = thu_muc / ten
    if not p.exists():
        raise FileNotFoundError(f"Không thấy {p}. Xem notes/tuan-3/task-tuan-3.md mục 2 để chép dữ liệu vào.")
    return p


def doi_dau_giam_gia(df: pd.DataFrame) -> pd.DataFrame:
    """Đổi dấu các cột giảm giá (âm trong bản gốc -> dương). Sửa tại chỗ và trả về df."""
    for c in DISC_COLS:
        if c in df.columns:
            df[c] = -df[c] + 0.0  # + 0.0 để -0.0 thành 0.0
    return df


def doc_giao_dich(cot: list[str] | None = None, thu_muc: Path = DATA_DUNNHUMBY) -> pd.DataFrame:
    """transaction_data.csv với các cột `cot` (mặc định TX_COLS_MAC_DINH), giảm giá đã đổi sang dương."""
    cot = list(cot or TX_COLS_MAC_DINH)
    df = pd.read_csv(_file("transaction_data.csv", thu_muc), usecols=cot,
                     dtype={c: TX_DTYPES[c] for c in cot})
    return doi_dau_giam_gia(df)


def doc_bang(ten: str, thu_muc: Path = DATA_DUNNHUMBY) -> pd.DataFrame:
    """Đọc một bảng nhỏ: campaign_table, campaign_desc, coupon, coupon_redempt, hh_demographic, product."""
    if ten in ("transaction_data", "causal_data"):
        raise ValueError(f"Dùng doc_giao_dich() cho transaction_data; causal_data không đọc trong luồng này")
    return pd.read_csv(_file(f"{ten}.csv", thu_muc))


def doc_tat_ca(thu_muc: Path = DATA_DUNNHUMBY) -> dict[str, pd.DataFrame]:
    """Các bảng cần cho RFM, mức ưu đãi và kiểm chứng."""
    return dict(
        tx=doc_giao_dich(thu_muc=thu_muc),
        campaigns=doc_bang("campaign_table", thu_muc)[["household_key", "CAMPAIGN", "DESCRIPTION"]],
        camp_desc=doc_bang("campaign_desc", thu_muc)[["CAMPAIGN", "DESCRIPTION", "START_DAY", "END_DAY"]],
        redemptions=doc_bang("coupon_redempt", thu_muc)[["household_key", "DAY", "COUPON_UPC", "CAMPAIGN"]],
        coupons=doc_bang("coupon", thu_muc)[["COUPON_UPC", "PRODUCT_ID", "CAMPAIGN"]],
    )


def doc_thinh(ten: str, thu_muc: Path = DATA_THINH) -> pd.DataFrame:
    """Đọc file trung gian của Thịnh, ví dụ doc_thinh('hh_campaign'). Đổi HOUSEHOLD_KEY -> household_key."""
    df = pd.read_csv(_file(f"{ten}.csv", thu_muc), encoding="utf-8-sig")
    return df.rename(columns={"HOUSEHOLD_KEY": "household_key"})
