"""Xuất dữ liệu cho giao diện Streamlit (app/) vào data/processed/app/ (gitignore, chỉ local).

Chạy từ gốc repo (sau rfm --validate và data_driven.run):  python -m src.model_driven.app_data

Đầu ra:
  households.parquet          mỗi household_key một dòng: recency_days, frequency, monetary (giá trị thô, để tính
                              lại điểm khi đổi trọng số RFM), pairs_sent, pairs_responded (số cặp hộ-chiến dịch được
                              gửi / có đổi coupon), uplift (mô hình mặc định), uplift_x, uplift_dr, trong_overlap (nếu có).
                              X-learner / DR-learner của phần A không cho khoảng tin cậy từng hộ -> không có cột KTC.
                              Thiếu ho/hh_uplift.csv thì các cột uplift để trống (app báo "chưa có dữ liệu").
  coupon_face_values.parquet  mệnh giá (USD) của các lượt đổi coupon đã khớp (không có household_key)
  rfm_validation_weights.csv, rfm_validation_n_tiers.csv, rfm_validation_single.csv   (chép từ data/processed/ nếu có)
  meta.json                   ngày chạy, ref, số dòng
"""
import datetime as dt
import json
import shutil
import sys

import numpy as np
import pandas as pd

from src import config as C
from src import dunnhumby as dh
from src.model_driven import rfm
from src.paths import DATA_APP, DATA_HO, DATA_PROCESSED, tao_thu_muc

VALIDATION_FILES = ["rfm_validation_weights.csv", "rfm_validation_n_tiers.csv", "rfm_validation_single.csv"]


def build(data: dict | None = None) -> tuple[pd.DataFrame, pd.Series, dict]:
    data = data or dh.doc_tat_ca()
    tx = data["tx"]
    ref = int(tx["DAY"].max()) + 1
    hh = rfm.compute_rfm(tx, ref)[["household_key", "recency_days", "frequency", "monetary"]]
    hh = hh.merge(rfm.cap_theo_ho(data), on="household_key", how="left")
    hh[["pairs_sent", "pairs_responded"]] = hh[["pairs_sent", "pairs_responded"]].fillna(0).astype(int)
    p = DATA_HO / "hh_uplift.csv"
    if p.exists():
        up = pd.read_csv(p)
        cot = ["household_key", "uplift_x", "uplift_dr"] + (["trong_overlap"] if "trong_overlap" in up.columns else [])
        hh = hh.merge(up[cot], on="household_key", how="left")
    else:
        hh["uplift_x"] = hh["uplift_dr"] = np.nan
    hh["uplift"] = hh[C.UPLIFT_COL[C.MODEL]]
    face = rfm.redeemed_face_values(data)["face_value"].astype(float).reset_index(drop=True)
    meta = dict(ngay_tao=dt.datetime.now().isoformat(timespec="seconds"), ref=ref, so_ho=len(hh),
                so_luot_doi=len(data["redemptions"]), so_luot_khop=len(face), co_uplift=bool(p.exists()),
                model_mac_dinh=C.MODEL)
    return hh, face, meta


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    tao_thu_muc()
    hh, face, meta = build()
    hh.to_parquet(DATA_APP / "households.parquet", index=False)
    pd.DataFrame({"face_value": face}).to_parquet(DATA_APP / "coupon_face_values.parquet", index=False)
    chep = []
    for f in VALIDATION_FILES:
        if (DATA_PROCESSED / f).exists():
            shutil.copyfile(DATA_PROCESSED / f, DATA_APP / f)
            chep.append(f)
    (DATA_APP / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"households.parquet: {len(hh):,} hộ; uplift: {'có' if meta['co_uplift'] else 'CHƯA CÓ'}; "
          f"coupon_face_values.parquet: {len(face):,} lượt; kiểm chứng: {chep or 'CHƯA CÓ'}")
    print(f"Đã lưu vào {DATA_APP}")


if __name__ == "__main__":
    main()
