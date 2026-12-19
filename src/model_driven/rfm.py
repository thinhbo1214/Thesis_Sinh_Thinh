"""Bước 5: RFM (Miglautsch 2000) - chấm điểm, xếp hạng, mức ưu đãi từ coupon thật, phân bổ gói, kiểm chứng.

Port từ notes/tuan-3/rfm_segmentation_tham_khao.py (đã kiểm tra trên bản 84.51°) sang bản gốc Dunnhumby:
thời gian là số ngày DAY, giảm giá đã được loader (src/dunnhumby.py) đổi sang số dương.

Chạy từ gốc repo:
  python -m src.model_driven.rfm              # chấm điểm + mức ưu đãi + phân bổ gói
  python -m src.model_driven.rfm --validate   # thêm kiểm chứng trọng số / số hạng trên 3 mốc thời gian

Phương pháp (task tuần 3, mục 3; nguồn: Thoughts on RFM scoring.md, tr. 68 "Customer quintiles", tr. 71 "Weighting"):
  R = ref - DAY mua gần nhất; F = số BASKET_ID khác nhau; M = tổng SALES_VALUE (mọi giao dịch DAY < ref).
  Điểm 1-5 theo ngũ phân vị, giá trị bằng nhau cùng điểm: cuts = x.quantile([.2,.4,.6,.8]),
  điểm = 1 + searchsorted(cuts, x, side="left"); R đảo chiều (6 - điểm).
  S = 1R + 1F + 3M; hạng = floor(S / 5 + 0.5)  (5 Kim cương ... 1 Ngủ đông).
  Mức ưu đãi = P10 / P50 / P95 mệnh giá coupon chiến dịch đã đổi (nối lượt đổi -> sản phẩm của coupon -> dòng giao dịch).
  Gói của hạng t: mục tiêu = P50 * median(M_t) / median(M_3), làm tròn log về {P10, P50, P95}; < P10/2 -> 0.
  c_i = gói (hoặc P10 nếu gói = 0 và uplift > 0) * p_redeem_cost(hạng).

Đầu ra:
  data/processed/offer_levels.csv        3 mức ưu đãi + tỷ lệ lượt đổi đúng mệnh giá đó
  data/processed/face_values.csv         phân phối mệnh giá coupon đã đổi (tổng hợp)
  data/processed/tier_summary.csv        thống kê, gói, p_redeem, chi phí theo hạng
  data/processed/rfm_cuts.csv            ngưỡng ngũ phân vị R, F, M
  data/processed/ho/rfm.csv              TỪNG HỘ (household_key) - chỉ local
  (--validate) data/processed/rfm_validation_{single,weights,n_tiers}.csv
"""
from __future__ import annotations

import argparse
import itertools
import sys

import numpy as np
import pandas as pd

from src import config as C
from src import dunnhumby as dh
from src.paths import DATA_HO, DATA_PROCESSED, tao_thu_muc


# ---------------------------------------------------------------------------- 1. chấm điểm RFM
def quintile_score(x: pd.Series, higher_is_better: bool = True) -> np.ndarray:
    """Điểm 1-5 theo ngũ phân vị; các giá trị bằng nhau luôn nhận cùng một điểm."""
    x = pd.Series(x, dtype=float)
    cuts = x.quantile(list(C.QUINTILES)).to_numpy()
    s = 1 + np.searchsorted(cuts, x.to_numpy(), side="left")
    return s if higher_is_better else 6 - s


def compute_rfm(tx: pd.DataFrame, ref: int) -> pd.DataFrame:
    """R/F/M thô và điểm 1-5 cho mọi hộ có giao dịch DAY < ref."""
    tx = tx[tx["DAY"] < ref]
    baskets = (tx.groupby(["household_key", "BASKET_ID"], sort=False)
                 .agg(day=("DAY", "min"), value=("SALES_VALUE", "sum")).reset_index())
    h = (baskets.groupby("household_key")
                .agg(last=("day", "max"), frequency=("BASKET_ID", "nunique"),
                     monetary=("value", "sum")).reset_index())
    h["monetary"] = h["monetary"].astype(float)
    h["recency_days"] = ref - h["last"]
    return diem_rfm(h.drop(columns="last"))


