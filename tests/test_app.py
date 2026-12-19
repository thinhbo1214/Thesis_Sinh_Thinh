"""Test giao diện Streamlit (app/) bằng streamlit.testing.v1.AppTest, trên ~200 hộ GIẢ tạo trong fixture.

Không đọc dữ liệu thật: thư mục dữ liệu của app được đổi sang tmp_path qua biến môi trường DSS_APP_DATA.
Chạy:  .venv\\Scripts\\python -m pytest tests/test_app.py -v
"""
from __future__ import annotations

import re
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

st = pytest.importorskip("streamlit")
from streamlit.testing.v1 import AppTest  # noqa: E402

from src import config as C  # noqa: E402
from src.model_driven import allocate, alternatives, rfm  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
APP = str(ROOT / "app" / "streamlit_app.py")
TRANG = ["trang/1_tong_quan.py", "trang/2_phan_khuc_rfm.py", "trang/3_muc_uu_dai.py", "trang/4_promethee.py",
         "trang/5_phan_bo.py", "trang/6_do_nhay.py", "trang/7_kiem_chung_rfm.py"]
N_HO = 200


# ----------------------------------------------------------------------------- dữ liệu giả
def ho_gia(n: int = N_HO, seed: int = 0, co_uplift: bool = True) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    monetary = np.round(rng.lognormal(7, 1, n), 2)
    p = 0.02 + 0.3 * pd.Series(monetary).rank(pct=True).to_numpy()  # chi tiêu cao -> phản hồi nhiều hơn
    sent = rng.integers(1, 7, n)
    hh = pd.DataFrame({
        "household_key": np.arange(1, n + 1),
        "recency_days": rng.integers(0, 400, n),
        "frequency": rng.integers(1, 300, n),
        "monetary": monetary,
        "pairs_sent": sent,
        "pairs_responded": rng.binomial(sent, p),
    })
    up = rng.normal(0.3, 2.0, n) if co_uplift else np.full(n, np.nan)
    hh["uplift_x"] = up
    hh["uplift_dr"] = up + rng.normal(0, 1.0, n) if co_uplift else np.nan
    hh["uplift"] = hh["uplift_x"]
    return hh


def ghi_du_lieu(thu_muc: Path, co_uplift: bool = True) -> None:
    rng = np.random.default_rng(1)
    thu_muc.mkdir(parents=True, exist_ok=True)
    ho_gia(co_uplift=co_uplift).to_parquet(thu_muc / "households.parquet", index=False)
    pd.DataFrame({"face_value": rng.choice([0.25, 0.5, 0.75, 1.0, 1.5, 2.0, 3.0], 300)}).to_parquet(
        thu_muc / "coupon_face_values.parquet", index=False)
    w = [f"{r}:{f}:{m}" for r in (1, 2, 3) for f in (1, 2, 3) for m in (1, 2, 3)][:25]
    sc = rng.uniform(0.6, 0.7, len(w))
    pd.DataFrame({"weights": w, "auc_response": sc, "auc_active": sc, "spearman_spend": sc, "score": sc,
                  "rank": pd.Series(-sc).rank().astype(int)}).to_csv(thu_muc / "rfm_validation_weights.csv", index=False)
    pd.DataFrame([{"cut": c, "n_tiers": k, "response_inversions": int(k > 6), "spend_inversions": 0,
                   "response_by_tier": "1% / 2%"} for c in (100, 200, 300) for k in range(3, 11)]).to_csv(
        thu_muc / "rfm_validation_n_tiers.csv", index=False)
    pd.DataFrame([{"cut": c, "variable": v, "auc_response": 0.6, "auc_active": 0.6, "spearman_spend": 0.5}
                  for c in (100, 200, 300) for v in "RFM"]).to_csv(thu_muc / "rfm_validation_single.csv", index=False)


@pytest.fixture
def du_lieu(tmp_path, monkeypatch) -> Path:
    d = tmp_path / "app"
    ghi_du_lieu(d)
    monkeypatch.setenv("DSS_APP_DATA", str(d))
    st.cache_data.clear()
    yield d
    st.cache_data.clear()


def chay(trang: str | None = None) -> AppTest:
    at = AppTest.from_file(APP, default_timeout=120)
    at.run()
    if trang:
        at.switch_page(trang).run()
    return at


def khong_loi(at: AppTest) -> None:
    assert not at.exception, [e.message for e in at.exception]
    assert not at.error, [e.value for e in at.error]


def bang_ho_duoc_chon(at: AppTest) -> pd.DataFrame:
    """Bảng 'Danh sách hộ được chọn' ở trang Phân bổ (bảng cuối trang)."""
    return at.dataframe[-1].value


