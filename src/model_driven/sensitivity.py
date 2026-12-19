"""Bước 9 (tuần 3): phân tích độ nhạy theo ngân sách B, trọng số tiêu chí PROMETHEE và mô hình uplift.

Chạy từ gốc repo:  python -m src.model_driven.sensitivity

Kịch bản mặc định: model = C.MODEL (hiện là dr, DR-learner), trọng số 0.5/0.25/0.25, B = 50% tổng c_i của hộ uplift > 0.
Các kịch bản (mỗi lần đổi MỘT yếu tố, các yếu tố khác giữ mặc định):
  B = 10%, 25%, 50%, 75%, 100% tổng c_i của hộ uplift > 0 (theo mô hình mặc định)   -> chỉ giải lại LP
  trọng số (uplift, S, chi_phi) theo SENS_WEIGHTS trong src/config.py                -> chạy lại PROMETHEE + LP
  model = dr (DR-learner), cùng B (USD) như mặc định                                  -> Bước 6, 7, 8
alpha và kieu_sigma chỉ ảnh hưởng PROMETHEE III, không ảnh hưởng phi (PROMETHEE II) nên không đổi kết quả LP.
Không ghi đè file của kịch bản mặc định. Đầu ra (không có hộ):
  data/processed/sensitivity.csv          mỗi (kịch bản, hạng) một dòng
  data/processed/sensitivity_summary.csv  mỗi kịch bản một dòng
"""
import sys

import numpy as np
import pandas as pd

from src import config as C
from src.model_driven import allocate, alternatives, rank_households, rfm
from src.paths import DATA_HO, DATA_PROCESSED, tao_thu_muc


def _mot_kich_ban(ten: str, rank: pd.DataFrame, B: float, goc: set | None, model: str):
    out, _ = allocate.run(rank, B)
    gui = out[out["x"] > 0]
    tap = set(gui["household_key"])
    theo_hang = (out.assign(gui=out["x"] > 0).groupby("tier")
                 .agg(so_ho_gui=("gui", "sum"), chi_phi=("chi_phi", "sum"), uplift_ky_vong=("uplift_ky_vong", "sum"))
                 .reindex(range(5, 0, -1), fill_value=0).reset_index())
    theo_hang.insert(0, "kich_ban", ten)
    tom = dict(kich_ban=ten, model=model, ngan_sach=B, so_ho_gui=len(gui),
               **{f"gui_hang_{t}": int(n) for t, n in zip(theo_hang.tier, theo_hang.so_ho_gui)},
               chi_phi=out["chi_phi"].sum(), ty_le_ngan_sach_da_dung=out["chi_phi"].sum() / B,
               uplift_ky_vong=out["uplift_ky_vong"].sum(), tong_phi_x=float((out["phi"] * out["x"]).sum()),
               jaccard_voi_mac_dinh=(len(tap & goc) / len(tap | goc)) if goc is not None and (tap | goc) else 1.0,
               so_ho_khac_mac_dinh=len(tap ^ goc) if goc is not None else 0)
    return theo_hang, tom, tap


def duong_ngan_sach(rank: pd.DataFrame, cac_B, nguong: float = 0.0) -> pd.DataFrame:
    """Giải lại LP ở nhiều mức B (phi giữ nguyên). Mỗi mức một dòng: số hộ gửi, chi phí, uplift kỳ vọng, tổng phi.x."""
    rows = []
    for B in cac_B:
        out, _ = allocate.run(rank, float(B), nguong)
        rows.append(dict(ngan_sach=float(B), so_ho_gui=int((out["x"] > 0).sum()), chi_phi=out["chi_phi"].sum(),
                         uplift_ky_vong=out["uplift_ky_vong"].sum(), tong_phi_x=float((out["phi"] * out["x"]).sum())))
    return pd.DataFrame(rows)


