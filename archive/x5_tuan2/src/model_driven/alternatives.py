"""Bước 6: chia khách thành phân khúc và tạo các phương án (phân khúc, gói) cho PROMETHEE.

Chạy từ gốc repo:  python -m src.model_driven.alternatives [--gamma 0.5] [--model x]

Đầu vào:
  data/processed/features.parquet   đặc trưng khách (phần A của Thịnh)
  data/processed/predictions.csv    uplift out-of-fold của X-learner / DR-learner (phần A)
  data/raw/uplift_train.csv         treatment_flg (T), target (Y)
  data/processed/offers.csv         3 gói ưu đãi GIẢ ĐỊNH (Bước 5); k được tính lại theo --gamma
Đầu ra:
  data/processed/segments.csv       mỗi phân khúc một dòng: số khách, uplift, SE, trạng thái
  data/processed/alternatives.csv   các phương án (phân khúc, gói) còn lại sau khi loại C1 <= 0
  data/processed/client_segments.csv  client_id -> phân khúc (để xuất danh sách khách ở Bước 8)

Tiêu chí của phương án (phân khúc s, gói g), với k_g là hệ số hiệu quả GIẢ ĐỊNH của gói:
  C1 hiệu quả     = k_g * uplift trung bình của s                  (max)
  C2 độ bất định  = 2 * 1.96 * k_g * SE_s                          (min)  = độ rộng KTC 95%
  C3 rủi ro       = tỷ lệ khách trong s có uplift dự đoán < 0      (min)
  C4 chi phí      = chi phí mỗi khách của gói g (đồng, GIẢ ĐỊNH)   (min)
  SE_s = sai số chuẩn của (tỷ lệ mua nhóm T=1 - tỷ lệ mua nhóm T=0) trong s:
         sqrt(p1 (1 - p1) / n1 + p0 (1 - p0) / n0)
"""
import argparse
import sys

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler

from src.config import GAMMA, MODEL, SEED, UPLIFT_COL
from src.model_driven.offers import make_offers
from src.paths import DATA_PROCESSED, DATA_RAW

sys.stdout.reconfigure(encoding="utf-8")

N_SEGMENTS = 10
MIN_SEGMENT = 1_000  # cụm nhỏ hơn mức này thì dừng để người dùng xem lại
Z = 1.96

# 8 đặc trưng mua hàng (lấy từ purchases.csv). KHÔNG dùng T, Y, tuổi, giới tính.
FEATURES = ["recency_days", "n_purchases", "total_spend", "avg_spend",
            "n_purchases_30d", "points_received", "points_spent", "n_stores"]


class SegmentTooSmall(Exception):
    """Có phân khúc dưới MIN_SEGMENT khách."""


# ----------------------------------------------------------------------------- dữ liệu
def load_customers(model: str) -> pd.DataFrame:
    """Gộp đặc trưng, T, Y và uplift dự đoán cho 200.039 khách trong uplift_train."""
    train = pd.read_csv(DATA_RAW / "uplift_train.csv")
    feats = pd.read_parquet(DATA_PROCESSED / "features.parquet", columns=["client_id"] + FEATURES)
    pred = pd.read_csv(DATA_PROCESSED / "predictions.csv")
    df = (train.merge(feats, on="client_id", how="left", validate="one_to_one")
               .merge(pred, on="client_id", how="left", validate="one_to_one"))
    assert len(df) == len(train) and not df.isna().any().any(), "thiếu đặc trưng hoặc dự đoán"
    df["uplift"] = df[UPLIFT_COL[model]]
    return df


# ----------------------------------------------------------------------------- phân khúc
def segment_customers(df: pd.DataFrame) -> np.ndarray:
    """KMeans trên log1p(đặc trưng mua hàng) đã chuẩn hóa. Trả về nhãn phân khúc 1..N_SEGMENTS.

    Nhãn được đánh lại theo trung vị total_spend tăng dần (S01 = chi tiêu thấp nhất) cho dễ đọc;
    việc đánh lại nhãn không đổi cách chia cụm.
    """
    X = StandardScaler().fit_transform(np.log1p(df[FEATURES].to_numpy(dtype=float)))
    km = KMeans(n_clusters=N_SEGMENTS, n_init=10, random_state=SEED).fit(X)
    med = pd.Series(df["total_spend"].to_numpy()).groupby(km.labels_).median()
    new_id = {old: i + 1 for i, old in enumerate(med.sort_values().index)}
    return np.vectorize(new_id.get)(km.labels_)