def diem_rfm(h: pd.DataFrame) -> pd.DataFrame:
    """Điểm R, F, M (1-5) từ giá trị thô recency_days, frequency, monetary (sửa tại chỗ và trả về h)."""
    h["R"] = quintile_score(h["recency_days"], higher_is_better=False)
    h["F"] = quintile_score(h["frequency"])
    h["M"] = quintile_score(h["monetary"])
    return h


def score_total(h: pd.DataFrame, weights=C.WEIGHTS) -> pd.Series:
    wr, wf, wm = weights
    return wr * h["R"] + wf * h["F"] + wm * h["M"]


def tier_from_score(S, weights=C.WEIGHTS) -> np.ndarray:
    """Hạng = floor(S / tổng trọng số + 0.5), cắt về 1..5. Với 1:1:3 không có trường hợp x,5."""
    return np.clip(np.floor(np.asarray(S, dtype=float) / sum(weights) + 0.5), 1, 5).astype(int)


def assign_tier(h: pd.DataFrame, weights=C.WEIGHTS) -> pd.DataFrame:
    h = h.copy()
    h["S"] = score_total(h, weights)
    h["tier"] = tier_from_score(h["S"], weights)
    h["tier_name"] = h["tier"].map(C.TIER_NAMES)
    return h


def rfm_tai_ngay(tx: pd.DataFrame, ref: int, households=None) -> pd.DataFrame:
    """RFM + S + hạng tại ngày ref (chỉ dùng DAY < ref). Hộ chưa có giao dịch trước ref (nếu đưa vào `households`):
    F = M = 0, recency_days = ref, điểm R = F = M = 1 (S = 5, hạng 1)."""
    h = assign_tier(compute_rfm(tx, ref))
    if households is not None:
        h = pd.DataFrame({"household_key": pd.unique(np.asarray(households))}).merge(h, how="left")
        moi = h["S"].isna()
        h.loc[moi, ["frequency", "monetary"]] = 0
        h.loc[moi, "recency_days"] = ref
        h.loc[moi, ["R", "F", "M"]] = 1
        h.loc[moi, "S"] = sum(C.WEIGHTS)
        h.loc[moi, "tier"] = 1
        h.loc[moi, "tier_name"] = C.TIER_NAMES[1]
        for c in ["frequency", "recency_days", "R", "F", "M", "S", "tier"]:
            h[c] = h[c].astype(int)
    h["ref_day"] = ref
    return h


# ---------------------------------------------------------------------------- 2. phản hồi và mệnh giá coupon
def campaign_pairs(data: dict, campaign_ids=None) -> pd.DataFrame:
    """Mỗi cặp (hộ, chiến dịch) được gửi; responded = có đổi ít nhất 1 coupon của chiến dịch đó."""
    ca, red = data["campaigns"], data["redemptions"]
    if campaign_ids is not None:
        ca, red = ca[ca["CAMPAIGN"].isin(campaign_ids)], red[red["CAMPAIGN"].isin(campaign_ids)]
    n = red.groupby(["household_key", "CAMPAIGN"]).size().rename("n_redeemed").reset_index()
    p = ca[["household_key", "CAMPAIGN"]].merge(n, on=["household_key", "CAMPAIGN"], how="left")
    p["n_redeemed"] = p["n_redeemed"].fillna(0).astype(int)
    p["responded"] = (p["n_redeemed"] > 0).astype(int)
    return p


def redeemed_face_values(data: dict) -> pd.DataFrame:
    """Mệnh giá coupon chiến dịch đã đổi: lượt đổi -> sản phẩm của coupon (COUPON_UPC, CAMPAIGN) -> dòng giao dịch
    cùng hộ, cùng DAY, cùng PRODUCT_ID có COUPON_DISC > 0 (đã đổi dấu). Bỏ trùng theo (hộ, UPC, chiến dịch, DAY)."""
    tx = data["tx"]
    x = data["redemptions"].merge(data["coupons"], on=["COUPON_UPC", "CAMPAIGN"])
    lines = tx.loc[tx["COUPON_DISC"] > 0, ["household_key", "DAY", "PRODUCT_ID", "COUPON_DISC"]]
    m = x.merge(lines, on=["household_key", "DAY", "PRODUCT_ID"])
    m = m.drop_duplicates(["household_key", "COUPON_UPC", "CAMPAIGN", "DAY"]).copy()
    m["face_value"] = m["COUPON_DISC"].astype(float).round(2)
    return m


