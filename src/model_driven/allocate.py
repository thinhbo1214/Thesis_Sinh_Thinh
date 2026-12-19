"""Bước 8 (tuần 3): quy hoạch tuyến tính chọn hộ nhận ưu đãi trong ngân sách B.

Chạy từ gốc repo:  python -m src.model_driven.allocate [--B 120.5]

Bài toán (task tuần 3, mục 3.4), giải bằng scipy.optimize.linprog (HiGHS):
    max   sum_i  phi_i * x_i                 phi_i = luồng ròng PROMETHEE II của hộ i (Bước 7)
    s.t.  sum_i  c_i * x_i <= B              c_i = gói_i * p_redeem_cost(hạng của i), USD
          0 <= x_i <= 1,   x_i = 0 nếu uplift_i <= 0
  x_i liên tục: nghiệm là "knapsack phân số" - mọi hộ có x = 0 hoặc 1, nhiều nhất một hộ có 0 < x < 1.
  B mặc định = B_TY_LE (50%) x tổng c_i của các hộ có uplift > 0 (src/config.py). Hộ có phi <= 0 không bao giờ được
  chọn (tăng x làm giảm mục tiêu), nên ngân sách lớn có thể không dùng hết (notes/cau-hoi-mo.md Q4).

Đầu vào:  data/processed/ho/ranking.csv (Bước 7)
Đầu ra:
  data/processed/ho/allocation.csv         TỪNG HỘ: household_key, hạng, gói, uplift, phi, x, chi phí - chỉ local
  data/processed/allocation_summary.csv    theo hạng + dòng tổng (không có hộ)
"""
import argparse
import sys

import numpy as np
import pandas as pd
from scipy.optimize import linprog

from src import config as C
from src.paths import DATA_HO, DATA_PROCESSED, tao_thu_muc


def ngan_sach_mac_dinh(alt: pd.DataFrame, ty_le: float = C.B_TY_LE, nguong: float = 0.0) -> float:
    """B = ty_le x tổng chi phí kỳ vọng nếu gửi mọi hộ có uplift > nguong (mặc định 0)."""
    return float(ty_le * alt.loc[alt["uplift"] > nguong, "chi_phi"].sum())


def giai_lp(phi, c, uplift, B: float, nguong: float = 0.0) -> np.ndarray:
    """max phi.x  s.t. c.x <= B, 0 <= x <= 1, x = 0 nếu uplift <= nguong (mặc định 0). Trả về x."""
    phi, c, uplift = (np.asarray(v, dtype=float) for v in (phi, c, uplift))
    ub = np.where(uplift > nguong, 1.0, 0.0)
    kq = linprog(-phi, A_ub=c[None, :], b_ub=[B], bounds=np.column_stack([np.zeros_like(ub), ub]),
                 method="highs")
    if kq.status != 0:
        raise RuntimeError(f"linprog không giải được: {kq.message}")
    x = np.clip(kq.x, 0, 1)
    x[np.abs(x) < 1e-9] = 0.0
    x[np.abs(x - 1) < 1e-9] = 1.0
    return x


def run(rank: pd.DataFrame, B: float | None = None, nguong: float = 0.0) -> tuple[pd.DataFrame, float]:
    """Bảng phân bổ từng hộ và B đã dùng."""
    B = ngan_sach_mac_dinh(rank, nguong=nguong) if B is None else float(B)
    x = giai_lp(rank["phi"], rank["chi_phi"], rank["uplift"], B, nguong)
    out = rank[["household_key", "tier", "tier_name", "goi", "uplift", "S", "phi", "hang_II", "chi_phi"]].copy()
    out = out.rename(columns={"chi_phi": "c_i"})
    out["x"] = x
    out["chi_phi"] = out["c_i"] * out["x"]
    out["uplift_ky_vong"] = out["uplift"] * out["x"]
    out["ngan_sach"] = B
    return out.sort_values(["x", "phi"], ascending=False).reset_index(drop=True), B


