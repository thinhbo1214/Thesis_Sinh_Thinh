"""Kiểm tra RFM (src/model_driven/rfm.py) và loader Dunnhumby bằng dữ liệu giả, tính tay được.

Chạy từ gốc repo:  python -m pytest tests -v
"""
import numpy as np
import pandas as pd
import pytest

from src import config as C
from src import dunnhumby as dh
from src.model_driven import rfm

LEVELS = {"low": 0.5, "mid": 1.0, "high": 2.0}


# ---------------------------------------------------------------- chấm điểm ngũ phân vị
def test_gia_tri_bang_nhau_cung_diem():
    # 10 hộ: 6 hộ cùng F = 1 -> cùng điểm dù vượt quá 20% (Miglautsch: "bracket creep")
    x = pd.Series([1, 1, 1, 1, 1, 1, 2, 3, 4, 5])
    s = rfm.quintile_score(x)
    assert len(set(s[:6])) == 1
    assert list(s) == sorted(s)  # không giảm theo x


def test_diem_bang_nhau_moi_vi_tri():
    rng = np.random.default_rng(0)
    x = pd.Series(rng.integers(0, 8, 500))
    s = rfm.quintile_score(x)
    for v in x.unique():
        assert len(set(s[x.to_numpy() == v])) == 1
    assert s.min() >= 1 and s.max() <= 5


def test_ngu_phan_vi_deu():
    x = pd.Series(np.arange(1, 101))
    s = rfm.quintile_score(x)
    assert list(np.bincount(s)[1:]) == [20, 20, 20, 20, 20]


def test_R_dao_chieu():
    rec = pd.Series(np.arange(1, 101))         # số ngày từ lần mua cuối
    s = rfm.quintile_score(rec, higher_is_better=False)
    assert s[0] == 5 and s[-1] == 1           # mua gần nhất -> điểm 5
    np.testing.assert_array_equal(s, 6 - rfm.quintile_score(rec))


def test_compute_rfm_tinh_tay():
    tx = pd.DataFrame({
        "household_key": [1, 1, 1, 2, 2, 3],
        "BASKET_ID":     [10, 10, 11, 20, 21, 30],
        "DAY":           [5, 5, 8, 2, 3, 9],
        "SALES_VALUE":   [1.0, 2.0, 3.0, 4.0, 5.0, 100.0],
    })
    h = rfm.compute_rfm(tx, ref=10).set_index("household_key")
    assert h.loc[1, "recency_days"] == 2 and h.loc[1, "frequency"] == 2 and h.loc[1, "monetary"] == 6
    assert h.loc[2, "recency_days"] == 7 and h.loc[2, "frequency"] == 2 and h.loc[2, "monetary"] == 9
    assert h.loc[3, "recency_days"] == 1 and h.loc[3, "frequency"] == 1
    # chỉ dùng DAY < ref
    h2 = rfm.compute_rfm(tx, ref=9).set_index("household_key")
    assert 3 not in h2.index and h2.loc[1, "monetary"] == 6


# ---------------------------------------------------------------- S và hạng
def test_hang_bien():
    assert rfm.tier_from_score([25])[0] == 5   # (5,5,5)
    assert rfm.tier_from_score([5])[0] == 1    # (1,1,1)
    h = pd.DataFrame({"R": [5, 1], "F": [5, 1], "M": [5, 1]})
    out = rfm.assign_tier(h)
    assert list(out["S"]) == [25, 5] and list(out["tier"]) == [5, 1]
    for s_duoi, s_tren, hang in [(7, 8, 1), (12, 13, 2), (17, 18, 3), (22, 23, 4)]:
        a, b = rfm.tier_from_score([s_duoi, s_tren])
        assert (a, b) == (hang, hang + 1), (s_duoi, s_tren)


def test_bang_hang_day_du():
    S = np.arange(5, 26)
    t = rfm.tier_from_score(S)
    ky_vong = {5: range(23, 26), 4: range(18, 23), 3: range(13, 18), 2: range(8, 13), 1: range(5, 8)}
    for hang, khoang in ky_vong.items():
        assert set(S[t == hang]) == set(khoang)


def test_khong_co_x5_voi_113():
    assert C.WEIGHTS == (1, 1, 3) and sum(C.WEIGHTS) == 5
    S = np.array([r + f + 3 * m for r in range(1, 6) for f in range(1, 6) for m in range(1, 6)])
    phan_le = S / 5 - np.floor(S / 5)
    assert not np.any(np.isclose(phan_le, 0.5))


# ---------------------------------------------------------------- mức ưu đãi và phân bổ gói
def test_offer_levels_nearest():
    face = pd.Series([0.5] * 15 + [1.0] * 65 + [1.5] * 10 + [2.0] * 5 + [5.0] * 5)
    lv = rfm.offer_levels(face)
    assert lv == {"low": 0.5, "mid": 1.0, "high": 2.0}
    assert set(lv.values()) <= set(face)  # luôn là mệnh giá có thật


