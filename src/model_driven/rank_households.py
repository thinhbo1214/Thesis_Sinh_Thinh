"""Bước 7 (tuần 3): PROMETHEE I, II, III trên TỪNG HỘ (thay select_offer.py của tuần 2).

Chạy từ gốc repo:
  python -m src.model_driven.rank_households [--w 0.5 0.25 0.25] [--alpha 0.15] [--kieu-sigma n-1|n]

Tuần 2 xếp hạng 30 phương án (phân khúc x gói) rồi chọn gói. Tuần 3 gói do RFM quyết định (gói của hạng), nên
PROMETHEE chỉ còn xếp hạng các hộ: phương án = hộ, 3 tiêu chí (src/config.py):
  uplift  max  Linear   q = 0.1 sigma, p = 1 sigma   (sigma = độ lệch chuẩn tổng thể của tiêu chí trên mọi hộ)
  S       max  Linear   q = 1 điểm, p = 5 điểm (một hạng)
  chi_phi min  V-shape  p = 1 sigma
Trọng số mặc định 0.5 / 0.25 / 0.25. Thư viện promethee.py giữ nguyên công thức.

Đầu vào:  data/processed/ho/alternatives.csv (Bước 6)
Đầu ra:
  data/processed/ho/ranking.csv, ho/bang_danh_gia.csv    TỪNG HỘ (household_key) - chỉ local
  data/processed/promethee_config.csv                    trọng số, hướng, hàm ưu tiên, ngưỡng (không có hộ)
  data/processed/promethee_tier_summary.csv              phi theo hạng RFM
  data/processed/promethee_relations_by_tier.csv         số cặp P / I / R (PROMETHEE I) và P / I (III) theo cặp hạng
"""
import argparse
import sys

import numpy as np
import pandas as pd

from src import config as C
from src.model_driven import promethee as pm
from src.paths import DATA_HO, DATA_PROCESSED, tao_thu_muc

TEN_TIEU_CHI = {"uplift": "g1: Uplift (USD/tuần)", "S": "g2: Điểm RFM S", "chi_phi": "g3: Chi phí kỳ vọng c_i (USD)"}
TEN_HAM = {"usual": "Usual", "u_shape": "U-shape", "v_shape": "V-shape",
           "level": "Level", "linear": "Linear", "gaussian": "Gaussian"}
TEN_THAM_SO = {"q": "Ngưỡng bàng quan", "p": "Ngưỡng ưu tiên hẳn", "s": "Tham số Gauss"}


def _nguong(v, sigma: float) -> float:
    """'0.1_std' -> 0.1 * sigma; số -> giữ nguyên."""
    if isinstance(v, str) and v.endswith("_std"):
        return float(v[:-4]) * sigma
    return float(v)


def cau_hinh_ham(alt: pd.DataFrame, ham_cfg=None) -> list[dict]:
    """Đổi cấu hình hàm ưu tiên trong config (ngưỡng theo sigma) thành số cụ thể cho dữ liệu này."""
    ham_cfg = ham_cfg or C.PROMETHEE_HAM
    out = []
    for c, h in zip(C.PROMETHEE_CRITERIA, ham_cfg):
        sigma = float(np.std(alt[c]))
        if sigma == 0:  # tiêu chí không đổi giữa các hộ thì không phân biệt được
            out.append({"loai": "usual"})
            continue
        d = {"loai": h["loai"], **{k: _nguong(v, sigma) for k, v in h.items() if k != "loai"}}
        if d["loai"] in ("linear", "level") and d["p"] <= d["q"]:
            d["p"] = 2 * d["q"] if d["q"] > 0 else sigma
        out.append(d)
    return out


def _so(v) -> str:
    return f"{float(v):.6f}".rstrip("0").rstrip(".")


def promethee_config(w, ham: list[dict]) -> pd.DataFrame:
    """Phần đầu của bảng đánh giá: trọng số, hướng, hàm ưu tiên, ngưỡng của từng tiêu chí."""
    rows = [["w", "Trọng số", *[_so(x) for x in w]],
            ["", "Hướng", *C.PROMETHEE_HUONG],
            ["", "Hàm ưu tiên", *[TEN_HAM[h["loai"]] for h in ham]]]
    for t, nhan in TEN_THAM_SO.items():
        if any(t in h for h in ham):
            rows.append([t, nhan, *[_so(h[t]) if t in h else "" for h in ham]])
    return pd.DataFrame(rows, columns=["Ký hiệu", "Phương án", *[TEN_TIEU_CHI[c] for c in C.PROMETHEE_CRITERIA]])


def bang_danh_gia(alt: pd.DataFrame, w, ham: list[dict]) -> pd.DataFrame:
    """Bảng đánh giá a_i x g_j (giống bố cục Visual PROMETHEE). Có household_key -> chỉ local."""
    head = promethee_config(w, ham)
    body = pd.DataFrame({"Ký hiệu": [f"a{i}" for i in range(1, len(alt) + 1)],
                         "Phương án": [f"Hộ {k} ({t})" for k, t in zip(alt.household_key, alt.tier_name)],
                         **{TEN_TIEU_CHI[c]: alt[c].map(_so) for c in C.PROMETHEE_CRITERIA}})
    return pd.concat([head, body], ignore_index=True)


