"""Phần dùng chung của giao diện: đọc dữ liệu, tham số (thanh bên), tính toán có cache.

Nguyên tắc: app KHÔNG viết lại thuật toán. Mọi phép tính RFM, hạng, gói, chi phí, PROMETHEE, quy hoạch tuyến tính
đều gọi hàm trong src/ (rfm.tinh_tu_bang_ho, alternatives.build, rank_households.run, allocate.run, ...).

Dữ liệu: data/processed/app/ (tạo bằng `python -m src.model_driven.app_data`); test đổi thư mục bằng biến môi trường
DSS_APP_DATA.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from src import config as C  # noqa: E402
from src.model_driven import allocate, alternatives, rank_households, rfm, sensitivity  # noqa: E402
from src.model_driven import promethee as pm  # noqa: E402
from src.paths import DATA_APP  # noqa: E402

LENH_TAO_DU_LIEU = (".venv\\Scripts\\python -m src.run_all\n"
                    "# hoặc, nếu các bước trước đã chạy rồi:\n"
                    ".venv\\Scripts\\python -m src.model_driven.app_data")
TEN_TIEU_CHI = {"uplift": "Uplift (USD/tuần)", "S": "Điểm RFM S", "chi_phi": "Chi phí kỳ vọng c_i (USD)"}
TEN_NGAN = {"uplift": "uplift", "S": "S", "chi_phi": "chi phí"}
HUONG = dict(zip(C.PROMETHEE_CRITERIA, C.PROMETHEE_HUONG))
THEO_SIGMA = {"uplift": True, "S": False, "chi_phi": True}  # ngưỡng hàm ưu tiên nhập theo bội số sigma hay số tuyệt đối
NGUONG_MAC_DINH = {True: {"q": 0.1, "p": 1.0, "s": 0.5}, False: {"q": 1.0, "p": 5.0, "s": 2.0}}
TEN_HAM = {"usual": "Usual (kiểu 1)", "u_shape": "U-shape (kiểu 2)", "v_shape": "V-shape (kiểu 3)",
           "level": "Level (kiểu 4)", "linear": "Linear (kiểu 5)", "gaussian": "Gaussian (kiểu 6)"}
MAU_HANG = {5: "#1f4e79", 4: "#2e86c1", 3: "#85c1e9", 2: "#f0b27a", 1: "#c0392b"}
TEN_HANG = {t: f"{t} {n}" for t, n in C.TIER_NAMES.items()}


# ----------------------------------------------------------------------------- dữ liệu
def thu_muc_du_lieu() -> str:
    return str(os.environ.get("DSS_APP_DATA", DATA_APP))


@st.cache_data(show_spinner=False)
def doc_du_lieu(thu_muc: str) -> dict:
    """Đọc một lần. File nào thiếu thì để None."""
    d = Path(thu_muc)
    out = dict(hh=None, face=None, weights=None, n_tiers=None, single=None, meta={})
    if (d / "households.parquet").exists():
        out["hh"] = pd.read_parquet(d / "households.parquet")
    if (d / "coupon_face_values.parquet").exists():
        out["face"] = pd.read_parquet(d / "coupon_face_values.parquet")["face_value"]
    for k, f in [("weights", "rfm_validation_weights.csv"), ("n_tiers", "rfm_validation_n_tiers.csv"),
                 ("single", "rfm_validation_single.csv")]:
        if (d / f).exists():
            out[k] = pd.read_csv(d / f)
    if (d / "meta.json").exists():
        out["meta"] = json.loads((d / "meta.json").read_text(encoding="utf-8"))
    return out


def du_lieu() -> dict:
    return doc_du_lieu(thu_muc_du_lieu())


def chua_co(phan: str, lenh: str = LENH_TAO_DU_LIEU) -> None:
    st.warning(f"**Chưa có dữ liệu:** {phan}. Chạy lệnh sau ở gốc repo rồi tải lại trang:")
    st.code(lenh, language="bat")
    st.stop()


def co_uplift(d: dict) -> bool:
    return d["hh"] is not None and d["hh"][C.UPLIFT_COL[C.MODEL]].notna().all()


def can_du_lieu_ho(d: dict) -> None:
    if d["hh"] is None or d["face"] is None:
        chua_co("households.parquet / coupon_face_values.parquet trong data/processed/app/")


def can_uplift(d: dict) -> None:
    can_du_lieu_ho(d)
    if not co_uplift(d):
        chua_co("uplift từng hộ của phần A (data/processed/ho/hh_uplift.csv)",
                ".venv\\Scripts\\python -m src.data_driven.features\n.venv\\Scripts\\python -m src.data_driven.run\n"
                ".venv\\Scripts\\python -m src.model_driven.app_data")


# ----------------------------------------------------------------------------- tham số
def _ham_mac_dinh() -> dict:
    out = {}
    for c, h in zip(C.PROMETHEE_CRITERIA, C.PROMETHEE_HAM):
        out[f"ham_loai_{c}"] = h["loai"]
        for t in ("q", "p", "s"):
            v = h.get(t, NGUONG_MAC_DINH[THEO_SIGMA[c]][t])
            out[f"ham_{t}_{c}"] = float(v[:-4]) if isinstance(v, str) and v.endswith("_std") else float(v)
    return out


def mac_dinh(d: dict) -> dict:
    """Giá trị mặc định của mọi tham số (lấy từ src/config.py); B mặc định tính từ dữ liệu."""
    v = {f"w_{c}": float(w) for c, w in zip(C.PROMETHEE_CRITERIA, C.PROMETHEE_W)}
    v.update(rfm_R=C.WEIGHTS[0], rfm_F=C.WEIGHTS[1], rfm_M=C.WEIGHTS[2], nguong=0.0, model=C.MODEL)
    v.update(_ham_mac_dinh())
    v["B"] = 0.0
    if d["hh"] is not None and d["face"] is not None and co_uplift(d):
        try:
            alt = _phuong_an(thu_muc_du_lieu(), tuple(C.WEIGHTS), C.MODEL, 0.0)
            v["B"] = round(allocate.ngan_sach_mac_dinh(alt), 2)
        except ValueError:
            pass
    return v


def khoi_tao() -> dict:
    """Gọi đầu mỗi trang: đặt tham số mặc định nếu chưa có. Trả về dữ liệu."""
    d = du_lieu()
    for k, v in mac_dinh(d).items():
        st.session_state.setdefault(k, v)
    return d


def khoi_phuc_mac_dinh() -> None:
    for k, v in mac_dinh(du_lieu()).items():
        st.session_state[k] = v


def ham_cfg() -> list[dict]:
    """Cấu hình hàm ưu tiên theo dạng C.PROMETHEE_HAM (ngưỡng 'x_std' hoặc số), chỉ các tham số hàm đó cần."""
    out = []
    for c in C.PROMETHEE_CRITERIA:
        loai = st.session_state[f"ham_loai_{c}"]
        h = {"loai": loai}
        for t in pm.THAM_SO[loai]:
            v = float(st.session_state[f"ham_{t}_{c}"])
            h[t] = f"{v}_std" if THEO_SIGMA[c] else v
        out.append(h)
    return out


def tham_so() -> dict:
    s = st.session_state
    return dict(
        w_prom=tuple(float(s[f"w_{c}"]) for c in C.PROMETHEE_CRITERIA),
        w_rfm=(int(s.rfm_R), int(s.rfm_F), int(s.rfm_M)),
        model=s.model, nguong=float(s.nguong), B=float(s.B), ham=json.dumps(ham_cfg()),
    )


def trong_so_chuan_hoa(w) -> np.ndarray | None:
    w = np.asarray(w, dtype=float)
    return w / w.sum() if w.sum() > 0 else None


# ----------------------------------------------------------------------------- tính toán (cache)
@st.cache_data(show_spinner=False, max_entries=16)
def _rfm(thu_muc: str, w_rfm: tuple):
    d = doc_du_lieu(thu_muc)
    return rfm.tinh_tu_bang_ho(d["hh"], d["face"], w_rfm)


@st.cache_data(show_spinner=False, max_entries=16)
def _phuong_an(thu_muc: str, w_rfm: tuple, model: str, nguong: float) -> pd.DataFrame:
    h, _, _ = _rfm(thu_muc, w_rfm)
    hh = doc_du_lieu(thu_muc)["hh"]
    cot = [c for c in ("household_key", "uplift_x", "uplift_dr", "trong_overlap") if c in hh.columns]
    return alternatives.build(h, hh[cot], model, nguong)


@st.cache_data(show_spinner=False, max_entries=16)
def _xep_hang(thu_muc: str, w_rfm: tuple, model: str, nguong: float, w_prom: tuple, ham: str):
    alt = _phuong_an(thu_muc, w_rfm, model, nguong)
    rank, ham_so, kq = rank_households.run(alt, list(w_prom), ham_cfg=json.loads(ham))
    return rank, ham_so, kq["w"]  # không giữ kq (các ma trận n x n) trong cache


@st.cache_data(show_spinner=False, max_entries=32)
def _phan_bo(thu_muc: str, w_rfm: tuple, model: str, nguong: float, w_prom: tuple, ham: str, B: float):
    rank, _, _ = _xep_hang(thu_muc, w_rfm, model, nguong, w_prom, ham)
    out, B = allocate.run(rank, B, nguong)
    return out, allocate.tom_tat(out)


def ket_qua(can_phan_bo: bool = True) -> dict:
    """Kết quả theo tham số hiện tại. Lỗi tham số (trọng số = 0, ngưỡng sai...) -> báo lỗi và dừng trang."""
    d = du_lieu()
    p = tham_so()
    tm = thu_muc_du_lieu()
    r = dict(d=d, p=p)
    try:
        r["h"], r["ts"], r["levels"] = _rfm(tm, p["w_rfm"])
        if not co_uplift(d):
            return r
        if trong_so_chuan_hoa(p["w_prom"]) is None:
            st.error("Tổng trọng số PROMETHEE phải lớn hơn 0. Tăng ít nhất một trọng số ở thanh bên.")
            st.stop()
        r["alt"] = _phuong_an(tm, p["w_rfm"], p["model"], p["nguong"])
        r["rank"], r["ham"], r["w"] = _xep_hang(tm, p["w_rfm"], p["model"], p["nguong"], p["w_prom"], p["ham"])
        if can_phan_bo:
            r["out"], r["tt"] = _phan_bo(tm, p["w_rfm"], p["model"], p["nguong"], p["w_prom"], p["ham"], p["B"])
        r["tong_chi_phi_du"] = float(r["alt"].loc[r["alt"]["uplift"] > p["nguong"], "chi_phi"].sum())
    except ValueError as e:
        st.error(f"Tham số không hợp lệ: {e}")
        st.stop()
    return r


@st.cache_data(show_spinner=False, max_entries=8)
def duong_ngan_sach(thu_muc, w_rfm, model, nguong, w_prom, ham, cac_B: tuple) -> pd.DataFrame:
    rank, _, _ = _xep_hang(thu_muc, w_rfm, model, nguong, w_prom, ham)
    return sensitivity.duong_ngan_sach(rank, cac_B, nguong)


@st.cache_data(show_spinner=False, max_entries=8)
def do_nhay_trong_so(thu_muc, w_rfm, model, nguong, w_prom, ham, top_n: int, B: float) -> pd.DataFrame:
    alt = _phuong_an(thu_muc, w_rfm, model, nguong)
    return sensitivity.do_nhay_trong_so(alt, w_prom, top_n, B, 0.1, json.loads(ham), nguong)


@st.cache_data(show_spinner=False, max_entries=16)
def so_sanh_cach_chon(thu_muc, w_rfm, model, nguong, w_prom, ham, B: float) -> pd.DataFrame:
    """LP so với 2 cách đơn giản cùng ngân sách: (a) theo hạng RFM từ cao xuống, (b) theo uplift từ cao xuống."""
    out, _ = _phan_bo(thu_muc, w_rfm, model, nguong, w_prom, ham, B)
    rank, _, _ = _xep_hang(thu_muc, w_rfm, model, nguong, w_prom, ham)
    a = allocate.chon_tham_lam(rank, ["tier", "S", "monetary"], B, chi_du_dieu_kien=False)
    b = allocate.chon_tham_lam(rank, ["uplift"], B, chi_du_dieu_kien=True, nguong=nguong)
    rows = []
    for ten, df, x in [("Quy hoạch tuyến tính (max Σφx)", out, out["x"]),
                       ("(a) Theo hạng RFM từ cao xuống", a, a["x"]), ("(b) Theo uplift từ cao xuống", b, b["x"])]:
        rows.append(dict(cach=ten, so_ho_gui=float(x.sum()), chi_phi=float((df["c_i" if "c_i" in df else "chi_phi"] * x).sum()),
                         uplift_ky_vong=float((df["uplift"] * x).sum()), tong_phi=float((df["phi"] * x).sum()),
                         so_ho_uplift_am=int(((df["uplift"] <= nguong) & (x > 0)).sum())))
    return pd.DataFrame(rows)


# ----------------------------------------------------------------------------- thanh bên
def thanh_ben() -> None:
    """Vẽ thanh bên (chỉ gọi ở file chính app/streamlit_app.py)."""
    d = khoi_tao()
    sb = st.sidebar
    sb.button("↺ Khôi phục mặc định", on_click=khoi_phuc_mac_dinh, width="stretch")

    sb.subheader("Trọng số PROMETHEE")
    for c in C.PROMETHEE_CRITERIA:
        sb.slider(f"{TEN_TIEU_CHI[c]} ({HUONG[c]})", 0.0, 1.0, step=0.05, key=f"w_{c}")
    w = trong_so_chuan_hoa([st.session_state[f"w_{c}"] for c in C.PROMETHEE_CRITERIA])
    if w is None:
        sb.error("Tổng trọng số = 0: tăng ít nhất một trọng số.")
    else:
        sb.caption("Sau chuẩn hóa (tổng = 1): " + " · ".join(
            f"{TEN_NGAN[c]} {v:.3f}" for c, v in zip(C.PROMETHEE_CRITERIA, w)))

    sb.subheader("Ngân sách và ngưỡng")
    sb.number_input("Ngân sách B (USD)", min_value=0.0, step=5.0, format="%.2f", key="B")
    o_B = sb.empty()
    sb.number_input("Ngưỡng uplift tối thiểu (USD/tuần)", step=0.1, format="%.2f", key="nguong",
                    help="Hộ chỉ được xét gửi khi uplift > ngưỡng. Mặc định 0.")

    sb.subheader("Trọng số RFM (R : F : M)")
    cols = sb.columns(3)
    for col, k in zip(cols, ("rfm_R", "rfm_F", "rfm_M")):
        col.selectbox(k[-1], [1, 2, 3], key=k)
    sb.caption("Phương pháp đã chốt là **1:1:3**; đổi để xem độ nhạy. Đổi trọng số RFM thì hạng, gói, chi phí, "
               "PROMETHEE và phân bổ tính lại; uplift giữ nguyên (không huấn luyện lại).")

    sb.subheader("Mô hình uplift")
    sb.radio("Mô hình", list(C.UPLIFT_COL), key="model", horizontal=True,
             format_func=lambda m: C.MODEL_TEN[m] + (" (mặc định)" if m == C.MODEL else ""), label_visibility="collapsed")

    with sb.expander("Nâng cao: hàm ưu tiên PROMETHEE"):
        st.caption("Ngưỡng của uplift và chi phí nhập theo **bội số σ** (độ lệch chuẩn của tiêu chí trên mọi hộ); "
                   "ngưỡng của S nhập theo **điểm**. q: ngưỡng bàng quan, p: ngưỡng ưu tiên hẳn, s: tham số Gauss.")
        for c in C.PROMETHEE_CRITERIA:
            st.markdown(f"**{TEN_TIEU_CHI[c]}**")
            loai = st.selectbox("Loại hàm", list(pm.THAM_SO), key=f"ham_loai_{c}", format_func=TEN_HAM.get)
            don_vi = "× σ" if THEO_SIGMA[c] else "điểm"
            for t in pm.THAM_SO[loai]:
                st.number_input(f"{t} ({don_vi})", min_value=0.0, step=0.05 if THEO_SIGMA[c] else 0.5,
                                format="%.2f", key=f"ham_{t}_{c}")

    # chú thích ngân sách: cần kết quả hiện tại
    if co_uplift(d) and w is not None:
        try:
            alt = _phuong_an(thu_muc_du_lieu(), tham_so()["w_rfm"], st.session_state.model, float(st.session_state.nguong))
            tong = float(alt.loc[alt["uplift"] > float(st.session_state.nguong), "chi_phi"].sum())
            o_B.caption(f"B = **{st.session_state.B / tong:.1%}** chi phí nếu gửi mọi hộ có uplift > ngưỡng "
                        f"({tong:,.2f} USD)." if tong > 0 else "Không có hộ nào có uplift > ngưỡng.")
        except ValueError:
            pass


# ----------------------------------------------------------------------------- tiện ích hiển thị
def bang_hang(df: pd.DataFrame, cot_hang: str = "tier") -> pd.DataFrame:
    df = df.copy()
    df[cot_hang] = df[cot_hang].map(TEN_HANG)
    return df


def tieu_de(ten: str, mo_ta: str) -> None:
    st.title(ten)
    st.caption(mo_ta)
