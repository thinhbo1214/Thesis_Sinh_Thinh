"""Bước 2 (Dunnhumby): bảng đặc trưng cho mô hình uplift.

Chạy từ gốc repo: python -m src.data_driven.features

Đầu vào:
  data/interim/dunnhumby_thinh/hh_campaign.csv  [Thịnh] 2.500 hộ x 30 chiến dịch = 75.000 cặp (hộ, chiến dịch):
      TREATED (T), kết quả trong cửa sổ chiến dịch (SPEND_PER_WEEK = Y), đặc trưng PRE_* (56 ngày trước START_DAY),
      PRE_RECENCY, PAST_CAMPAIGNS, PAST_REDEMPTIONS, OTHER_ACTIVE_CAMPAIGNS, nhân khẩu học DEMO_*.
  data/raw/dunnhumby/  transaction_data, campaign_table, campaign_desc, coupon_redempt.
Thêm (tuần 3): R, F, M, S, hạng tính tại START_DAY của từng chiến dịch, chỉ dùng giao dịch DAY < START_DAY.

Đầu ra (TỪNG HỘ -> chỉ local, data/processed/ho/ nằm trong .gitignore):
  ho/features_train.parquet  75.000 dòng: household_key, CAMPAIGN, T, Y, đặc trưng   -> huấn luyện (run.py)
  ho/features_score.parquet   2.500 dòng: household_key, đặc trưng tại ngày ref = DAY lớn nhất + 1 cho một
                              chiến dịch GIẢ ĐỊNH (loại, độ dài cửa sổ trong src/config.py)  -> uplift từng hộ
Đặc trưng tại ngày ref tính lại bằng ĐÚNG công thức của Thịnh (hàm dac_trung_truoc); hàm kiem_tra_tai_tao()
so sánh công thức này với hh_campaign.csv trên cả 75.000 dòng và in sai lệch lớn nhất.
"""
import sys
import time

import numpy as np
import pandas as pd

from src import config as C
from src import dunnhumby as dh
from src.model_driven.rfm import rfm_tai_ngay
from src.paths import DATA_HO, tao_thu_muc

ID_COLS = ["household_key", "CAMPAIGN"]
PRE_COLS = ["PRE_SPEND", "PRE_BASKETS", "PRE_AVG_BASKET", "PRE_DISTINCT_PRODUCTS", "PRE_DISCOUNT_SHARE",
            "PRE_RECENCY", "PAST_CAMPAIGNS", "PAST_REDEMPTIONS"]
NUM_COLS = ["WINDOW_DAYS", "OTHER_ACTIVE_CAMPAIGNS", *PRE_COLS, "HAS_DEMO"]
RFM_COLS = ["recency_days", "frequency", "monetary", "R", "F", "M", "S", "tier"]
DEMO_COLS = ["DEMO_CLASSIFICATION_1", "DEMO_CLASSIFICATION_2", "DEMO_CLASSIFICATION_3", "DEMO_HOMEOWNER_DESC",
             "DEMO_CLASSIFICATION_5", "DEMO_CLASSIFICATION_4", "DEMO_KID_CATEGORY_DESC"]
TYPES = ["TypeA", "TypeB", "TypeC"]
# Không dùng làm đặc trưng: kết quả (SPEND, BASKETS, SPEND_PER_WEEK, COUPON_PRODUCT_SPEND, REDEEMED) và
# PRE_COUPON_PRODUCT_SPEND (phụ thuộc danh sách sản phẩm của từng chiến dịch, không có cho chiến dịch giả định).