# ----------------------------------------------------------------------------- mọi trang chạy được
@pytest.mark.parametrize("trang", TRANG)
def test_moi_trang_chay_khong_loi(du_lieu, trang):
    at = chay(trang)
    khong_loi(at)
    assert at.title, "trang phải có tiêu đề"
    assert not at.warning, [w.value for w in at.warning]  # có đủ dữ liệu thì không báo "chưa có dữ liệu"
    assert len(at.sidebar.children) > 0, "thanh bên phải hiện ở mọi trang"


@pytest.mark.parametrize("trang", TRANG)
def test_thieu_du_lieu_bao_chua_co(tmp_path, monkeypatch, trang):
    monkeypatch.setenv("DSS_APP_DATA", str(tmp_path / "trong"))
    st.cache_data.clear()
    at = chay(trang)
    assert not at.exception, [e.message for e in at.exception]
    assert any("Chưa có dữ liệu" in w.value for w in at.warning)
    assert at.code, "phải hiện lệnh tạo dữ liệu"


@pytest.mark.parametrize("trang", TRANG)
def test_chua_co_uplift(tmp_path, monkeypatch, trang):
    d = tmp_path / "app"
    ghi_du_lieu(d, co_uplift=False)
    monkeypatch.setenv("DSS_APP_DATA", str(d))
    st.cache_data.clear()
    at = chay(trang)
    assert not at.exception, [e.message for e in at.exception]
    if trang in ("trang/4_promethee.py", "trang/5_phan_bo.py", "trang/6_do_nhay.py"):
        assert any("uplift" in w.value for w in at.warning)


# ----------------------------------------------------------------------------- trọng số PROMETHEE
def test_doi_trong_so_thi_xep_hang_doi(du_lieu):
    at = chay("trang/4_promethee.py")
    truoc = at.dataframe[1].value["household_key"].tolist()
    at.slider(key="w_uplift").set_value(0.0).run()
    at.slider(key="w_S").set_value(1.0).run()
    at.slider(key="w_chi_phi").set_value(0.0).run()
    khong_loi(at)
    sau = at.dataframe[1].value["household_key"].tolist()
    assert truoc != sau


def test_trong_so_chuan_hoa_tong_bang_1(du_lieu):
    from app import common as cm
    at = chay()
    for w in [(0.5, 0.25, 0.25), (1.0, 1.0, 1.0), (0.05, 0.0, 0.9)]:
        for k, v in zip(("w_uplift", "w_S", "w_chi_phi"), w):
            at.slider(key=k).set_value(v)
        at.run()
        khong_loi(at)
        cap = [c.value for c in at.sidebar.caption if "chuẩn hóa" in c.value][0]
        so = [float(x) for x in re.findall(r"\d+\.\d{3}", cap)]
        assert len(so) == 3 and abs(sum(so) - 1) < 2e-3
        assert np.allclose(so, np.array(w) / sum(w), atol=5e-4)
        assert cm.trong_so_chuan_hoa(w).sum() == pytest.approx(1.0)
    assert cm.trong_so_chuan_hoa([0, 0, 0]) is None


def test_trong_so_bang_0_bao_loi(du_lieu):
    at = chay("trang/4_promethee.py")
    for k in ("w_uplift", "w_S", "w_chi_phi"):
        at.slider(key=k).set_value(0.0)
    at.run()
    assert not at.exception
    assert at.error  # báo lỗi, không văng


# ----------------------------------------------------------------------------- ngân sách
def test_B_bang_0_khong_chon_ho_nao(du_lieu):
    at = chay("trang/5_phan_bo.py")
    at.number_input(key="B").set_value(0.0).run()
    khong_loi(at)
    assert len(bang_ho_duoc_chon(at)) == 0
    assert at.metric[0].value.startswith("0 ")


@pytest.mark.parametrize("nguong", [0.0, 0.5])
def test_B_rat_lon_chon_moi_ho_du_dieu_kien_co_phi_duong(du_lieu, nguong):
    """B rất lớn: LP chọn ĐÚNG các hộ có uplift > ngưỡng và φ > 0 (x = 1); hộ φ ≤ 0 không bao giờ được chọn
    (hàm mục tiêu max Σφx, xem notes/tuan-3/bao-cao-giao-dien.md, quyết định về test này)."""
    from app import common as cm
    at = chay("trang/5_phan_bo.py")
    at.number_input(key="nguong").set_value(nguong).run()
    at.number_input(key="B").set_value(1e6).run()
    khong_loi(at)
    chon = bang_ho_duoc_chon(at)
    rank, _, _ = cm._xep_hang(str(du_lieu), (1, 1, 3), C.MODEL, float(nguong), (0.5, 0.25, 0.25),
                              _ham_json_mac_dinh(at))
    ky_vong = set(rank.loc[(rank["uplift"] > nguong) & (rank["phi"] > 0), "household_key"])
    assert set(chon["household_key"]) == ky_vong
    assert np.allclose(chon["x"], 1.0)
    du = set(rank.loc[rank["uplift"] > nguong, "household_key"])
    assert set(chon["household_key"]) <= du