def offer_levels(face: pd.Series) -> dict[str, float]:
    """3 mức ưu đãi = P10, P50, P95 của mệnh giá (quantile 'nearest' -> luôn là một mệnh giá có thật)."""
    q = pd.Series(face, dtype=float).round(2).quantile(list(C.OFFER_QUANTILES.values()), interpolation="nearest")
    return {k: float(round(q[v], 2)) for k, v in C.OFFER_QUANTILES.items()}


def snap_offer(v: float, levels: dict[str, float]) -> float:
    """Làm tròn mục tiêu v về mức gần nhất trên thang log; v < P10 * 0.5 -> 0; > P95 -> P95."""
    ladder = np.array([levels["low"], levels["mid"], levels["high"]], dtype=float)
    if not v >= ladder[0] * C.ZERO_BELOW_LOW_RATIO:
        return 0.0
    if v >= ladder[-1]:
        return float(ladder[-1])
    return float(ladder[np.argmin(np.abs(np.log(ladder) - np.log(v)))])


def map_offers(median_monetary: pd.Series, levels: dict[str, float]) -> tuple[pd.Series, pd.Series]:
    """Mục tiêu và gói của từng hạng. median_monetary: index = hạng."""
    if pd.isna(median_monetary.get(C.ANCHOR_TIER)):
        raise ValueError(f"Hạng neo {C.ANCHOR_TIER} không có hộ nào (thử trọng số RFM khác)")
    target = levels["mid"] * median_monetary / median_monetary.loc[C.ANCHOR_TIER]
    return target.rename("target_value"), target.map(lambda v: snap_offer(v, levels)).rename("offer_value")


def p_redeem_cost(p_redeem: pd.Series, pairs_sent: pd.Series, min_pairs: int = C.MIN_PAIRS) -> pd.Series:
    """Tỷ lệ đổi dùng để tính chi phí: hạng có < min_pairs cặp mượn tỷ lệ của hạng liền trên (index = hạng)."""
    p = p_redeem.where(pairs_sent >= min_pairs)
    return p.sort_index(ascending=False).ffill().sort_index().fillna(p_redeem).rename("p_redeem_cost")


def offer_if_persuadable(offer_value: pd.Series, levels: dict[str, float]) -> pd.Series:
    """Gói khi uplift > 0: hạng có gói 0 (Ngủ đông) nhận mức thấp nhất P10."""
    return offer_value.where(offer_value > 0, levels["low"]).rename("offer_if_persuadable")


def cap_theo_ho(data: dict) -> pd.DataFrame:
    """Mỗi hộ: số cặp (hộ, chiến dịch) được gửi và số cặp có đổi coupon."""
    return (campaign_pairs(data).groupby("household_key")
            .agg(pairs_sent=("responded", "size"), pairs_responded=("responded", "sum")).reset_index())


def tier_summary(data: dict, h: pd.DataFrame, levels: dict[str, float]) -> pd.DataFrame:
    """Bảng theo hạng (index 1..5): số hộ, R/F/M trung vị, doanh thu, cặp được gửi, p_redeem, gói, chi phí."""
    h = h.drop(columns=[c for c in ("pairs_sent", "pairs_responded") if c in h.columns])
    h = h.merge(cap_theo_ho(data), on="household_key", how="left")
    h[["pairs_sent", "pairs_responded"]] = h[["pairs_sent", "pairs_responded"]].fillna(0).astype(int)
    return tier_summary_tu_ho(h, levels)


