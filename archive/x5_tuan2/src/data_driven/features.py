"""Bước 2: tạo data/processed/features.parquet, mỗi client_id một dòng.

Chạy từ gốc repo: python -m src.data_driven.features
Đọc data/raw/purchases.csv, clients.csv, uplift_train.csv.

- purchases.csv (~4,5 GB) được đọc bằng polars scan_csv + streaming, không nạp hết vào RAM.
- purchase_sum và điểm lặp lại theo từng dòng sản phẩm -> gộp theo transaction_id trước,
  rồi mới gộp theo client_id.
- Ngày mốc = transaction_datetime lớn nhất trong purchases.csv.
- first_redeem_date chỉ dùng để tạo cờ 0/1 "đã dùng điểm trước ngày mốc" (tránh rò rỉ dữ liệu).
"""
import sys
import time
from datetime import timedelta
import polars as pl

from src.paths import DATA_PROCESSED, DATA_RAW

sys.stdout.reconfigure(encoding="utf-8")  # in tiếng Việt / bảng polars không lỗi bảng mã trên Windows

PURCHASES = DATA_RAW / "purchases.csv"
CLIENTS = DATA_RAW / "clients.csv"
TRAIN = DATA_RAW / "uplift_train.csv"
OUT = DATA_PROCESSED / "features.parquet"

FMT = "%Y-%m-%d %H:%M:%S"
AGE_MIN, AGE_MAX = 14, 90
WINDOW_DAYS = 30

PURCHASE_TYPES = {
    "client_id": pl.String,
    "transaction_id": pl.String,
    "transaction_datetime": pl.String,
    "regular_points_received": pl.Float64,
    "express_points_received": pl.Float64,
    "regular_points_spent": pl.Float64,
    "express_points_spent": pl.Float64,
    "purchase_sum": pl.Float64,
    "store_id": pl.String,
}


def build_transactions() -> pl.DataFrame:
    """Đọc streaming purchases.csv và gộp về mức giao dịch (một dòng mỗi transaction_id)."""
    lf = pl.scan_csv(PURCHASES, schema_overrides=PURCHASE_TYPES)
    print("Cột trong purchases.csv:", lf.collect_schema().names())

    num = lambda c: pl.col(c).fill_null(0.0)
    return (
        lf.select(list(PURCHASE_TYPES))
        .with_columns(
            pl.col("transaction_datetime").str.to_datetime(FMT),
            (num("regular_points_received") + num("express_points_received")).alias("pts_recv"),
            (num("regular_points_spent") + num("express_points_spent")).alias("pts_spent"),
        )
        .group_by("client_id", "transaction_id")
        .agg(
            pl.len().alias("n_rows"),
            pl.col("transaction_datetime").max().alias("dt"),
            pl.col("transaction_datetime").min().alias("dt_min"),
            pl.col("purchase_sum").max(),
            pl.col("purchase_sum").min().alias("purchase_sum_min"),
            pl.col("pts_recv").max(),
            pl.col("pts_recv").min().alias("pts_recv_min"),
            pl.col("pts_spent").max(),
            pl.col("pts_spent").min().alias("pts_spent_min"),
            pl.col("store_id").first(),
        )
        .collect(engine="streaming")
    )


def check_transactions(trn: pl.DataFrame) -> None:
    """In các kiểm tra: số dòng, số giao dịch, giá trị có thật sự lặp lại trong một đơn không."""
    print(f"  Số dòng purchases.csv (dòng sản phẩm): {trn['n_rows'].sum():,}")
    print(f"  Số giao dịch (client_id, transaction_id): {trn.height:,}")
    print(f"  transaction_id khác nhau: {trn['transaction_id'].n_unique():,}")
    for col in ["dt", "purchase_sum", "pts_recv", "pts_spent"]:
        lo = "dt_min" if col == "dt" else f"{col}_min"
        bad = trn.filter(pl.col(col) != pl.col(lo)).height
        print(f"  Giao dịch có '{col}' không đồng nhất giữa các dòng sản phẩm: {bad:,}")
    print(f"  purchase_sum thiếu: {trn['purchase_sum'].null_count():,}")
    print(f"  Khoảng điểm nhận / giao dịch: [{trn['pts_recv'].min()}, {trn['pts_recv'].max()}]")
    print(f"  Khoảng điểm dùng / giao dịch (giá trị gốc): "
          f"[{trn['pts_spent_min'].min()}, {trn['pts_spent'].max()}]")


def client_purchase_features(trn: pl.DataFrame, ref) -> pl.DataFrame:
    cutoff = ref - timedelta(days=WINDOW_DAYS)
    return (
        trn.group_by("client_id")
        .agg(
            pl.col("dt").max().alias("last_dt"),
            pl.len().alias("n_purchases"),
            pl.col("purchase_sum").sum().alias("total_spend"),
            (pl.col("dt") > cutoff).sum().alias("n_purchases_30d"),
            pl.col("pts_recv").sum().alias("points_received"),
            pl.col("pts_spent").abs().sum().alias("points_spent"),
            pl.col("store_id").drop_nulls().n_unique().alias("n_stores"),
        )
        .with_columns(
            (pl.lit(ref) - pl.col("last_dt")).dt.total_days().alias("recency_days"),
            (pl.col("total_spend") / pl.col("n_purchases")).alias("avg_spend"),
        )
        .drop("last_dt")
    )


