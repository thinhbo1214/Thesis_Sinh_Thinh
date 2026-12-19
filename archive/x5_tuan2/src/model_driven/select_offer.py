"""Bước 7(b): áp dụng PROMETHEE I, II, III để chọn gói ưu đãi cho từng phân khúc.

Chạy từ gốc repo:
  python -m src.model_driven.select_offer [--w 0.4 0.2 0.2 0.2] [--alpha 0.15] [--kieu-sigma n-1]

Đầu vào:  data/processed/alternatives.csv (Bước 6)
Đầu ra:   data/processed/ranking.csv, profile.csv, promethee1_relations.csv,
          bang_danh_gia.csv (bảng đánh giá a_i x g_j kèm trọng số, hướng, hàm ưu tiên, ngưỡng)

Cấu hình tiêu chí (đề xuất của Sinh, chưa có trong tài liệu):
  C1 hiệu quả    max  Linear  q = trung bình của k*SE (trên mọi phương án), p = độ lệch chuẩn của C1;
                              nếu p <= q thì p = 2q
  C2 độ bất định min  V-shape p = độ lệch chuẩn của C2
  C3 rủi ro      min  V-shape p = độ lệch chuẩn của C3
  C4 chi phí     min  V-shape p = độ lệch chuẩn của C4
  Độ lệch chuẩn tính trên toàn bộ phương án, dạng tổng thể (chia n, numpy ddof = 0).

Quy tắc CHỌN GÓI cho mỗi phân khúc:
  1. Lấy gói có phi cao nhất trong phân khúc.
  2. Thêm các gói cùng phân khúc có khoảng PROMETHEE III chồng với khoảng của gói đó (quan hệ I).
  3. Trong nhóm này, chọn gói rẻ nhất (C4 nhỏ nhất).
"""
import argparse
import sys

import numpy as np
import pandas as pd

from src.model_driven import promethee as pm
from src.paths import DATA_PROCESSED

sys.stdout.reconfigure(encoding="utf-8")

TIEU_CHI = ["C1_hieu_qua", "C2_do_bat_dinh", "C3_rui_ro", "C4_chi_phi"]
HUONG = ["max", "min", "min", "min"]
W_MAC_DINH = [0.4, 0.2, 0.2, 0.2]
ALPHA = 0.15


def cau_hinh_ham(alt: pd.DataFrame) -> list[dict]:
    """Hàm ưu tiên và ngưỡng của C1..C4, tính từ dữ liệu phương án."""
    q1 = float(alt["k_x_se"].mean())
    p1 = float(np.std(alt["C1_hieu_qua"]))
    if p1 <= q1:
        p1 = 2 * q1
    ham = [{"loai": "linear", "q": q1, "p": p1}]
    for c in TIEU_CHI[1:]:
        p = float(np.std(alt[c]))
        # tiêu chí không đổi giữa các phương án thì không phân biệt được -> mọi P = 0
        ham.append({"loai": "v_shape", "p": p} if p > 0 else {"loai": "usual"})
    return ham


def chon_goi(rank: pd.DataFrame, quan_he_III: np.ndarray) -> pd.Series:
    """Áp dụng quy tắc chọn gói; trả về cột bool 'duoc_chon' và cột 'nhom_ngang_nhau'."""
    duoc_chon = pd.Series(False, index=rank.index)
    nhom = pd.Series("", index=rank.index)
    for _, g in rank.groupby("segment"):
        best = g["phi"].idxmax()
        ngang = [i for i in g.index if i == best or quan_he_III[best, i] == "I"]
        chon = rank.loc[ngang, "C4_chi_phi"].idxmin()
        duoc_chon[chon] = True
        nhom[g.index] = ", ".join(rank.loc[ngang, "ma_goi"])
    return duoc_chon, nhom


TEN_TIEU_CHI = ["g1: C1 Hiệu quả", "g2: C2 Độ bất định", "g3: C3 Rủi ro", "g4: C4 Chi phí (đ/khách)"]
TEN_HAM = {"usual": "Usual", "u_shape": "U-shape", "v_shape": "V-shape",
           "level": "Level", "linear": "Linear", "gaussian": "Gaussian"}
TEN_THAM_SO = {"q": "Ngưỡng bàng quan", "p": "Ngưỡng ưu tiên hẳn", "s": "Tham số Gauss"}


def _so(v) -> str:
    """Ghi số dạng thập phân thường (không dùng dạng 1e-05), tối đa 6 chữ số sau dấu chấm."""
    return f"{float(v):.6f}".rstrip("0").rstrip(".")


