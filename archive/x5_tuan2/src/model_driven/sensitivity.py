"""Bước 9: phân tích độ nhạy. Chạy lại Bước 6-8 với các tham số khác và so với kịch bản mặc định.

Chạy từ gốc repo:  python -m src.model_driven.sensitivity [--B 500000000]

Kịch bản mặc định: model = x (X-learner), gamma = 0.5, alpha = 0.15, kieu_sigma = n-1, trọng số 0.4/0.2/0.2/0.2.
Các kịch bản (mỗi lần đổi MỘT tham số):
  gamma = 0.3, 0.5, 0.7          (hệ số hiệu quả GIẢ ĐỊNH của gói, Bước 5-6)
  alpha = 0.15, 0.3, 0.5         (độ rộng khoảng PROMETHEE III, Bước 7)
  model = dr (DR-learner)        (mô hình uplift, Bước 6)
  kieu_sigma = n                 (BỔ SUNG: cách tính sigma theo notes/promethee.md, xem cau-hoi-mo.md Q10)
Không ghi đè các file của kịch bản mặc định. Đầu ra:
  data/processed/sensitivity.csv          mỗi (kịch bản, phân khúc) một dòng
  data/processed/sensitivity_summary.csv  mỗi kịch bản một dòng
"""
import argparse
import sys

import pandas as pd

from src.config import GAMMA, MODEL
from src.model_driven import allocate, alternatives, select_offer
from src.paths import DATA_PROCESSED

sys.stdout.reconfigure(encoding="utf-8")

MAC_DINH = dict(model=MODEL, gamma=GAMMA, alpha=select_offer.ALPHA, kieu_sigma="n-1")
KICH_BAN = (
    [("gamma", g) for g in (0.3, 0.5, 0.7)]
    + [("alpha", a) for a in (0.15, 0.3, 0.5)]
    + [("model", "dr")]
    + [("kieu_sigma", "n")]
)


def chay_kich_ban(tham_so: dict, B: float, cache: dict) -> pd.DataFrame:
    """Bước 6 -> 7 -> 8 cho một bộ tham số. Trả về bảng theo phân khúc."""
    key = (tham_so["gamma"], tham_so["model"])
    if key not in cache:  # Bước 6 chỉ phụ thuộc gamma và model
        df, seg, alt = alternatives.run(tham_so["gamma"], tham_so["model"], verbose=False)
        cache[key] = (df[["client_id", "segment"]], seg, alt)
    nhan, seg, alt = cache[key]

    rank, *_ = select_offer.run(alt, alpha=tham_so["alpha"], kieu_sigma=tham_so["kieu_sigma"])
    phan_bo = allocate.run(rank, seg, B)
    out = phan_bo[["segment", "ten_goi", "duoc_gui", "tong_chi_phi", "luot_mua_tang_du_kien"]].copy()
    out["goi_ngang_nhau"] = out["segment"].map(rank.groupby("segment")["goi_ngang_nhau"].first())
    return out, nhan


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--B", type=float, default=allocate.B_MAC_DINH)
    args = ap.parse_args()

    cache = {}
    goc, nhan_goc = chay_kich_ban(MAC_DINH, args.B, cache)
    bang, tom_tat = [], []
    for ten, gia_tri in KICH_BAN:
        ts = {**MAC_DINH, ten: gia_tri}
        kq, nhan = chay_kich_ban(ts, args.B, cache)
        # phân khúc phải giống hệt nhau giữa các kịch bản thì mới so sánh theo phân khúc được
        assert nhan.equals(nhan_goc), f"phân khúc khác nhau ở kịch bản {ten}={gia_tri}"
        m = kq.merge(goc, on="segment", suffixes=("", "_mac_dinh"))
        m["doi_goi"] = m["ten_goi"] != m["ten_goi_mac_dinh"]
        m["doi_quyet_dinh_gui"] = m["duoc_gui"] != m["duoc_gui_mac_dinh"]
        la_mac_dinh = gia_tri == MAC_DINH[ten]
        m.insert(0, "kich_ban", f"{ten}={gia_tri}" + (" (mặc định)" if la_mac_dinh else ""))
        bang.append(m)
        gui = m[m["duoc_gui"] == 1]
        tom_tat.append(dict(
            kich_ban=m["kich_ban"].iat[0],
            so_pk_doi_goi=int(m["doi_goi"].sum()),
            pk_doi_goi=", ".join(f"S{s:02d}: {a}->{b}" for s, a, b in
                                 m.loc[m.doi_goi, ["segment", "ten_goi_mac_dinh", "ten_goi"]].itertuples(index=False)),
            goi_duoc_chon=", ".join(f"{g} x{c}" for g, c in m["ten_goi"].value_counts().items()),
            so_pk_doi_quyet_dinh_gui=int(m["doi_quyet_dinh_gui"].sum()),
            pk_duoc_gui=" ".join(f"S{s:02d}" for s in gui["segment"]),
            chi_phi_da_dung=gui["tong_chi_phi"].sum(),
            luot_mua_tang_du_kien=gui["luot_mua_tang_du_kien"].sum(),
        ))

    bang = pd.concat(bang, ignore_index=True)
    tom_tat = pd.DataFrame(tom_tat)
    bang.to_csv(DATA_PROCESSED / "sensitivity.csv", index=False, encoding="utf-8-sig")
    tom_tat.to_csv(DATA_PROCESSED / "sensitivity_summary.csv", index=False, encoding="utf-8-sig")

    print(f"Ngân sách B = {args.B:,.0f}đ; mặc định: {MAC_DINH}")
    with pd.option_context("display.width", 250, "display.max_colwidth", 80):
        print(tom_tat.round(1).to_string(index=False))
    print("\nĐã lưu data/processed/sensitivity.csv, sensitivity_summary.csv")


if __name__ == "__main__":
    main()
