"""Bước 8: chia ngân sách B cho các phân khúc (mỗi phân khúc đã có 1 gói từ Bước 7).

Chạy từ gốc repo:  python -m src.model_driven.allocate [--B 500000000]

Bài toán quy hoạch 0/1 (scipy.optimize.milp), x_s = 1 nếu gửi gói đã chọn cho phân khúc s:
    max   sum_s  C1_s * n_s * x_s          (số lượt mua tăng thêm dự kiến)
    s.t.  sum_s  C4_s * n_s * x_s <= B     (tổng chi phí không vượt ngân sách)
          x_s in {0, 1}
  C1_s = k * uplift trung bình (k là hệ số GIẢ ĐỊNH của gói), n_s = số khách, C4_s = chi phí mỗi khách
  (GIẢ ĐỊNH). Phân khúc "Không gửi" ở Bước 6 không tham gia.

Đầu vào:  data/processed/ranking.csv (Bước 7), data/processed/segments.csv (Bước 6)
Đầu ra:   data/processed/allocation.csv
"""
import argparse
import sys

import numpy as np
import pandas as pd
from scipy.optimize import Bounds, LinearConstraint, milp

from src.paths import DATA_PROCESSED

sys.stdout.reconfigure(encoding="utf-8")

B_MAC_DINH = 500_000_000  # đồng; VÍ DỤ để chạy thử, người dùng nhập ngân sách thật bằng --B


def phan_bo(chon: pd.DataFrame, B: float) -> np.ndarray:
    """Giải bài toán 0/1. chon: mỗi phân khúc một dòng (gói đã chọn). Trả về mảng x (0/1)."""
    gia_tri = (chon["C1_hieu_qua"] * chon["so_khach"]).to_numpy()
    chi_phi = (chon["C4_chi_phi"] * chon["so_khach"]).to_numpy()
    n = len(chon)
    kq = milp(c=-gia_tri,                                    # milp tìm min nên đổi dấu
              constraints=LinearConstraint(chi_phi[None, :], -np.inf, B),
              integrality=np.ones(n), bounds=Bounds(0, 1))
    if not kq.success:
        raise RuntimeError(f"milp không giải được: {kq.message}")
    return np.round(kq.x).astype(int)


def run(rank: pd.DataFrame, seg: pd.DataFrame, B: float) -> pd.DataFrame:
    """Bảng phân bổ: mọi phân khúc (kể cả 'Không gửi'), cột duoc_gui = 1 nếu được gửi."""
    chon = rank[rank["duoc_chon"]].sort_values("segment").reset_index(drop=True)
    x = phan_bo(chon, B)
    out = chon[["segment", "ma_goi", "ten_goi", "so_khach", "C1_hieu_qua", "C4_chi_phi", "phi", "hang_II"]].copy()
    out["tong_chi_phi"] = out["C4_chi_phi"] * out["so_khach"]
    out["luot_mua_tang_du_kien"] = out["C1_hieu_qua"] * out["so_khach"]
    out["hieu_qua_tren_1_trieu"] = out["luot_mua_tang_du_kien"] / out["tong_chi_phi"] * 1e6
    out["duoc_gui"] = x

    khong_gui = seg.loc[seg["trang_thai"] == "Không gửi", ["segment", "so_khach"]]
    if len(khong_gui):
        khong_gui = khong_gui.assign(ten_goi="Không gửi", duoc_gui=0)
        out = pd.concat([out, khong_gui], ignore_index=True).sort_values("segment")
    out["ngan_sach"] = B
    return out.reset_index(drop=True)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--B", type=float, default=B_MAC_DINH, help="ngân sách (đồng)")
    args = ap.parse_args()

    rank = pd.read_csv(DATA_PROCESSED / "ranking.csv")
    seg = pd.read_csv(DATA_PROCESSED / "segments.csv")
    out = run(rank, seg, args.B)
    out.to_csv(DATA_PROCESSED / "allocation.csv", index=False, encoding="utf-8-sig")

    gui = out[out["duoc_gui"] == 1]
    print(f"Ngân sách B = {args.B:,.0f}đ (chi phí gói là GIẢ ĐỊNH)")
    with pd.option_context("display.width", 200):
        print(out[["segment", "ten_goi", "so_khach", "tong_chi_phi", "luot_mua_tang_du_kien",
                   "hieu_qua_tren_1_trieu", "hang_II", "duoc_gui"]].round(2).to_string(index=False))
    print(f"\nGửi {len(gui)}/{len(out)} phân khúc, {gui['so_khach'].sum():,} khách")
    print(f"Đã dùng {gui['tong_chi_phi'].sum():,.0f}đ = {gui['tong_chi_phi'].sum() / args.B:.2%} ngân sách; "
          f"còn dư {args.B - gui['tong_chi_phi'].sum():,.0f}đ")
    print(f"Lượt mua tăng thêm dự kiến: {gui['luot_mua_tang_du_kien'].sum():,.1f}")
    print("Đã lưu data/processed/allocation.csv")


if __name__ == "__main__":
    main()