# ----------------------------------------------------------------------------- công thức của Thịnh
def dac_trung_truoc(tx: pd.DataFrame, camp: pd.DataFrame, red: pd.DataFrame, ref: int,
                    households, window: int = C.PRE_WINDOW_DAYS) -> pd.DataFrame:
    """Các cột PRE_*, PAST_* của hh_campaign.csv tính tại ngày ref (chỉ dùng DAY < ref).

    tx: giao dịch đã đổi dấu giảm giá; camp: campaign_table + START_DAY; red: coupon_redempt.
    PRE_* trên cửa sổ [ref - window, ref); PRE_DISCOUNT_SHARE = giảm / (doanh thu + giảm), giảm = RETAIL + COUPON +
    COUPON_MATCH; PRE_RECENCY = ref - DAY mua cuối (mọi lịch sử trước ref); PAST_CAMPAIGNS = số chiến dịch được gửi
    có START_DAY < ref; PAST_REDEMPTIONS = số lượt đổi coupon có DAY < ref.
    """
    out = pd.DataFrame({"household_key": pd.unique(np.asarray(households))})
    w = tx[(tx["DAY"] >= ref - window) & (tx["DAY"] < ref)]
    disc = (w["RETAIL_DISC"].astype(float) + w["COUPON_DISC"] + w["COUPON_MATCH_DISC"])
    g = w.assign(_disc=disc, _sales=w["SALES_VALUE"].astype(float)).groupby("household_key").agg(
        PRE_SPEND=("_sales", "sum"), PRE_BASKETS=("BASKET_ID", "nunique"),
        PRE_DISTINCT_PRODUCTS=("PRODUCT_ID", "nunique"), _disc=("_disc", "sum"))
    g["PRE_AVG_BASKET"] = g["PRE_SPEND"] / g["PRE_BASKETS"]
    g["PRE_DISCOUNT_SHARE"] = g["_disc"] / (g["PRE_SPEND"] + g["_disc"])
    last = tx.loc[tx["DAY"] < ref].groupby("household_key")["DAY"].max()
    out = out.merge(g.drop(columns="_disc"), on="household_key", how="left")
    out["PRE_RECENCY"] = out["household_key"].map(ref - last)
    out["PAST_CAMPAIGNS"] = out["household_key"].map(
        camp.loc[camp["START_DAY"] < ref].groupby("household_key").size()).fillna(0).astype(int)
    out["PAST_REDEMPTIONS"] = out["household_key"].map(
        red.loc[red["DAY"] < ref].groupby("household_key").size()).fillna(0).astype(int)
    out[["PRE_SPEND", "PRE_BASKETS", "PRE_DISTINCT_PRODUCTS"]] = \
        out[["PRE_SPEND", "PRE_BASKETS", "PRE_DISTINCT_PRODUCTS"]].fillna(0)
    return out


def _bang_goc():
    tx = dh.doc_giao_dich()
    ct = dh.doc_bang("campaign_table")
    cd = dh.doc_bang("campaign_desc")
    camp = ct.merge(cd[["CAMPAIGN", "START_DAY", "END_DAY"]], on="CAMPAIGN")
    red = dh.doc_bang("coupon_redempt")
    return tx, camp, cd, red


def kiem_tra_tai_tao(hc: pd.DataFrame, tx, camp, red) -> pd.DataFrame:
    """So sánh dac_trung_truoc() với các cột của Thịnh trên mọi dòng. Trả về sai lệch lớn nhất mỗi cột."""
    rows = []
    for s, g in hc.groupby("START_DAY"):
        f = dac_trung_truoc(tx, camp, red, int(s), g["household_key"])
        rows.append(g[["household_key", "CAMPAIGN"]].merge(f, on="household_key"))
    mine = pd.concat(rows).set_index(ID_COLS).sort_index()
    theirs = hc.set_index(ID_COLS).sort_index()
    out = []
    for c in PRE_COLS:
        d = (mine[c] - theirs[c]).abs()
        both_nan = mine[c].isna() & theirs[c].isna()
        out.append(dict(cot=c, sai_lech_max=float(d.max()), so_dong_lech=int(((d > 0.011) & ~both_nan).sum()),
                        nan_khac_nhau=int((mine[c].isna() != theirs[c].isna()).sum())))
    return pd.DataFrame(out)


# ----------------------------------------------------------------------------- bảng đặc trưng
def _rfm_cot(tx_gio: pd.DataFrame, ref: int, households) -> pd.DataFrame:
    h = rfm_tai_ngay(tx_gio, ref, households)[["household_key", *RFM_COLS]]
    return h.rename(columns={c: f"RFM_{c}" for c in RFM_COLS})


def _lam_sach(df: pd.DataFrame, demo_levels: dict) -> pd.DataFrame:
    """Điền thiếu và mã hóa one-hot (loại chiến dịch, nhân khẩu học) cho cả bảng train và score."""
    df = df.copy()
    df["PRE_AVG_BASKET"] = df["PRE_AVG_BASKET"].fillna(0.0)          # chưa mua trong 56 ngày
    df["PRE_DISCOUNT_SHARE"] = df["PRE_DISCOUNT_SHARE"].fillna(0.0)
    df["PRE_RECENCY"] = df["PRE_RECENCY"].fillna(df["RFM_recency_days"])  # chưa từng mua: = số ngày từ đầu dữ liệu
    for t in TYPES:
        df[f"TYPE_{t}"] = (df["CAMPAIGN_TYPE"] == t).astype(np.int8)
    for c, levels in demo_levels.items():
        for v in levels:
            df[f"{c}={v}"] = (df[c] == v).astype(np.int8)
    return df.drop(columns=["CAMPAIGN_TYPE", *DEMO_COLS])