def chon_tham_lam(df: pd.DataFrame, thu_tu: list[str], B: float, chi_du_dieu_kien: bool = False,
                  nguong: float = 0.0) -> pd.DataFrame:
    """Cách chọn ĐƠN GIẢN để so sánh với LP: sắp hộ theo các cột `thu_tu` (giảm dần), lấy lần lượt từ trên xuống
    khi tổng chi phí c_i còn <= B (hộ nào không vừa thì bỏ qua, xét hộ sau).
    df cần cột household_key, chi_phi, uplift và các cột trong thu_tu. chi_du_dieu_kien: chỉ xét hộ uplift > nguong.
    Trả về df đã sắp với cột x (0/1)."""
    d = df[df["uplift"] > nguong] if chi_du_dieu_kien else df
    d = d.sort_values(thu_tu, ascending=False, kind="stable").copy()
    x, tong = np.zeros(len(d)), 0.0
    for i, c in enumerate(d["chi_phi"].to_numpy(dtype=float)):
        if tong + c <= B + 1e-12:
            x[i], tong = 1.0, tong + c
    d["x"] = x
    return d


def tom_tat(out: pd.DataFrame) -> pd.DataFrame:
    """Theo hạng + dòng tổng: số hộ, số hộ đủ điều kiện, số được gửi, chi phí, uplift kỳ vọng."""
    g = out.assign(du=out["uplift"] > 0, gui=out["x"] > 0, phan_so=(out["x"] > 0) & (out["x"] < 1))
    agg = dict(so_ho=("household_key", "size"), so_ho_uplift_duong=("du", "sum"), so_ho_duoc_gui=("gui", "sum"),
               so_ho_x_phan_so=("phan_so", "sum"), tong_x=("x", "sum"), chi_phi=("chi_phi", "sum"),
               uplift_ky_vong=("uplift_ky_vong", "sum"))
    t = g.groupby(["tier", "tier_name"]).agg(**agg).sort_index(ascending=False).reset_index()
    t.insert(4, "goi_khi_gui", t["tier"].map(out.loc[out["goi"] > 0].groupby("tier")["goi"].max()).fillna(0.0))
    tong = dict(tier=0, tier_name="Tổng", goi_khi_gui=np.nan, so_ho=len(g), so_ho_uplift_duong=int(g["du"].sum()),
                so_ho_duoc_gui=int(g["gui"].sum()), so_ho_x_phan_so=int(g["phan_so"].sum()), tong_x=g["x"].sum(),
                chi_phi=g["chi_phi"].sum(), uplift_ky_vong=g["uplift_ky_vong"].sum())
    t = pd.concat([t, pd.DataFrame([tong])], ignore_index=True)
    t["ngan_sach"] = out["ngan_sach"].iat[0]
    t["ty_le_ngan_sach_da_dung"] = t["chi_phi"] / t["ngan_sach"]
    return t


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--B", type=float, default=None, help="ngân sách (USD); mặc định B_TY_LE x tổng c_i (uplift > 0)")
    a = ap.parse_args()
    tao_thu_muc()

    rank = pd.read_csv(DATA_HO / "ranking.csv")
    out, B = run(rank, a.B)
    out.to_csv(DATA_HO / "allocation.csv", index=False, encoding="utf-8-sig")
    t = tom_tat(out)
    t.round(4).to_csv(DATA_PROCESSED / "allocation_summary.csv", index=False, encoding="utf-8-sig")

    tong = t.iloc[-1]
    print(f"Ngân sách B = {B:,.2f} USD ({'--B' if a.B is not None else f'{C.B_TY_LE:.0%} tổng c_i của hộ uplift > 0'})")
    with pd.option_context("display.width", 200):
        print(t.round(3).to_string(index=False))
    print(f"\nGửi {int(tong.so_ho_duoc_gui):,} hộ (trong đó {int(tong.so_ho_x_phan_so)} hộ x phân số), "
          f"dùng {tong.chi_phi:,.2f} USD = {tong.ty_le_ngan_sach_da_dung:.1%} ngân sách; "
          f"uplift kỳ vọng {tong.uplift_ky_vong:,.2f} USD/tuần; tổng phi.x = {(out.phi * out.x).sum():.4f}")
    print("Đã lưu data/processed/ho/allocation.csv, allocation_summary.csv")


if __name__ == "__main__":
    main()
