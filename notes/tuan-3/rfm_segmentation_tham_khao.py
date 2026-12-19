"""
Phân khúc khách hàng bằng RFM và xác định mức ưu đãi từ dữ liệu Dunnhumby "The Complete Journey".

Chạy được với cả hai phiên bản dữ liệu:
  * Bản gốc dunnhumby (Kaggle / dunnhumby.com): transaction_data.csv, campaign_table.csv,
    campaign_desc.csv, coupon_redempt.csv, coupon.csv  (cột DAY là số ngày, giảm giá mang dấu âm)
  * Bản 84.51° "Complete Journey 2.0" (gói R/Python completejourney): transactions, campaigns,
    campaign_descriptions, coupon_redemptions, coupons  (.parquet hoặc .csv)
  * Không truyền --data: đọc từ gói Python completejourney_py (pip install completejourney_py)

Cách dùng:
  python rfm_segmentation.py --data <thư mục dữ liệu> --out output_rfm
  python rfm_segmentation.py --data <thư mục dữ liệu> --out output_rfm --validate

Kết quả (trong --out):
  customer_rfm.csv      mỗi hộ một dòng: R/F/M thô, điểm 1-5, điểm tổng S, hạng, mức ưu đãi, chi phí kỳ vọng
                        -> đầu vào cho bước nhân quả (Thịnh) và PROMETHEE/LP
  tier_summary.csv      thống kê theo hạng
  offer_levels.csv      các mệnh giá ưu đãi rút ra từ coupon thật đã được đổi
  validation_*.csv      (với --validate) kiểm chứng trọng số và số hạng trên 3 mốc thời gian
"""
from __future__ import annotations

import argparse
import itertools
from pathlib import Path

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Tham số chính (đã chọn bằng kiểm chứng trong validate(); xem báo cáo)
# ---------------------------------------------------------------------------
WEIGHTS = (1, 1, 3)          # trọng số R : F : M
TIER_NAMES = {5: "Kim cương", 4: "Vàng", 3: "Bạc", 2: "Đồng", 1: "Ngủ đông"}
ANCHOR_TIER = 3              # hạng giữa nhận mệnh giá trung vị
ACTIVE_DAYS = 30             # "còn hoạt động" = có mua trong 30 ngày cuối dữ liệu
MIN_PAIRS = 50               # hạng có ít hơn số lượt gửi này thì mượn tỷ lệ đổi của hạng liền trên


# ---------------------------------------------------------------------------
# 1. Đọc dữ liệu, đưa hai phiên bản về cùng một dạng
# ---------------------------------------------------------------------------
def _read(d: Path, *names: str) -> pd.DataFrame | None:
    for n in names:
        for ext in (".parquet", ".csv"):
            p = d / f"{n}{ext}"
            if p.exists():
                return pd.read_parquet(p) if ext == ".parquet" else pd.read_csv(p)
    return None


def load_data(data_dir: str | None) -> dict[str, pd.DataFrame]:
    if data_dir is None:
        from completejourney_py import get_data  # bản 84.51°
        raw = get_data(["transactions", "campaigns", "campaign_descriptions",
                        "coupon_redemptions", "coupons"])
        return _from_8451(raw)
    d = Path(data_dir)
    if (d / "transaction_data.csv").exists():
        return _from_dunnhumby(d)
    raw = {n: _read(d, n) for n in ["transactions", "campaigns", "campaign_descriptions",
                                    "coupon_redemptions", "coupons"]}
    if any(v is None for v in raw.values()):
        raise FileNotFoundError(f"Không tìm thấy đủ bảng dữ liệu trong {d}")
    return _from_8451(raw)