def tier_summary_tu_ho(h: pd.DataFrame, levels: dict[str, float]) -> pd.DataFrame:
    """Như tier_summary() nhưng lấy số cặp gửi / đổi từ cột pairs_sent, pairs_responded của từng hộ
    (dùng cho giao diện: tính lại khi đổi trọng số RFM mà không cần đọc lại dữ liệu gốc)."""
    g = h.assign(_targeted=(h["pairs_sent"] > 0).astype(int)).groupby("tier")
    resp = pd.DataFrame({"households_targeted": g["_targeted"].sum(), "pairs_sent": g["pairs_sent"].sum(),
                         "_responded": g["pairs_responded"].sum()})
    resp["p_redeem"] = (resp["_responded"] / resp["pairs_sent"]).where(resp["pairs_sent"] > 0)
    resp = resp.drop(columns="_responded")
    ts = (h.groupby("tier").agg(households=("household_key", "size"),
                                median_recency_days=("recency_days", "median"),
                                median_frequency=("frequency", "median"),
                                median_monetary=("monetary", "median"),
                                revenue=("monetary", "sum"))
            .reindex(range(1, 6)).join(resp))
    ts[["pairs_sent", "households_targeted"]] = ts[["pairs_sent", "households_targeted"]].fillna(0).astype(int)
    ts["p_redeem"] = ts["p_redeem"].fillna(0.0)
    ts["share_households"] = ts["households"] / ts["households"].sum()
    ts["share_revenue"] = ts["revenue"] / ts["revenue"].sum()
    target, offer = map_offers(ts["median_monetary"], levels)
    ts = ts.join(target).join(offer)
    ts["p_redeem_cost"] = p_redeem_cost(ts["p_redeem"], ts["pairs_sent"])
    ts["offer_if_persuadable"] = offer_if_persuadable(ts["offer_value"], levels)
    ts["expected_cost_per_offer"] = ts["offer_if_persuadable"] * ts["p_redeem_cost"]
    ts.insert(0, "tier_name", ts.index.map(C.TIER_NAMES))
    ts.index.name = "tier"
    return ts


def gan_goi_cho_ho(h: pd.DataFrame, ts: pd.DataFrame) -> pd.DataFrame:
    """Gói của hộ = gói của hạng; c_i = offer_if_persuadable * p_redeem_cost."""
    cols = ["offer_value", "offer_if_persuadable", "p_redeem", "p_redeem_cost"]
    h = h.drop(columns=[c for c in cols if c in h.columns]).merge(ts[cols], left_on="tier", right_index=True)
    h["expected_cost"] = h["offer_if_persuadable"] * h["p_redeem_cost"]
    return h


def tinh_tu_bang_ho(hh: pd.DataFrame, face_values, weights=C.WEIGHTS):
    """Toàn bộ Bước 5 từ bảng từng hộ (giao diện dùng): hh có household_key, recency_days, frequency, monetary,
    pairs_sent, pairs_responded; face_values = mệnh giá các lượt đổi đã khớp.
    Trả về (h: từng hộ có điểm, S, hạng, gói, c_i; ts: theo hạng; levels: P10/P50/P95)."""
    cols = ["household_key", "recency_days", "frequency", "monetary", "pairs_sent", "pairs_responded"]
    h = assign_tier(diem_rfm(hh[cols].copy()), tuple(weights))
    levels = offer_levels(pd.Series(face_values, dtype=float))
    ts = tier_summary_tu_ho(h, levels)
    return gan_goi_cho_ho(h, ts), ts, levels


# ---------------------------------------------------------------------------- 3. kiểm chứng
def _auc(y, s) -> float:
    from sklearn.metrics import roc_auc_score
    y = np.asarray(y)
    return float(roc_auc_score(y, s)) if 0 < y.sum() < len(y) else np.nan


def validation_cuts(tx: pd.DataFrame) -> list[int]:
    d0, d1 = int(tx["DAY"].min()), int(tx["DAY"].max())
    return [int(np.floor(d0 + (d1 - d0) * f)) for f in C.VALIDATION_CUTS]


def build_split(data: dict, cut: int) -> pd.DataFrame:
    """RFM bằng giao dịch trước mốc; kết quả sau mốc: chi tiêu, còn hoạt động cuối kỳ, phản hồi chiến dịch sau mốc."""
    tx = data["tx"]
    h = compute_rfm(tx, cut)
    after = tx[tx["DAY"] >= cut]
    post = after.groupby("household_key").agg(spend_after=("SALES_VALUE", "sum"), last_after=("DAY", "max"))
    h = h.merge(post, on="household_key", how="left")
    h["spend_after"] = h["spend_after"].fillna(0).astype(float)
    h["active_end"] = ((tx["DAY"].max() - h["last_after"]) <= C.ACTIVE_DAYS).astype(int)
    camp_after = data["camp_desc"].loc[data["camp_desc"]["START_DAY"] >= cut, "CAMPAIGN"]
    p = campaign_pairs(data, camp_after).groupby("household_key")["responded"].max().rename("responded")
    h = h.merge(p, on="household_key", how="left")
    h["targeted"] = h["responded"].notna().astype(int)
    return h