def feature_columns(df: pd.DataFrame) -> list[str]:
    skip = {"household_key", "CAMPAIGN", "T", "Y"}
    return [c for c in df.columns if c not in skip]


def build(verbose: bool = True):
    """Trả về (train, score, kiem_tra, thong_tin)."""
    t0 = time.time()
    hc = dh.doc_thinh("hh_campaign")
    tx, camp, cd, red = _bang_goc()
    hh = np.sort(hc["household_key"].unique())
    ref = int(tx["DAY"].max()) + 1

    # giỏ hàng (mỗi BASKET_ID một dòng) để tính RFM nhanh ở nhiều mốc
    gio = (tx.groupby(["household_key", "BASKET_ID"], sort=False)
             .agg(DAY=("DAY", "min"), SALES_VALUE=("SALES_VALUE", "sum")).reset_index())

    # --- train: 75.000 cặp + RFM tại START_DAY
    rfm_start = pd.concat([_rfm_cot(gio, int(s), hh).assign(START_DAY=int(s))
                           for s in sorted(hc["START_DAY"].unique())])
    train = hc.merge(rfm_start, on=["household_key", "START_DAY"], how="left", validate="many_to_one")
    train = train.rename(columns={"TREATED": "T", C.OUTCOME: "Y"})
    demo_levels = {c: sorted(hc[c].dropna().unique()) for c in DEMO_COLS}
    keep = [*ID_COLS, "T", "Y", "CAMPAIGN_TYPE", *NUM_COLS, *[f"RFM_{c}" for c in RFM_COLS], *DEMO_COLS]
    train = _lam_sach(train[keep], demo_levels)

    # --- score: mỗi hộ một dòng tại ngày ref, chiến dịch GIẢ ĐỊNH
    win = (cd["END_DAY"] - cd["START_DAY"] + 1)[cd["DESCRIPTION"] == C.SCORING_CAMPAIGN_TYPE]
    window_days = int(win.median())
    demo = hc.groupby("household_key")[[*DEMO_COLS, "HAS_DEMO"]].first().reset_index()
    score = (dac_trung_truoc(tx, camp, red, ref, hh)
             .merge(_rfm_cot(gio, ref, hh), on="household_key")
             .merge(demo, on="household_key"))
    score["WINDOW_DAYS"] = window_days
    score["OTHER_ACTIVE_CAMPAIGNS"] = C.SCORING_OTHER_ACTIVE
    score["CAMPAIGN_TYPE"] = C.SCORING_CAMPAIGN_TYPE
    score = _lam_sach(score[["household_key", "CAMPAIGN_TYPE", *NUM_COLS, *[f"RFM_{c}" for c in RFM_COLS],
                             *DEMO_COLS]], demo_levels)
    cols = feature_columns(train)
    score = score[["household_key", *cols]]

    kiem_tra = kiem_tra_tai_tao(hc, tx, camp, red)
    info = dict(ref=ref, window_days=window_days, n_train=len(train), n_score=len(score), n_features=len(cols),
                giay=round(time.time() - t0, 1))
    if verbose:
        print(f"Train: {len(train):,} cặp (hộ, chiến dịch), T=1 {train['T'].mean():.2%}, "
              f"Y = {C.OUTCOME} TB {train['Y'].mean():.2f}")
        print(f"Score: {len(score):,} hộ tại ref = {ref}; chiến dịch giả định {C.SCORING_CAMPAIGN_TYPE}, "
              f"cửa sổ {window_days} ngày (trung vị {C.SCORING_CAMPAIGN_TYPE}), OTHER_ACTIVE = {C.SCORING_OTHER_ACTIVE}")
        print(f"{len(cols)} đặc trưng: {cols}")
        print("\nKiểm tra tái tạo công thức PRE_* của Thịnh trên 75.000 dòng (sai lệch tuyệt đối):")
        print(kiem_tra.to_string(index=False))
        assert not train[cols].isna().any().any() and not score[cols].isna().any().any(), "còn ô trống"
    return train, score, kiem_tra, info


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    tao_thu_muc()
    train, score, kiem_tra, info = build()
    train.to_parquet(DATA_HO / "features_train.parquet", index=False)
    score.to_parquet(DATA_HO / "features_score.parquet", index=False)
    print(f"\nĐã lưu data/processed/ho/features_train.parquet, features_score.parquet ({info['giay']} giây)")


if __name__ == "__main__":
    main()