def run(alt: pd.DataFrame, w=None, alpha=C.ALPHA, kieu_sigma=C.KIEU_SIGMA, ham_cfg=None):
    """Chạy PROMETHEE trên mọi hộ. Trả về (ranking, ham, kq).
    ham_cfg: cấu hình hàm ưu tiên dạng như C.PROMETHEE_HAM (ngưỡng số hoặc "x_std"); mặc định lấy từ config."""
    w = C.PROMETHEE_W if w is None else w
    ham = cau_hinh_ham(alt, ham_cfg)
    kq = pm.chay_promethee(alt[C.PROMETHEE_CRITERIA].to_numpy(dtype=float), C.PROMETHEE_HUONG, w, ham,
                           alpha=alpha, kieu_sigma=kieu_sigma)
    rank = alt.copy()
    rank["phi_cong"], rank["phi_tru"], rank["phi"] = kq["phi_cong"], kq["phi_tru"], kq["phi"]
    rank["hang_II"] = kq["hang_II"]
    for j, c in enumerate(C.PROMETHEE_CRITERIA):
        rank[f"phi_{c}"] = kq["profile"][:, j]
    rank["sigma_III"], rank["can_duoi"], rank["can_tren"] = kq["sigma"], kq["can_duoi"], kq["can_tren"]
    return rank, ham, kq


def tom_tat_theo_hang(rank: pd.DataFrame) -> pd.DataFrame:
    top = rank["hang_II"] <= np.ceil(0.2 * len(rank))
    return (rank.assign(top20=top).groupby(["tier", "tier_name"])
                .agg(so_ho=("household_key", "size"), phi_tb=("phi", "mean"), phi_trung_vi=("phi", "median"),
                     phi_min=("phi", "min"), phi_max=("phi", "max"), hang_II_trung_vi=("hang_II", "median"),
                     ty_le_top20=("top20", "mean"), ty_le_phi_duong=("phi", lambda s: (s > 0).mean()),
                     uplift_tb=("uplift", "mean"), S_tb=("S", "mean"), chi_phi=("chi_phi", "mean"))
                .sort_index(ascending=False).reset_index())


def quan_he_theo_hang(rank: pd.DataFrame, kq: dict) -> pd.DataFrame:
    """Đếm quan hệ PROMETHEE I và III giữa các cặp hộ, gộp theo cặp hạng (ta >= tb)."""
    tier = rank["tier"].to_numpy()
    rows = []
    for ta in range(5, 0, -1):
        ia = np.flatnonzero(tier == ta)
        for tb in range(ta, 0, -1):
            ib = np.flatnonzero(tier == tb)
            row = dict(hang_a=ta, hang_b=tb)
            for ten, M in (("I", kq["quan_he_I"]), ("III", kq["quan_he_III"])):
                sub = M[np.ix_(ia, ib)]
                if ta == tb:
                    sub = sub[np.triu_indices(len(ia), k=1)]
                vals, cnt = np.unique(sub.astype(str), return_counts=True)
                d = dict(zip(vals, cnt))
                row[f"{ten}_so_cap"] = int(sub.size)
                row[f"{ten}_a_hon_b"] = int(d.get("P", 0))
                row[f"{ten}_b_hon_a"] = int(d.get("P-", 0))
                row[f"{ten}_bang_quan"] = int(d.get("I", 0))
                if ten == "I":
                    row["I_khong_so_sanh"] = int(d.get("R", 0))
            rows.append(row)
    return pd.DataFrame(rows)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--w", type=float, nargs=3, default=C.PROMETHEE_W, metavar=("UPLIFT", "S", "CHI_PHI"))
    ap.add_argument("--alpha", type=float, default=C.ALPHA)
    ap.add_argument("--kieu-sigma", choices=["n-1", "n"], default=C.KIEU_SIGMA)
    a = ap.parse_args()
    tao_thu_muc()

    alt = pd.read_csv(DATA_HO / "alternatives.csv")
    rank, ham, kq = run(alt, a.w, a.alpha, a.kieu_sigma)
    rank.to_csv(DATA_HO / "ranking.csv", index=False, encoding="utf-8-sig")
    bang_danh_gia(alt, kq["w"], ham).to_csv(DATA_HO / "bang_danh_gia.csv", index=False, encoding="utf-8-sig")
    promethee_config(kq["w"], ham).to_csv(DATA_PROCESSED / "promethee_config.csv", index=False, encoding="utf-8-sig")
    ts = tom_tat_theo_hang(rank)
    ts.round(4).to_csv(DATA_PROCESSED / "promethee_tier_summary.csv", index=False, encoding="utf-8-sig")
    qh = quan_he_theo_hang(rank, kq)
    qh.to_csv(DATA_PROCESSED / "promethee_relations_by_tier.csv", index=False)

    print(f"{len(alt):,} phương án (hộ); trọng số {np.round(kq['w'], 3).tolist()}; alpha = {a.alpha}; "
          f"kieu_sigma = {a.kieu_sigma}")
    for c, hg, h in zip(C.PROMETHEE_CRITERIA, C.PROMETHEE_HUONG, ham):
        print(f"  {c:8s} {hg}  {h}")
    with pd.option_context("display.width", 250):
        print("\nPhi theo hạng RFM:")
        print(ts.round(4).to_string(index=False))
        print("\nQuan hệ theo cặp hạng (PROMETHEE I: P / P- / I / R; III: P / P- / I):")
        print(qh.to_string(index=False))
    print("\nĐã lưu data/processed/ho/ranking.csv, ho/bang_danh_gia.csv, promethee_config.csv, "
          "promethee_tier_summary.csv, promethee_relations_by_tier.csv")


if __name__ == "__main__":
    main()