def weight_grid() -> list[tuple[int, int, int]]:
    """(1..3)^3, bỏ bộ là bội số của bộ khác (ước chung > 1) -> 25 bộ."""
    return [w for w in itertools.product(C.WEIGHT_GRID, repeat=3) if np.gcd.reduce(w) == 1]


def validate(data: dict):
    """Trả về (single, weights_rank, n_tiers, cuts)."""
    single, grid, kt = [], [], []
    cuts = validation_cuts(data["tx"])
    for cut in cuts:
        h = build_split(data, cut)
        T = h[h["targeted"] == 1]
        for c in "RFM":
            single.append(dict(cut=cut, variable=c, auc_response=_auc(T["responded"], T[c]),
                               auc_active=_auc(h["active_end"], h[c]),
                               spearman_spend=h[c].corr(h["spend_after"], method="spearman")))
        for w in weight_grid():
            s = w[0] * h["R"] + w[1] * h["F"] + w[2] * h["M"]
            grid.append(dict(cut=cut, weights=f"{w[0]}:{w[1]}:{w[2]}",
                             auc_response=_auc(T["responded"], s[h["targeted"] == 1]),
                             auc_active=_auc(h["active_end"], s),
                             spearman_spend=s.corr(h["spend_after"], method="spearman")))
        S = score_total(h)
        for k in C.N_TIERS_RANGE:
            tier = pd.qcut(S.rank(method="first"), k, labels=False)
            hh = h.assign(tier=tier)
            rr = hh[hh["targeted"] == 1].groupby("tier")["responded"].mean()
            sp = hh.groupby("tier")["spend_after"].mean()
            kt.append(dict(cut=cut, n_tiers=k,
                           response_inversions=int((np.diff(rr.to_numpy()) <= 0).sum()),
                           spend_inversions=int((np.diff(sp.to_numpy()) <= 0).sum()),
                           response_by_tier=" / ".join(f"{v:.1%}" for v in rr.to_numpy())))
    single, grid, kt = pd.DataFrame(single), pd.DataFrame(grid), pd.DataFrame(kt)
    grid["score"] = grid[["auc_response", "auc_active", "spearman_spend"]].mean(axis=1)
    rank = (grid.groupby("weights")[["auc_response", "auc_active", "spearman_spend", "score"]].mean()
                .sort_values("score", ascending=False))
    rank["rank"] = np.arange(1, len(rank) + 1)
    return single, rank, kt, cuts


# ---------------------------------------------------------------------------- 4. chạy
def run(data: dict | None = None, ref: int | None = None):
    """Chấm điểm và phân bổ gói. Trả về dict: data, ref, h (từng hộ), ts (theo hạng), levels, face, cuts."""
    data = data or dh.doc_tat_ca()
    tx = data["tx"]
    ref = int(tx["DAY"].max()) + 1 if ref is None else ref
    h = assign_tier(compute_rfm(tx, ref))
    face = redeemed_face_values(data)
    levels = offer_levels(face["face_value"])
    ts = tier_summary(data, h, levels)
    h = gan_goi_cho_ho(h, ts)
    cuts = pd.DataFrame({c: h[col].quantile(list(C.QUINTILES)).round(2).to_numpy()
                         for c, col in [("R_ngay", "recency_days"), ("F_gio", "frequency"), ("M_usd", "monetary")]},
                        index=[f"P{int(q * 100)}" for q in C.QUINTILES])
    return dict(data=data, ref=ref, h=h, ts=ts, levels=levels, face=face, cuts=cuts)