def bang_danh_gia(alt: pd.DataFrame, w, ham: list[dict]) -> pd.DataFrame:
    """Bảng đánh giá của PROMETHEE: hàng = phương án a_i, cột = tiêu chí g_j, ô = g_j(a_i).

    Các hàng đầu ghi thông tin của từng tiêu chí: trọng số w_j (đã chuẩn hóa), hướng, hàm ưu tiên
    và ngưỡng (giống bố cục bảng đánh giá của phần mềm Visual PROMETHEE). Chỉ ghi dòng tham số
    (q, p, s) nếu có hàm dùng đến. Thứ tự a_i trùng thứ tự dòng của alternatives.csv và ranking.csv.
    """
    rows = [["w", "Trọng số", *[_so(x) for x in w]],
            ["", "Hướng", *HUONG],
            ["", "Hàm ưu tiên", *[TEN_HAM[h["loai"]] for h in ham]]]
    for t, nhan in TEN_THAM_SO.items():
        if any(t in h for h in ham):
            rows.append([t, nhan, *[_so(h[t]) if t in h else "" for h in ham]])
    for i, r in enumerate(alt.itertuples(index=False), 1):
        rows.append([f"a{i}", f"S{r.segment:02d} - {r.ten_goi}",
                     _so(r.C1_hieu_qua), _so(r.C2_do_bat_dinh), _so(r.C3_rui_ro), _so(r.C4_chi_phi)])
    return pd.DataFrame(rows, columns=["Ký hiệu", "Phương án", *TEN_TIEU_CHI])


def run(alt: pd.DataFrame, w=W_MAC_DINH, alpha=ALPHA, kieu_sigma="n-1"):
    """Chạy PROMETHEE trên mọi phương án cùng lúc. Trả về (ranking, profile, quan_he_I, ham, kq)."""
    ham = cau_hinh_ham(alt)
    kq = pm.chay_promethee(alt[TIEU_CHI].to_numpy(), HUONG, w, ham, alpha=alpha, kieu_sigma=kieu_sigma)

    rank = alt[["phuong_an", "segment", "ma_goi", "ten_goi", "so_khach", *TIEU_CHI]].copy()
    rank["phi_cong"], rank["phi_tru"], rank["phi"] = kq["phi_cong"], kq["phi_tru"], kq["phi"]
    rank["hang_II"] = kq["hang_II"]
    rank["sigma"], rank["can_duoi"], rank["can_tren"] = kq["sigma"], kq["can_duoi"], kq["can_tren"]
    rank["duoc_chon"], rank["goi_ngang_nhau"] = chon_goi(rank, kq["quan_he_III"])

    profile = pd.DataFrame(kq["profile"], columns=[f"phi_{c}" for c in TIEU_CHI])
    profile.insert(0, "phuong_an", alt["phuong_an"].to_numpy())
    profile["phi"] = kq["phi"]

    # PROMETHEE I: mỗi cặp một dòng; "P" đổi chiều để luôn đọc là "a hơn b"
    ten = alt["phuong_an"].to_numpy()
    rows = []
    n = len(alt)
    for a in range(n):
        for b in range(a + 1, n):
            r = kq["quan_he_I"][a, b]
            if r == "P-":
                rows.append((ten[b], "P", ten[a]))
            else:
                rows.append((ten[a], r, ten[b]))
    rel = pd.DataFrame(rows, columns=["a", "quan_he", "b"])
    return rank, profile, rel, ham, kq


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--w", type=float, nargs=4, default=W_MAC_DINH, metavar=("C1", "C2", "C3", "C4"))
    ap.add_argument("--alpha", type=float, default=ALPHA)
    ap.add_argument("--kieu-sigma", choices=["n-1", "n"], default="n-1")
    args = ap.parse_args()

    alt = pd.read_csv(DATA_PROCESSED / "alternatives.csv")
    rank, profile, rel, ham, kq = run(alt, args.w, args.alpha, args.kieu_sigma)

    rank.to_csv(DATA_PROCESSED / "ranking.csv", index=False, encoding="utf-8-sig")
    profile.to_csv(DATA_PROCESSED / "profile.csv", index=False, encoding="utf-8-sig")
    rel.to_csv(DATA_PROCESSED / "promethee1_relations.csv", index=False, encoding="utf-8-sig")
    bang_danh_gia(alt, kq["w"], ham).to_csv(DATA_PROCESSED / "bang_danh_gia.csv",
                                            index=False, encoding="utf-8-sig")

    print(f"{len(alt)} phương án; trọng số {np.round(kq['w'], 3).tolist()}; alpha = {args.alpha}; "
          f"kieu_sigma = {args.kieu_sigma}")
    for c, h, hh in zip(TIEU_CHI, HUONG, ham):
        print(f"  {c:15s} {h}  {hh}")
    with pd.option_context("display.width", 250, "display.max_rows", 100):
        cols = ["phuong_an", "C1_hieu_qua", "C2_do_bat_dinh", "C3_rui_ro", "C4_chi_phi",
                "phi_cong", "phi_tru", "phi", "hang_II", "sigma", "can_duoi", "can_tren",
                "goi_ngang_nhau", "duoc_chon"]
        print("\nXếp hạng (sắp theo phi giảm dần):")
        print(rank.sort_values("phi", ascending=False)[cols].round(4).to_string(index=False))
        print("\nGói được chọn cho từng phân khúc:")
        print(rank[rank.duoc_chon][["segment", "ten_goi", "phi", "hang_II", "goi_ngang_nhau"]]
              .round(4).to_string(index=False))
    print(f"\nPROMETHEE I: {rel.quan_he.value_counts().to_dict()} (trên {len(rel)} cặp)")
    print("Đã lưu data/processed/ranking.csv, profile.csv, promethee1_relations.csv, bang_danh_gia.csv")


if __name__ == "__main__":
    main()