@pytest.mark.parametrize("v, ky_vong", [
    (0.24, 0.0),   # < P10/2 = 0.25 -> không gửi
    (0.25, 0.5),   # đúng P10/2 -> P10
    (0.6, 0.5),
    (0.70, 0.5),   # log: |ln .7 - ln .5| = .336 < |ln .7 - ln 1| = .357
    (0.72, 1.0),   # |ln .72 - ln .5| = .365 > .329
    (1.40, 1.0),   # ln 1.4 = .336 < ln(2/1.4) = .357
    (1.42, 2.0),
    (3.7, 2.0),    # > P95 -> trần P95
    (100, 2.0),
])
def test_lam_tron_log(v, ky_vong):
    assert rfm.snap_offer(v, LEVELS) == ky_vong


def test_map_offers_neo_hang_3():
    med = pd.Series({1: 350.0, 2: 1080.0, 3: 2120.0, 4: 3920.0, 5: 7900.0})
    target, offer = rfm.map_offers(med, LEVELS)
    assert target.loc[3] == pytest.approx(1.0)
    assert offer.to_dict() == {1: 0.0, 2: 0.5, 3: 1.0, 4: 2.0, 5: 2.0}


def test_muon_ty_le_hang_tren():
    p = pd.Series({1: 0.0, 2: 0.04, 3: 0.07, 4: 0.10, 5: 0.18})
    n = pd.Series({1: 22, 2: 285, 3: 1240, 4: 2842, 5: 2819})
    pc = rfm.p_redeem_cost(p, n)
    assert pc.loc[1] == 0.04 and pc.loc[2] == 0.04 and pc.loc[5] == 0.18
    # hai hạng liên tiếp ít cặp -> cùng mượn hạng gần nhất phía trên có đủ cặp
    n2 = pd.Series({1: 10, 2: 30, 3: 1240, 4: 2842, 5: 2819})
    pc2 = rfm.p_redeem_cost(p, n2)
    assert pc2.loc[1] == 0.07 and pc2.loc[2] == 0.07


def test_ngu_dong_nhan_P10_khi_uplift_duong():
    offer = pd.Series({1: 0.0, 2: 0.5, 3: 1.0})
    out = rfm.offer_if_persuadable(offer, LEVELS)
    assert out.to_dict() == {1: 0.5, 2: 0.5, 3: 1.0}


# ---------------------------------------------------------------- dữ liệu giả cho mệnh giá và cặp gửi
def _data_gia():
    tx = pd.DataFrame({
        "household_key": [1, 1, 2, 2, 3],
        "BASKET_ID": [1, 1, 2, 3, 4],
        "DAY": [10, 10, 20, 21, 30],
        "PRODUCT_ID": [100, 101, 100, 102, 103],
        "SALES_VALUE": [2.0, 3.0, 2.0, 5.0, 1.0],
        "COUPON_DISC": [1.0, 0.0, 0.5, 0.0, 0.0],   # đã đổi dấu
    })
    red = pd.DataFrame({"household_key": [1, 2, 3], "DAY": [10, 20, 30],
                        "COUPON_UPC": [9, 9, 8], "CAMPAIGN": [1, 1, 2]})
    cp = pd.DataFrame({"COUPON_UPC": [9, 9, 8], "PRODUCT_ID": [100, 101, 103], "CAMPAIGN": [1, 1, 2]})
    ca = pd.DataFrame({"household_key": [1, 2, 3, 3], "CAMPAIGN": [1, 1, 1, 2]})
    return dict(tx=tx, redemptions=red, coupons=cp, campaigns=ca)


def test_menh_gia_khop():
    face = rfm.redeemed_face_values(_data_gia())
    # hộ 3 đổi nhưng dòng giao dịch COUPON_DISC = 0 -> không khớp
    assert sorted(face["face_value"]) == [0.5, 1.0] and len(face) == 2


def test_campaign_pairs():
    p = rfm.campaign_pairs(_data_gia()).set_index(["household_key", "CAMPAIGN"])["responded"]
    assert p.to_dict() == {(1, 1): 1, (2, 1): 1, (3, 1): 0, (3, 2): 1}


def test_luoi_trong_so_25_bo():
    g = rfm.weight_grid()
    assert len(g) == 25 and (1, 1, 3) in g and (3, 2, 1) in g and (2, 2, 2) not in g


# ---------------------------------------------------------------- loader
def test_loader_doi_dau_giam_gia(tmp_path):
    cols = ["household_key", "BASKET_ID", "DAY", "PRODUCT_ID", "QUANTITY", "SALES_VALUE", "STORE_ID",
            "RETAIL_DISC", "TRANS_TIME", "WEEK_NO", "COUPON_DISC", "COUPON_MATCH_DISC"]
    pd.DataFrame([[1, 111, 5, 7, 1, 2.5, 3, -0.5, 1200, 1, -1.0, -0.25],
                  [2, 222, 6, 8, 1, 1.0, 3, 0.0, 1300, 1, 0.0, 0.0]], columns=cols) \
      .to_csv(tmp_path / "transaction_data.csv", index=False)
    tx = dh.doc_giao_dich(thu_muc=tmp_path)
    assert list(tx["COUPON_DISC"]) == [1.0, 0.0]
    assert list(tx["RETAIL_DISC"]) == [0.5, 0.0] and list(tx["COUPON_MATCH_DISC"]) == [0.25, 0.0]
    assert not np.signbit(tx["COUPON_DISC"].to_numpy()).any()   # không còn -0.0
    assert tx["household_key"].dtype == np.int32 and tx["SALES_VALUE"].dtype == np.float32
    assert "STORE_ID" not in tx.columns    # chỉ đọc cột cần