def face_value_table(face: pd.DataFrame) -> pd.DataFrame:
    vc = face["face_value"].value_counts()
    return pd.DataFrame({"face_value": vc.index, "n": vc.to_numpy(), "share": (vc / vc.sum()).to_numpy()})


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--ref", type=int, default=None, help="ngày tính RFM (mặc định DAY lớn nhất + 1)")
    ap.add_argument("--validate", action="store_true")
    a = ap.parse_args()
    tao_thu_muc()

    r = run(ref=a.ref)
    data, h, ts, lv, face = r["data"], r["h"], r["ts"], r["levels"], r["face"]
    tx = data["tx"]
    print(f"Hộ: {tx.household_key.nunique():,}  giỏ: {tx.BASKET_ID.nunique():,}  DAY {tx.DAY.min()}..{tx.DAY.max()}"
          f"  | ref = {r['ref']}  | hộ chỉ mua 1 lần: {(h.frequency == 1).mean():.1%}")
    print("Ngưỡng ngũ phân vị:\n", r["cuts"].T.to_string())

    fv = face_value_table(face)
    n_red = len(data["redemptions"])
    print(f"\nCoupon đã đổi khớp được {len(face):,}/{n_red:,} lượt ({len(face) / n_red:.1%}): "
          f"P10={lv['low']}  P50={lv['mid']}  P95={lv['high']}")
    print("Mệnh giá phổ biến:", fv.head(6).set_index("face_value")["share"].round(3).to_dict())

    pd.set_option("display.width", 250)
    show = ["tier_name", "households", "share_households", "share_revenue", "median_recency_days",
            "median_frequency", "median_monetary", "pairs_sent", "p_redeem", "p_redeem_cost",
            "target_value", "offer_value", "offer_if_persuadable", "expected_cost_per_offer"]
    print("\n", ts.sort_index(ascending=False)[show].round(3).to_string())

    ol = pd.DataFrame([{"level": k, "quantile": C.OFFER_QUANTILES[k], "value": v,
                        "share_of_redemptions": float(fv.loc[fv.face_value == v, "share"].sum())}
                       for k, v in lv.items()])
    ol["n_matched"], ol["n_redemptions"] = len(face), n_red
    ol.to_csv(DATA_PROCESSED / "offer_levels.csv", index=False)
    fv.round(4).to_csv(DATA_PROCESSED / "face_values.csv", index=False)
    ts.sort_index(ascending=False).round(4).to_csv(DATA_PROCESSED / "tier_summary.csv", encoding="utf-8-sig")
    r["cuts"].to_csv(DATA_PROCESSED / "rfm_cuts.csv")
    cols = ["household_key", "recency_days", "frequency", "monetary", "R", "F", "M", "S", "tier", "tier_name",
            "offer_value", "offer_if_persuadable", "p_redeem", "p_redeem_cost", "expected_cost"]
    h[cols].sort_values(["tier", "S"], ascending=False).to_csv(DATA_HO / "rfm.csv", index=False, encoding="utf-8-sig")
    print("\nĐã lưu data/processed/offer_levels.csv, face_values.csv, tier_summary.csv, rfm_cuts.csv, ho/rfm.csv")

    if a.validate:
        single, rank, kt, cuts = validate(data)
        single.round(4).to_csv(DATA_PROCESSED / "rfm_validation_single.csv", index=False)
        rank.round(4).to_csv(DATA_PROCESSED / "rfm_validation_weights.csv")
        kt.to_csv(DATA_PROCESSED / "rfm_validation_n_tiers.csv", index=False, encoding="utf-8-sig")
        print(f"\n[Kiểm chứng] mốc cắt DAY: {cuts}")
        print(single.groupby("variable")[["auc_response", "auc_active", "spearman_spend"]].mean().round(3))
        print("\nTop 5 trọng số:\n", rank.head(5).round(3))
        print(f"1:1:3 xếp {int(rank.loc['1:1:3', 'rank'])}/{len(rank)};  3:2:1 xếp {int(rank.loc['3:2:1', 'rank'])}/{len(rank)}")
        print("\nSố lần đảo thứ tự (cộng 3 mốc):\n",
              kt.groupby("n_tiers")[["response_inversions", "spend_inversions"]].sum().T)
        print("Đã lưu data/processed/rfm_validation_single.csv, rfm_validation_weights.csv, rfm_validation_n_tiers.csv")


if __name__ == "__main__":
    main()