def _from_8451(raw: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    tx = raw["transactions"].copy()
    tx["date"] = pd.to_datetime(tx["transaction_timestamp"]).dt.normalize()
    tx = tx.rename(columns={"sales_value": "sales"})
    cd = raw["campaign_descriptions"].rename(columns={"start_date": "start", "end_date": "end"})
    cd["start"] = pd.to_datetime(cd["start"])
    red = raw["coupon_redemptions"].rename(columns={"redemption_date": "date"})
    red["date"] = pd.to_datetime(red["date"]).dt.normalize()
    return dict(
        tx=tx[["household_id", "basket_id", "product_id", "date", "sales",
               "coupon_disc", "coupon_match_disc"]],
        campaigns=raw["campaigns"][["household_id", "campaign_id"]],
        camp_desc=cd[["campaign_id", "campaign_type", "start"]],
        redemptions=red[["household_id", "coupon_upc", "campaign_id", "date"]],
        coupons=raw["coupons"][["coupon_upc", "product_id", "campaign_id"]],
    )


def _from_dunnhumby(d: Path) -> dict[str, pd.DataFrame]:
    base = pd.Timestamp("2000-01-01")  # bản gốc chỉ có số thứ tự ngày (DAY); gán mốc giả định
    day = lambda s: base + pd.to_timedelta(s, unit="D")
    tx = pd.read_csv(d / "transaction_data.csv")
    tx = pd.DataFrame({
        "household_id": tx["household_key"], "basket_id": tx["BASKET_ID"],
        "product_id": tx["PRODUCT_ID"], "date": day(tx["DAY"]), "sales": tx["SALES_VALUE"],
        # bản gốc ghi giảm giá là số âm -> lấy trị tuyệt đối
        "coupon_disc": tx["COUPON_DISC"].abs(), "coupon_match_disc": tx["COUPON_MATCH_DISC"].abs(),
    })
    ct = pd.read_csv(d / "campaign_table.csv")
    cd = pd.read_csv(d / "campaign_desc.csv")
    cr = pd.read_csv(d / "coupon_redempt.csv")
    cp = pd.read_csv(d / "coupon.csv")
    return dict(
        tx=tx,
        campaigns=pd.DataFrame({"household_id": ct["household_key"], "campaign_id": ct["CAMPAIGN"]}),
        camp_desc=pd.DataFrame({"campaign_id": cd["CAMPAIGN"], "campaign_type": cd["DESCRIPTION"],
                                "start": day(cd["START_DAY"])}),
        redemptions=pd.DataFrame({"household_id": cr["household_key"], "coupon_upc": cr["COUPON_UPC"],
                                  "campaign_id": cr["CAMPAIGN"], "date": day(cr["DAY"])}),
        coupons=pd.DataFrame({"coupon_upc": cp["COUPON_UPC"], "product_id": cp["PRODUCT_ID"],
                              "campaign_id": cp["CAMPAIGN"]}),
    )


# ---------------------------------------------------------------------------
# 2. RFM: chấm điểm ngũ phân vị (customer quintile, Miglautsch 2000)
# ---------------------------------------------------------------------------
def quintile_score(x: pd.Series, higher_is_better: bool = True) -> np.ndarray:
    """Điểm 1-5 theo ngũ phân vị; các giá trị bằng nhau luôn nhận cùng một điểm."""
    cuts = x.quantile([0.2, 0.4, 0.6, 0.8]).values
    s = 1 + np.searchsorted(cuts, x.values, side="left")
    return s if higher_is_better else 6 - s


def compute_rfm(tx: pd.DataFrame, ref_date: pd.Timestamp) -> pd.DataFrame:
    tx = tx[tx["date"] < ref_date]
    baskets = (tx.groupby(["household_id", "basket_id"])
                 .agg(date=("date", "min"), value=("sales", "sum")).reset_index())
    h = (baskets.groupby("household_id")
                .agg(last=("date", "max"), frequency=("basket_id", "nunique"),
                     monetary=("value", "sum")).reset_index())
    h["recency_days"] = (ref_date - h["last"]).dt.days
    h["R"] = quintile_score(h["recency_days"], higher_is_better=False)
    h["F"] = quintile_score(h["frequency"])
    h["M"] = quintile_score(h["monetary"])
    return h.drop(columns="last")


def assign_tier(h: pd.DataFrame, weights=WEIGHTS) -> pd.DataFrame:
    wr, wf, wm = weights
    h = h.copy()
    h["S"] = wr * h["R"] + wf * h["F"] + wm * h["M"]
    # hạng = điểm RFM trung bình có trọng số, làm tròn (1..5). Với 1:1:3 không có trường hợp x.5
    h["tier"] = np.floor(h["S"] / sum(weights) + 0.5).astype(int).clip(1, 5)
    h["tier_name"] = h["tier"].map(TIER_NAMES)
    return h


# ---------------------------------------------------------------------------
# 3. Phản hồi chiến dịch và mệnh giá coupon thật
# ---------------------------------------------------------------------------
def campaign_pairs(data, campaign_ids=None) -> pd.DataFrame:
    """Mỗi cặp (hộ, chiến dịch) được gửi; responded = có đổi ít nhất 1 coupon của chiến dịch đó."""
    ca, red = data["campaigns"], data["redemptions"]
    if campaign_ids is not None:
        ca, red = ca[ca.campaign_id.isin(campaign_ids)], red[red.campaign_id.isin(campaign_ids)]
    n = red.groupby(["household_id", "campaign_id"]).size().rename("n_redeemed").reset_index()
    p = ca.merge(n, on=["household_id", "campaign_id"], how="left").fillna({"n_redeemed": 0})
    p["responded"] = (p["n_redeemed"] > 0).astype(int)
    return p


def redeemed_face_values(data) -> pd.DataFrame:
    """Mệnh giá của coupon chiến dịch đã đổi: nối lượt đổi -> sản phẩm của coupon -> dòng giao dịch
    cùng hộ, cùng ngày, cùng sản phẩm có coupon_disc > 0."""
    tx = data["tx"]
    x = data["redemptions"].merge(data["coupons"], on=["coupon_upc", "campaign_id"])
    lines = tx.loc[tx["coupon_disc"] > 0, ["household_id", "date", "product_id", "coupon_disc"]]
    m = x.merge(lines, on=["household_id", "date", "product_id"])
    return m.drop_duplicates(["household_id", "coupon_upc", "campaign_id", "date"])


def offer_levels(face: pd.Series) -> dict[str, float]:
    """3 mức ưu đãi = P10, P50 (trung vị), P95 của mệnh giá coupon thật đã được đổi."""
    q = face.round(2).quantile([0.10, 0.50, 0.95], interpolation="nearest")
    return {"low": float(q[0.10]), "mid": float(q[0.50]), "high": float(q[0.95])}


def map_offers(tier_stats: pd.DataFrame, levels: dict[str, float]):
    """Ưu đãi tỷ lệ với chi tiêu của hạng, neo hạng giữa = mệnh giá trung vị.
    Làm tròn về mức gần nhất (thang log); thấp hơn nửa mức thấp nhất -> không gửi (0);
    không vượt mức cao (P95) -> không cho coupon lớn hơn những gì nhà bán lẻ thực sự dùng."""
    ladder = np.array([levels["low"], levels["mid"], levels["high"]])
    target = levels["mid"] * tier_stats["median_monetary"] / tier_stats.loc[ANCHOR_TIER, "median_monetary"]

    def snap(v):
        if v < ladder[0] / 2:
            return 0.0
        return float(ladder[np.argmin(np.abs(np.log(ladder) - np.log(v)))])

    return target.rename("target_value"), target.map(snap).rename("offer_value")


# ---------------------------------------------------------------------------
# 4. Kiểm chứng: tính RFM trên giai đoạn trước, đo kết quả ở giai đoạn sau
# ---------------------------------------------------------------------------
def _auc(y, s):
    from sklearn.metrics import roc_auc_score
    return roc_auc_score(y, s) if 0 < y.sum() < len(y) else np.nan


def build_split(data, cut: pd.Timestamp) -> pd.DataFrame:
    tx = data["tx"]
    h = compute_rfm(tx, cut)
    after = tx[tx["date"] >= cut]
    post = after.groupby("household_id").agg(spend_after=("sales", "sum"), last_after=("date", "max"))
    h = h.merge(post, on="household_id", how="left").fillna({"spend_after": 0})
    h["active_end"] = ((tx["date"].max() - h["last_after"]).dt.days <= ACTIVE_DAYS).astype(int)
    camp_after = data["camp_desc"].loc[data["camp_desc"]["start"] >= cut, "campaign_id"]
    p = campaign_pairs(data, camp_after).groupby("household_id")["responded"].max().rename("responded")
    h = h.merge(p, on="household_id", how="left")
    h["targeted"] = h["responded"].notna().astype(int)
    return h


def validate(data, out: Path):
    tx = data["tx"]
    d0, d1 = tx["date"].min(), tx["date"].max()
    cuts = [d0 + (d1 - d0) * f for f in (0.25, 0.5, 0.67)]
    cuts = [c.normalize() for c in cuts]
    single, grid, kt = [], [], []
    for cut in cuts:
        h = build_split(data, cut)
        T = h[h.targeted == 1]
        for c in "RFM":
            single.append(dict(cut=cut.date(), variable=c, auc_response=_auc(T.responded, T[c]),
                               auc_active=_auc(h.active_end, h[c]),
                               spearman_spend=h[c].corr(h.spend_after, method="spearman")))
        for w in itertools.product([1, 2, 3], repeat=3):
            if np.gcd.reduce(w) > 1:
                continue  # (2,2,2) trùng (1,1,1)
            s = w[0] * h.R + w[1] * h.F + w[2] * h.M
            grid.append(dict(cut=cut.date(), weights=f"{w[0]}:{w[1]}:{w[2]}",
                             auc_response=_auc(T.responded, s[h.targeted == 1]),
                             auc_active=_auc(h.active_end, s),
                             spearman_spend=s.corr(h.spend_after, method="spearman")))
        S = sum(wi * h[c] for wi, c in zip(WEIGHTS, "RFM"))
        for k in range(3, 11):
            tier = pd.qcut(S.rank(method="first"), k, labels=False)
            hh = h.assign(tier=tier)
            rr = hh[hh.targeted == 1].groupby("tier")["responded"].mean()
            sp = hh.groupby("tier")["spend_after"].mean()
            kt.append(dict(cut=cut.date(), n_tiers=k,
                           response_inversions=int((np.diff(rr.values) <= 0).sum()),
                           spend_inversions=int((np.diff(sp.values) <= 0).sum()),
                           response_by_tier=" / ".join(f"{v:.1%}" for v in rr.values)))
    single, grid, kt = pd.DataFrame(single), pd.DataFrame(grid), pd.DataFrame(kt)
    grid["score"] = grid[["auc_response", "auc_active", "spearman_spend"]].mean(axis=1)
    rank = (grid.groupby("weights")[["auc_response", "auc_active", "spearman_spend", "score"]].mean()
                .sort_values("score", ascending=False))
    single.round(3).to_csv(out / "validation_single_variable.csv", index=False)
    rank.round(4).to_csv(out / "validation_weights.csv")
    kt.to_csv(out / "validation_n_tiers.csv", index=False)
    print("\n[Kiểm chứng] mốc cắt:", [c.date() for c in cuts])
    print(single.groupby("variable")[["auc_response", "auc_active", "spearman_spend"]].mean().round(3))
    print("\nTop trọng số:\n", rank.head(5).round(3))
    print("\nTrọng số Miglautsch 3:2:1 xếp thứ", list(rank.index).index("3:2:1") + 1, "/", len(rank))
    inv = kt.groupby("n_tiers")[["response_inversions", "spend_inversions"]].sum()
    print("\nSố lần đảo thứ tự (cộng 3 mốc):\n", inv)
    return single, rank, kt


# ---------------------------------------------------------------------------
# 5. Chạy toàn bộ
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--data", default=None, help="thư mục dữ liệu (bỏ trống: dùng completejourney_py)")
    ap.add_argument("--out", default="output_rfm")
    ap.add_argument("--ref-date", default=None, help="ngày tính RFM (mặc định: ngày sau giao dịch cuối)")
    ap.add_argument("--validate", action="store_true")
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)

    data = load_data(a.data)
    tx = data["tx"]
    ref = pd.Timestamp(a.ref_date) if a.ref_date else tx["date"].max() + pd.Timedelta(days=1)
    print(f"Hộ: {tx.household_id.nunique():,}  giỏ hàng: {tx.basket_id.nunique():,}  "
          f"từ {tx.date.min().date()} đến {tx.date.max().date()}  | ngày tính RFM: {ref.date()}")

    h = assign_tier(compute_rfm(tx, ref))
    cuts = {c: h[col].quantile([.2, .4, .6, .8]).round(2).tolist()
            for c, col in [("R (ngày)", "recency_days"), ("F (giỏ)", "frequency"), ("M ($)", "monetary")]}
    print("Ngưỡng ngũ phân vị:", cuts)

    # phản hồi chiến dịch theo hạng (toàn kỳ)
    pairs = campaign_pairs(data).merge(h[["household_id", "tier"]], on="household_id")
    resp = pairs.groupby("tier").agg(households_targeted=("household_id", "nunique"),
                                     pairs_sent=("responded", "size"), p_redeem=("responded", "mean"))

    total_m = h["monetary"].sum()
    ts = (h.groupby("tier").agg(households=("household_id", "size"),
                                 median_recency_days=("recency_days", "median"),
                                 median_frequency=("frequency", "median"),
                                 median_monetary=("monetary", "median"),
                                 revenue=("monetary", "sum"))
            .join(resp))
    ts["share_households"] = ts["households"] / ts["households"].sum()
    ts["share_revenue"] = ts["revenue"] / total_m
    ts["median_weekly_spend"] = ts["median_monetary"] / ((ref - tx["date"].min()).days / 7)

    face = redeemed_face_values(data)["coupon_disc"]
    lv = offer_levels(face)
    vc = face.round(2).value_counts(normalize=True)
    pd.DataFrame([
        {"level": k, "value": v, "share_of_redemptions": vc.get(round(v, 2), 0.0)} for k, v in lv.items()
    ]).to_csv(out / "offer_levels.csv", index=False)
    print(f"\nCoupon chiến dịch đã đổi (khớp được {len(face):,}/{len(data['redemptions']):,} lượt): "
          f"P10={lv['low']}  P50={lv['mid']}  P95={lv['high']}")
    print("Mệnh giá phổ biến:", vc.head(6).round(3).to_dict())

    target, offer = map_offers(ts, lv)
    ts = ts.join(target).join(offer)
    ts["p_redeem"] = ts["p_redeem"].fillna(0)
    ts["pairs_sent"] = ts["pairs_sent"].fillna(0)
    # tỷ lệ đổi dùng để tính chi phí: hạng quá ít lượt gửi thì mượn hạng liền trên (tránh chi phí = 0)
    p_cost = ts["p_redeem"].where(ts["pairs_sent"] >= MIN_PAIRS)
    ts["p_redeem_cost"] = p_cost.sort_index(ascending=False).ffill().sort_index().fillna(ts["p_redeem"])
    # gói khi mô hình nhân quả cho uplift > 0: hạng mặc định "không gửi" nhận mức thấp nhất
    ts["offer_if_persuadable"] = ts["offer_value"].where(ts["offer_value"] > 0, lv["low"])
    ts["expected_cost_per_offer"] = ts["p_redeem_cost"] * ts["offer_if_persuadable"]
    ts.insert(0, "tier_name", ts.index.map(TIER_NAMES))
    ts = ts.sort_index(ascending=False)
    ts.round(4).to_csv(out / "tier_summary.csv")

    h = h.merge(ts[["offer_value", "offer_if_persuadable", "p_redeem", "p_redeem_cost"]],
                left_on="tier", right_index=True)
    h["expected_cost"] = h["offer_if_persuadable"] * h["p_redeem_cost"]
    cols = ["household_id", "recency_days", "frequency", "monetary", "R", "F", "M", "S",
            "tier", "tier_name", "offer_value", "offer_if_persuadable", "p_redeem",
            "p_redeem_cost", "expected_cost"]
    h[cols].sort_values(["tier", "S"], ascending=False).to_csv(out / "customer_rfm.csv", index=False)

    pd.set_option("display.width", 200)
    show = ["tier_name", "households", "share_households", "share_revenue", "median_recency_days",
            "median_frequency", "median_monetary", "pairs_sent", "p_redeem", "p_redeem_cost",
            "target_value", "offer_value", "offer_if_persuadable", "expected_cost_per_offer"]
    print("\n", ts[show].round(3).to_string())

    if a.validate:
        validate(data, out)
    print(f"\nĐã ghi kết quả vào {out.resolve()}")


if __name__ == "__main__":
    main()
