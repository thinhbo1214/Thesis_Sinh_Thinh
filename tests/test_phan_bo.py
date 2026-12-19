"""Kiểm tra Bước 6-8 tuần 3: PROMETHEE vector hóa, phương án = từng hộ, quy hoạch tuyến tính.

Chạy từ gốc repo:  python -m pytest tests -v
"""
import numpy as np
import pandas as pd
import pytest

from src import config as C
from src.model_driven import allocate, alternatives, rank_households
from src.model_driven import promethee as pm


# ---------------------------------------------------------------- PROMETHEE vector hóa = bản vòng lặp
@pytest.mark.parametrize("seed", [0, 1, 2])
def test_quan_he_vector_bang_vong_lap(seed):
    rng = np.random.default_rng(seed)
    X = rng.integers(0, 5, size=(25, 3)).astype(float)  # nhiều giá trị trùng -> có I, R
    kq = pm.chay_promethee(X, ["max", "max", "min"], [0.5, 0.25, 0.25],
                           [{"loai": "linear", "q": 0.5, "p": 2}, {"loai": "usual"}, {"loai": "v_shape", "p": 3}],
                           alpha=0.3)
    n = len(X)
    I_loop = pm.ma_tran_quan_he(lambda a, b: pm.quan_he_I(kq["phi_cong"], kq["phi_tru"], a, b), n)
    III_loop = pm.ma_tran_quan_he(lambda a, b: pm.quan_he_III(kq["can_duoi"], kq["can_tren"], a, b), n)
    assert (kq["quan_he_I"] == I_loop).all()
    assert (kq["quan_he_III"] == III_loop).all()
    assert set(np.unique(kq["quan_he_I"].astype(str))) >= {"", "P", "P-"}


# ---------------------------------------------------------------- quy hoạch tuyến tính
def test_lp_knapsack_phan_so():
    # phi/c: a 0.5, b 0.3, d 0.2 (d có uplift <= 0 nên bị loại)
    x = allocate.giai_lp(phi=[0.5, 0.3, -0.1, 0.4], c=[1, 1, 1, 2], uplift=[1, 1, 1, -1], B=1.5)
    np.testing.assert_allclose(x, [1, 0.5, 0, 0], atol=1e-9)


def test_lp_khong_chon_uplift_am_du_phi_cao():
    x = allocate.giai_lp(phi=[0.9, 0.1], c=[1, 1], uplift=[-0.5, 2], B=10)
    np.testing.assert_allclose(x, [0, 1])


def test_lp_khong_chon_phi_am_du_thua_ngan_sach():
    x = allocate.giai_lp(phi=[0.2, -0.2], c=[1, 1], uplift=[1, 1], B=10)
    np.testing.assert_allclose(x, [1, 0])


def test_lp_khong_vuot_ngan_sach():
    rng = np.random.default_rng(3)
    phi, c, up = rng.normal(size=200), rng.uniform(0.01, 0.4, 200), rng.normal(size=200)
    x = allocate.giai_lp(phi, c, up, B=5.0)
    assert c @ x <= 5.0 + 1e-7
    assert ((x > 1e-9) & (x < 1 - 1e-9)).sum() <= 1   # nhiều nhất một hộ x phân số
    assert (x[up <= 0] == 0).all()


def test_ngan_sach_mac_dinh():
    alt = pd.DataFrame({"uplift": [1, -1, 2], "chi_phi": [0.2, 0.5, 0.3]})
    assert allocate.ngan_sach_mac_dinh(alt) == pytest.approx(C.B_TY_LE * 0.5)


# ---------------------------------------------------------------- phương án = từng hộ
def _h():
    return pd.DataFrame({
        "household_key": [1, 2, 3, 4], "tier": [1, 1, 3, 5],
        "tier_name": ["Ngủ đông", "Ngủ đông", "Bạc", "Kim cương"],
        "R": [1, 1, 3, 5], "F": [1, 1, 3, 5], "M": [1, 1, 3, 5], "S": [5, 5, 15, 25], "monetary": [10, 20, 30, 40],
        "offer_value": [0.0, 0.0, 1.0, 2.0], "offer_if_persuadable": [0.5, 0.5, 1.0, 2.0],
        "p_redeem_cost": [0.04, 0.04, 0.07, 0.18],
    }).assign(expected_cost=lambda d: d.offer_if_persuadable * d.p_redeem_cost)


def test_goi_ngu_dong_theo_uplift():
    up = pd.DataFrame({"household_key": [1, 2, 3, 4], "uplift_x": [0.3, -0.2, 1.0, -1.0], "uplift_dr": 0.0})
    alt = alternatives.build(_h(), up, "x").set_index("household_key")
    assert alt.loc[1, "goi"] == 0.5 and alt.loc[2, "goi"] == 0.0     # Ngủ đông: P10 chỉ khi uplift > 0
    assert alt.loc[3, "goi"] == 1.0 and alt.loc[4, "goi"] == 2.0     # hạng khác: gói của hạng
    np.testing.assert_allclose(alt["chi_phi"], [0.02, 0.02, 0.07, 0.36])
    assert list(alt["du_dieu_kien"]) == [True, False, True, False]


def test_chi_giu_ho_trong_overlap():
    up = pd.DataFrame({"household_key": [1, 2, 3, 4], "uplift_x": [0.3, -0.2, 1.0, -1.0], "uplift_dr": 0.0,
                       "trong_overlap": [True, False, True, False]})
    assert list(alternatives.build(_h(), up, "x", chi_overlap=True)["household_key"]) == [1, 3]
    assert list(alternatives.build(_h(), up, "x", chi_overlap=False)["household_key"]) == [1, 2, 3, 4]
    assert len(alternatives.build(_h(), up.drop(columns="trong_overlap"), "x", chi_overlap=True)) == 4


def test_thieu_uplift_bao_loi():
    up = pd.DataFrame({"household_key": [1, 2, 3], "uplift_x": [0.1, 0.2, 0.3]})
    with pytest.raises(ValueError):
        alternatives.build(_h(), up, "x")


def test_nguong_theo_sigma():
    alt = pd.DataFrame({"uplift": [0.0, 2.0], "S": [5, 25], "chi_phi": [0.1, 0.1]})
    ham = rank_households.cau_hinh_ham(alt)
    assert ham[0] == {"loai": "linear", "q": pytest.approx(0.1), "p": pytest.approx(1.0)}  # sigma = 1
    assert ham[1] == {"loai": "linear", "q": 1.0, "p": 5.0}
    assert ham[2] == {"loai": "usual"}   # chi phí không đổi -> không phân biệt


def test_promethee_tung_ho_tong_phi_bang_0():
    up = pd.DataFrame({"household_key": [1, 2, 3, 4], "uplift_x": [0.3, -0.2, 1.0, -1.0], "uplift_dr": 0.0})
    alt = alternatives.build(_h(), up, "x")
    rank, ham, kq = rank_households.run(alt)
    assert abs(rank["phi"].sum()) < 1e-12 and len(rank) == 4
    phi = rank.set_index("household_key")["phi"]
    assert phi[1] > phi[2]   # hộ 1 trội hộ 2: uplift cao hơn, S và chi phí bằng nhau