def client_features(ref) -> pl.DataFrame:
    cl = pl.read_csv(
        CLIENTS,
        schema_overrides={"client_id": pl.String, "first_issue_date": pl.String,
                          "first_redeem_date": pl.String, "age": pl.Float64, "gender": pl.String},
    )
    print("Cột trong clients.csv:", cl.columns)
    cl = cl.with_columns(
        pl.col("first_issue_date").str.to_datetime(FMT),
        pl.col("first_redeem_date").str.to_datetime(FMT),
    )

    valid_age = pl.col("age").is_between(AGE_MIN, AGE_MAX)
    age_median = cl.filter(valid_age)["age"].median()
    n_bad_age = cl.filter(~valid_age.fill_null(False)).height
    n_future_redeem = cl.filter(pl.col("first_redeem_date") > ref).height
    print(f"  Số khách: {cl.height:,}")
    print(f"  Tuổi ngoài [{AGE_MIN}, {AGE_MAX}] hoặc thiếu: {n_bad_age:,} -> điền trung vị = {age_median}")
    print(f"  Giới tính: {dict(cl['gender'].value_counts().iter_rows())}")
    print(f"  first_redeem_date SAU ngày mốc (bị loại, chỉ giữ cờ): {n_future_redeem:,}")
    print(f"  first_issue_date thiếu: {cl['first_issue_date'].null_count():,}, "
          f"sau ngày mốc: {cl.filter(pl.col('first_issue_date') > ref).height:,}")

    cl = cl.with_columns(
        (~valid_age).fill_null(True).cast(pl.Int8).alias("age_missing"),
        pl.when(valid_age).then(pl.col("age")).otherwise(age_median).alias("age"),
        (pl.lit(ref) - pl.col("first_issue_date")).dt.total_days().alias("days_since_first_issue"),
        (pl.col("first_redeem_date").is_not_null() & (pl.col("first_redeem_date") < ref))
        .fill_null(False).cast(pl.Int8).alias("redeemed_before_ref"),
    )
    dummies = cl.select("gender").to_dummies().cast(pl.Int8)
    return pl.concat([cl.drop("gender", "first_issue_date", "first_redeem_date"), dummies],
                     how="horizontal")


def main() -> None:
    t0 = time.time()
    print("== Gộp purchases.csv theo giao dịch (streaming) ==")
    trn = build_transactions()
    print(f"  Xong sau {time.time() - t0:.0f} giây")
    check_transactions(trn)

    ref = trn["dt"].max()
    print(f"\nNgày mốc (transaction_datetime lớn nhất): {ref}")

    print("\n== Đặc trưng mua hàng theo client_id ==")
    purch = client_purchase_features(trn, ref)
    del trn
    print(f"  Số khách có giao dịch: {purch.height:,}")

    print("\n== Đặc trưng từ clients.csv ==")
    cl = client_features(ref)

    feats = cl.join(purch, on="client_id", how="left")
    no_purch = feats["n_purchases"].null_count()
    print(f"\nKhách không có giao dịch nào: {no_purch:,}")
    print(f"Khách có giao dịch nhưng không có trong clients.csv: "
          f"{purch.join(cl, on='client_id', how='anti').height:,}")
    feats = feats.with_columns(
        pl.col("n_purchases", "total_spend", "n_purchases_30d", "points_received",
               "points_spent", "n_stores", "avg_spend").fill_null(0),
        # chưa từng mua: coi lần "mua cuối" là lúc nhận thẻ
        pl.col("recency_days").fill_null(pl.col("days_since_first_issue")),
    )

    order = ["client_id", "age", "age_missing", "gender_F", "gender_M", "gender_U",
             "days_since_first_issue", "redeemed_before_ref", "recency_days", "n_purchases",
             "total_spend", "avg_spend", "n_purchases_30d", "points_received", "points_spent",
             "n_stores"]
    extra = [c for c in feats.columns if c not in order]  # ví dụ gender_null nếu có
    feats = feats.select(order + extra)

    assert feats["client_id"].is_unique().all(), "client_id bị trùng"
    train_ids = pl.read_csv(TRAIN, columns=["client_id"])
    missing_train = train_ids.join(feats, on="client_id", how="anti").height
    print(f"Khách trong uplift_train.csv không có đặc trưng: {missing_train:,}")
    print(f"Ô trống còn lại: {feats.null_count().sum_horizontal().item():,}")

    feats.write_parquet(OUT)
    print(f"\nĐã lưu {OUT} : {feats.height:,} dòng x {feats.width} cột "
          f"(tổng thời gian {time.time() - t0:.0f} giây)")
    with pl.Config(tbl_cols=-1, tbl_width_chars=250, float_precision=2):
        print(feats.drop("client_id").describe())


if __name__ == "__main__":
    main()