def do_nhay_trong_so(alt: pd.DataFrame, w, top_n: int, B: float, delta: float = 0.1, ham_cfg=None,
                     nguong: float = 0.0) -> pd.DataFrame:
    """Tăng / giảm từng trọng số PROMETHEE một lượng delta (cắt về [0, 1]), chạy lại PROMETHEE + LP.
    Mỗi kịch bản một dòng: số hộ trong top N (theo phi) thay đổi so với gốc, Jaccard tập hộ được LP chọn."""
    w = list(map(float, w))
    rank0, _, _ = rank_households.run(alt, w, ham_cfg=ham_cfg)
    top0 = set(rank0.nsmallest(top_n, "hang_II")["household_key"])
    out0, _ = allocate.run(rank0, B, nguong)
    gui0 = set(out0.loc[out0.x > 0, "household_key"])
    rows = []
    for j, ten in enumerate(C.PROMETHEE_CRITERIA):
        for dau in (+1, -1):
            w2 = w.copy()
            w2[j] = float(np.clip(w2[j] + dau * delta, 0, 1))
            if w2 == w or sum(w2) <= 0:
                continue
            r, _, _ = rank_households.run(alt, w2, ham_cfg=ham_cfg)
            top = set(r.nsmallest(top_n, "hang_II")["household_key"])
            out, _ = allocate.run(r, B, nguong)
            gui = set(out.loc[out.x > 0, "household_key"])
            rows.append(dict(tieu_chi=ten, thay_doi=f"{dau * delta:+.2f}", trong_so=tuple(round(v, 3) for v in w2),
                             so_ho_top_n_thay_doi=len(top - top0), jaccard_lp=len(gui & gui0) / max(len(gui | gui0), 1),
                             so_ho_gui=len(gui), uplift_ky_vong=out["uplift_ky_vong"].sum()))
    return pd.DataFrame(rows)


def run():
    r = rfm.run()
    uplift = pd.read_csv(DATA_HO / "hh_uplift.csv")
    alt = alternatives.build(r["h"], uplift, C.MODEL)
    rank_goc, _, _ = rank_households.run(alt)
    B0 = allocate.ngan_sach_mac_dinh(alt)
    tw = sum(C.PROMETHEE_W)
    nhan_w_mac_dinh = [k for k, v in C.SENS_WEIGHTS.items() if np.allclose(np.array(v) / sum(v), np.array(C.PROMETHEE_W) / tw)]

    bang, tom = [], []
    th, t0, goc = _mot_kich_ban("MẶC ĐỊNH", rank_goc, B0, None, C.MODEL)
    goc_set = goc
    bang.append(th), tom.append({**t0, "jaccard_voi_mac_dinh": 1.0, "so_ho_khac_mac_dinh": 0})

    for ty_le in C.SENS_B_TY_LE:
        if np.isclose(ty_le, C.B_TY_LE):
            continue
        th, t, _ = _mot_kich_ban(f"B = {ty_le:.0%} tổng c_i", rank_goc, ty_le * B0 / C.B_TY_LE, goc_set, C.MODEL)
        bang.append(th), tom.append(t)

    for ten, w in C.SENS_WEIGHTS.items():
        if ten in nhan_w_mac_dinh:
            continue
        rank_w, _, _ = rank_households.run(alt, w=list(w))
        th, t, _ = _mot_kich_ban(f"trọng số {ten} {tuple(w)}", rank_w, B0, goc_set, C.MODEL)
        bang.append(th), tom.append(t)

    other = "dr" if C.MODEL == "x" else "x"
    alt_dr = alternatives.build(r["h"], uplift, other)
    rank_dr, _, _ = rank_households.run(alt_dr)
    th, t, _ = _mot_kich_ban(f"mô hình {other} (cùng B)", rank_dr, B0, goc_set, other)
    bang.append(th), tom.append(t)
    return pd.concat(bang, ignore_index=True), pd.DataFrame(tom)


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    tao_thu_muc()
    bang, tom = run()
    bang.round(4).to_csv(DATA_PROCESSED / "sensitivity.csv", index=False, encoding="utf-8-sig")
    tom.round(4).to_csv(DATA_PROCESSED / "sensitivity_summary.csv", index=False, encoding="utf-8-sig")
    with pd.option_context("display.width", 250, "display.max_columns", None):
        print(tom.drop(columns=["model"]).round(3).to_string(index=False))
    print("\nĐã lưu data/processed/sensitivity.csv, sensitivity_summary.csv")


if __name__ == "__main__":
    main()