def _ham_json_mac_dinh(at: AppTest) -> str:
    import json

    from app import common as cm
    cfg = []
    for c in cm.C.PROMETHEE_CRITERIA:
        loai = at.session_state[f"ham_loai_{c}"]
        h = {"loai": loai}
        for t in cm.pm.THAM_SO[loai]:
            v = float(at.session_state[f"ham_{t}_{c}"])
            h[t] = f"{v}_std" if cm.THEO_SIGMA[c] else v
        cfg.append(h)
    return json.dumps(cfg)


@pytest.mark.parametrize("B", [0.5, 3.0, 10.0, 40.0])
def test_tong_chi_phi_khong_vuot_B(du_lieu, B):
    at = chay("trang/5_phan_bo.py")
    at.number_input(key="B").set_value(B).run()
    khong_loi(at)
    chon = bang_ho_duoc_chon(at)
    assert (chon["x"] * chon["Chi phí kỳ vọng (USD)"]).sum() <= B + 1e-3
    assert float(at.metric[1].value.replace(",", "")) <= B + 1e-2
    # cả 2 cách đơn giản để so sánh cũng không vượt B
    so_sanh = [d.value for d in at.dataframe if "Cách chọn" in d.value.columns][0]
    assert len(so_sanh) == 3
    assert (so_sanh["Chi phí (USD)"] <= B + 1e-6).all()


def test_khoi_phuc_mac_dinh(du_lieu):
    at = chay()
    B0 = at.session_state["B"]
    at.slider(key="w_uplift").set_value(0.9).run()
    at.number_input(key="B").set_value(1.0).run()
    at.button[0].click().run()
    khong_loi(at)
    assert at.session_state["w_uplift"] == 0.5 and at.session_state["B"] == B0


def test_B_mac_dinh_la_50_phan_tram(du_lieu):
    at = chay()
    cap = [c.value for c in at.sidebar.caption if "chi phí nếu gửi" in c.value][0]
    assert "50.0%" in cap


# ----------------------------------------------------------------------------- hàm src dùng cho app
def test_tinh_tu_bang_ho_du_cot():
    hh = ho_gia()
    face = pd.Series([0.5] * 10 + [1.0] * 80 + [2.0] * 10)
    h, ts, levels = rfm.tinh_tu_bang_ho(hh, face)
    assert len(h) == N_HO and set(h["tier"]) <= {1, 2, 3, 4, 5}
    assert (h["expected_cost"] >= 0).all() and "uplift" not in h.columns
    assert levels["mid"] == 1.0
    assert ts["households"].sum() == N_HO
    # đổi trọng số RFM thì hạng đổi
    h2, _, _ = rfm.tinh_tu_bang_ho(hh, face, (3, 2, 1))
    assert not h2.set_index("household_key")["tier"].equals(h.set_index("household_key")["tier"])


def test_nguong_uplift_loai_ho():
    hh = ho_gia()
    h, _, _ = rfm.tinh_tu_bang_ho(hh, pd.Series([0.5, 1.0, 2.0] * 10))
    a0 = alternatives.build(h, hh[["household_key", "uplift_x", "uplift_dr"]], "x", 0.0)
    a1 = alternatives.build(h, hh[["household_key", "uplift_x", "uplift_dr"]], "x", 1.0)
    assert a1["du_dieu_kien"].sum() < a0["du_dieu_kien"].sum()
    assert (a1.loc[a1["du_dieu_kien"], "uplift"] > 1.0).all()


def test_chon_tham_lam():
    df = pd.DataFrame({"household_key": [1, 2, 3, 4], "uplift": [3.0, -1.0, 2.0, 1.0],
                       "chi_phi": [2.0, 1.0, 5.0, 1.0], "tier": [5, 5, 4, 3]})
    b = allocate.chon_tham_lam(df, ["uplift"], 4.0, chi_du_dieu_kien=True)
    assert b.loc[b["x"] > 0, "household_key"].tolist() == [1, 4]  # hộ 3 (5 USD) không vừa thì bỏ qua
    a = allocate.chon_tham_lam(df, ["tier"], 3.0)
    assert a.loc[a["x"] > 0, "household_key"].tolist() == [1, 2]  # (a) lấy cả hộ uplift âm
    assert (a["chi_phi"] * a["x"]).sum() <= 3.0
    assert allocate.chon_tham_lam(df, ["uplift"], 0.0)["x"].sum() == 0
