"""Bước 5: tạo data/processed/offers.csv gồm 3 gói ưu đãi GIẢ ĐỊNH.

Chạy từ gốc repo:  python -m src.model_driven.offers [--gamma 0.5]

GIẢ ĐỊNH (không có trong dữ liệu X5):
- X5 chỉ có MỘT loại tác động (treatment_flg: gửi / không gửi SMS) và KHÔNG có chi phí ưu đãi.
- Gói "Chuẩn" = gói tương ứng với treatment thật trong X5, nên hệ số k = 1.
  Chi phí 10.000đ/khách là GIẢ ĐỊNH; dữ liệu X5 gốc tính tiền bằng rúp.
- Gói "Nhẹ" (5.000đ) và "Mạnh" (20.000đ) là gói GIẢ ĐỊNH. Uplift của chúng được suy ra từ
  uplift của gói Chuẩn nhân với hệ số hiệu quả:
      k = (chi phí / 10.000) ** gamma,   gamma mặc định 0.5 (lợi suất giảm dần theo chi phí).
"""
import argparse
import sys

import pandas as pd

from src.config import CHI_PHI_CHUAN, GAMMA
from src.paths import DATA_PROCESSED

sys.stdout.reconfigure(encoding="utf-8")

# (mã gói, tên gói, chi phí mỗi khách tính bằng đồng, ghi chú)
GOI = [
    ("nhe", "Nhẹ", 5_000, "GIẢ ĐỊNH: gói và chi phí đều giả định"),
    ("chuan", "Chuẩn", 10_000, "Ứng với treatment thật trong X5 (k = 1); chi phí 10.000đ là GIẢ ĐỊNH; X5 gốc tính bằng rúp"),
    ("manh", "Mạnh", 20_000, "GIẢ ĐỊNH: gói và chi phí đều giả định"),
]


def make_offers(gamma: float = GAMMA) -> pd.DataFrame:
    """Bảng gói ưu đãi với hệ số hiệu quả k theo gamma."""
    df = pd.DataFrame(GOI, columns=["ma_goi", "ten_goi", "chi_phi_moi_khach", "ghi_chu"])
    df["gamma"] = gamma
    df["k"] = (df["chi_phi_moi_khach"] / CHI_PHI_CHUAN) ** gamma
    df["gia_dinh"] = True  # mọi chi phí và hệ số k đều là giả định
    return df[["ma_goi", "ten_goi", "chi_phi_moi_khach", "gamma", "k", "gia_dinh", "ghi_chu"]]


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gamma", type=float, default=GAMMA)
    args = ap.parse_args()

    offers = make_offers(args.gamma)
    out = DATA_PROCESSED / "offers.csv"
    offers.to_csv(out, index=False, encoding="utf-8-sig")
    print(f"Gói ưu đãi (GIẢ ĐỊNH), gamma = {args.gamma}:")
    print(offers.drop(columns="ghi_chu").to_string(index=False))
    print(f"\nĐã lưu {out.relative_to(DATA_PROCESSED.parents[1])}")


if __name__ == "__main__":
    main()