def summarize_segments(df: pd.DataFrame) -> pd.DataFrame:
    """Số khách, T/Y, uplift trung bình, tỷ lệ uplift < 0 và SE của từng phân khúc."""
    rows = []
    for s, g in df.groupby("segment"):
        t1, t0 = g[g.treatment_flg == 1], g[g.treatment_flg == 0]
        p1, p0 = t1.target.mean(), t0.target.mean()
        rows.append(dict(
            segment=s, so_khach=len(g), so_khach_T1=len(t1), so_khach_T0=len(t0),
            uplift_tb=g.uplift.mean(), ty_le_uplift_am=(g.uplift < 0).mean(),
            ty_le_mua_T1=p1, ty_le_mua_T0=p0, uplift_quan_sat=p1 - p0,
            se=np.sqrt(p1 * (1 - p1) / len(t1) + p0 * (1 - p0) / len(t0)),
            **{f"trung_vi_{c}": g[c].median() for c in FEATURES},
        ))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- phương án
def build_alternatives(seg: pd.DataFrame, offers: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Tạo phương án (phân khúc x gói) với C1..C4, loại C1 <= 0.

    Trả về (alternatives, seg) với seg có thêm cột so_phuong_an và trang_thai.
    """
    alt = seg[["segment", "so_khach", "uplift_tb", "se", "ty_le_uplift_am"]].merge(
        offers[["ma_goi", "ten_goi", "chi_phi_moi_khach", "k"]], how="cross")
    alt["C1_hieu_qua"] = alt.k * alt.uplift_tb
    alt["C2_do_bat_dinh"] = 2 * Z * alt.k * alt.se
    alt["C3_rui_ro"] = alt.ty_le_uplift_am
    alt["C4_chi_phi"] = alt.chi_phi_moi_khach.astype(float)
    alt["k_x_se"] = alt.k * alt.se  # dùng làm ngưỡng q của C1 ở Bước 7
    alt = alt[alt.C1_hieu_qua > 0].reset_index(drop=True)
    alt.insert(0, "phuong_an", [f"S{s:02d}-{g}" for s, g in zip(alt.segment, alt.ma_goi)])

    n_alt = alt.groupby("segment").size()
    seg = seg.copy()
    seg["so_phuong_an"] = seg.segment.map(n_alt).fillna(0).astype(int)
    seg["trang_thai"] = np.where(seg.so_phuong_an > 0, "Có phương án", "Không gửi")
    cols = ["phuong_an", "segment", "ma_goi", "ten_goi", "so_khach", "k",
            "C1_hieu_qua", "C2_do_bat_dinh", "C3_rui_ro", "C4_chi_phi", "k_x_se", "uplift_tb", "se"]
    return alt[cols], seg


def run(gamma: float = GAMMA, model: str = MODEL, verbose: bool = True):
    """Chạy Bước 6. Trả về (customers, segments, alternatives). Không ghi file."""
    df = load_customers(model)
    df["segment"] = segment_customers(df)
    seg = summarize_segments(df)

    if verbose:
        print(f"Mô hình uplift: {model} ({UPLIFT_COL[model]}), gamma = {gamma}, seed = {SEED}")
        print(f"Khách: {len(df):,}; KMeans {N_SEGMENTS} cụm trên log1p + chuẩn hóa của {len(FEATURES)} đặc trưng")
        print(seg[["segment", "so_khach", "so_khach_T1", "so_khach_T0"]].to_string(index=False))
    small = seg[seg.so_khach < MIN_SEGMENT]
    if len(small):
        raise SegmentTooSmall(f"Phân khúc dưới {MIN_SEGMENT:,} khách: {small.segment.tolist()}")

    alt, seg = build_alternatives(seg, make_offers(gamma))
    return df, seg, alt


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--gamma", type=float, default=GAMMA)
    ap.add_argument("--model", choices=list(UPLIFT_COL), default=MODEL)
    args = ap.parse_args()

    try:
        df, seg, alt = run(args.gamma, args.model)
    except SegmentTooSmall as e:
        print(f"\nDỪNG: {e}. Chưa ghi file nào.")
        sys.exit(1)

    seg.to_csv(DATA_PROCESSED / "segments.csv", index=False, encoding="utf-8-sig")
    alt.to_csv(DATA_PROCESSED / "alternatives.csv", index=False, encoding="utf-8-sig")
    df[["client_id", "segment"]].to_csv(DATA_PROCESSED / "client_segments.csv", index=False)

    print("\nPhân khúc:")
    with pd.option_context("display.width", 200):
        print(seg[["segment", "so_khach", "uplift_tb", "ty_le_uplift_am", "uplift_quan_sat", "se",
                   "trung_vi_total_spend", "trung_vi_n_purchases", "trung_vi_recency_days",
                   "so_phuong_an", "trang_thai"]].round(4).to_string(index=False))
        print(f"\nPhương án: {len(alt)} (trên tối đa {len(seg) * 3}); loại C1 <= 0: {len(seg) * 3 - len(alt)}")
        print(alt.drop(columns=["segment", "ma_goi", "uplift_tb", "se"]).round(5).to_string(index=False))
    print("\nĐã lưu data/processed/segments.csv, alternatives.csv, client_segments.csv")


if __name__ == "__main__":
    main()
