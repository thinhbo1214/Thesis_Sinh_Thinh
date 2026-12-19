"""Bước 6 (tuần 3): phương án = TỪNG HỘ, tiêu chí cho PROMETHEE.

Chạy từ gốc repo:  python -m src.model_driven.alternatives [--model x|dr]

Đầu vào:
  RFM, gói và chi phí theo hạng: tính lại bằng src/model_driven/rfm.py (dữ liệu gốc Dunnhumby)
  data/processed/ho/hh_uplift.csv   uplift từng hộ của phần A (cột uplift_x / uplift_dr)
Đầu ra:
  data/processed/ho/alternatives.csv   mỗi hộ một dòng (có household_key -> chỉ local)

Tiêu chí của hộ i (task tuần 3, mục 3.4):
  uplift   = uplift dự đoán của phần A (USD/tuần)                        max
  S        = điểm RFM tổng R + F + 3M (5..25)                            max
  chi_phi  = c_i = gói nếu được gửi x p_redeem_cost(hạng)  (USD)         min
Gói của hộ = gói của hạng; hạng có gói 0 (Ngủ đông) chỉ nhận P10 khi uplift > 0 (goi = 0 nếu uplift <= 0).
Tiêu chí chi_phi dùng gói "nếu được gửi" cho MỌI hộ (để so sánh được), LP mới loại hộ uplift <= 0.
Từ 19/12/2026 (C.CHI_HO_OVERLAP): nếu bảng uplift có cột trong_overlap thì chỉ giữ hộ trong vùng overlap làm phương án;
RFM, hạng, gói, p_redeem vẫn tính trên mọi hộ (rfm.run), chỉ tập phương án nhỏ lại.
"""
import argparse
import sys

import numpy as np
import pandas as pd

from src import config as C
from src.model_driven import rfm
from src.paths import DATA_HO, tao_thu_muc

COLS = ["household_key", "tier", "tier_name", "R", "F", "M", "S", "monetary", "offer_value", "goi",
        "p_redeem_cost", "uplift", "chi_phi", "du_dieu_kien"]


def build(h: pd.DataFrame, uplift: pd.DataFrame, model: str = C.MODEL, nguong: float = 0.0,
          chi_overlap: bool = C.CHI_HO_OVERLAP) -> pd.DataFrame:
    """h: bảng từng hộ của rfm.run() (đã có offer_value, offer_if_persuadable, p_redeem_cost, expected_cost).
    uplift: household_key + cột uplift_x / uplift_dr (+ trong_overlap nếu có). nguong: hộ đủ điều kiện khi
    uplift > nguong (mặc định 0). chi_overlap: bỏ hộ có trong_overlap = False (khi bảng uplift có cột này)."""
    col = C.UPLIFT_COL[model]
    cot = ["household_key", col] + (["trong_overlap"] if "trong_overlap" in uplift.columns else [])
    df = h.merge(uplift[cot], on="household_key", how="left", validate="one_to_one")
    thieu = df[col].isna().sum()
    if thieu:
        raise ValueError(f"{thieu} hộ có RFM nhưng thiếu uplift ({col})")
    if chi_overlap and "trong_overlap" in df.columns:
        df = df[df["trong_overlap"].astype(bool)].copy()
    df["uplift"] = df[col]
    df["du_dieu_kien"] = df["uplift"] > nguong
    df["goi"] = np.where(df["offer_value"] > 0, df["offer_value"],
                         np.where(df["du_dieu_kien"], df["offer_if_persuadable"], 0.0))
    df["chi_phi"] = df["expected_cost"]  # = offer_if_persuadable * p_redeem_cost
    return df[COLS].sort_values("household_key").reset_index(drop=True)


def run(model: str = C.MODEL, r: dict | None = None, uplift: pd.DataFrame | None = None) -> pd.DataFrame:
    r = r or rfm.run()
    uplift = uplift if uplift is not None else pd.read_csv(DATA_HO / "hh_uplift.csv")
    return build(r["h"], uplift, model)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", choices=list(C.UPLIFT_COL), default=C.MODEL)
    a = ap.parse_args()
    tao_thu_muc()
    alt = run(a.model)
    alt.to_csv(DATA_HO / "alternatives.csv", index=False, encoding="utf-8-sig")
    print(f"{len(alt):,} phương án (hộ); mô hình uplift {a.model}; uplift > 0: {alt.du_dieu_kien.sum():,}"
          + ("; chỉ hộ trong vùng overlap (CHI_HO_OVERLAP)" if C.CHI_HO_OVERLAP else ""))
    with pd.option_context("display.width", 200):
        print(alt.groupby(["tier", "tier_name"]).agg(
            so_ho=("household_key", "size"), uplift_tb=("uplift", "mean"), ty_le_uplift_duong=("du_dieu_kien", "mean"),
            S_tb=("S", "mean"), goi=("offer_value", "first"), chi_phi=("chi_phi", "first"))
            .sort_index(ascending=False).round(3).to_string())
    print("Đã lưu data/processed/ho/alternatives.csv")


if __name__ == "__main__":
    main()
