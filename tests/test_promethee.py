"""Kiểm tra thư viện PROMETHEE bằng ví dụ tính tay (Report_Week1_Sinh, mục 2.6; notes/promethee.md mục 7).

Chạy từ gốc repo:  python -m pytest tests -v
"""
import numpy as np
import pytest

from src.model_driven import promethee as pm

X = [[6, 35, 4], [4.5, 20, 2], [7, 50, 6], [2, 10, 1.5]]
HUONG = ["max", "min", "min"]
W = [0.5, 0.3, 0.2]
HAM = [{"loai": "linear", "q": 0.5, "p": 3}, {"loai": "v_shape", "p": 20}, {"loai": "usual"}]
KIEU = ["n-1", "n"]


def chay(alpha=0.15, kieu="n-1"):
    return pm.chay_promethee(X, HUONG, W, HAM, alpha=alpha, kieu_sigma=kieu)


def cap_chong_nhau(kq):
    """Các cặp (a, b), a < b, đánh số từ 1, có quan hệ I trong PROMETHEE III."""
    M = kq["quan_he_III"]
    return {(a + 1, b + 1) for a in range(4) for b in range(a + 1, 4) if M[a, b] == "I"}


@pytest.mark.parametrize("kieu", KIEU)
def test_luong(kieu):
    kq = chay(kieu=kieu)
    np.testing.assert_allclose(kq["phi_cong"], [0.3750, 0.4417, 0.3333, 0.4500], atol=5e-5)
    np.testing.assert_allclose(kq["phi_tru"], [0.3417, 0.3167, 0.4750, 0.4667], atol=5e-5)
    np.testing.assert_allclose(kq["phi"], [0.033, 0.125, -0.142, -0.017], atol=5e-4)
    assert abs(kq["phi"].sum()) < 1e-12


@pytest.mark.parametrize("kieu", KIEU)
def test_thu_hang_II(kieu):
    kq = chay(kieu=kieu)
    # thứ hạng 2 > 1 > 4 > 3 (đánh số phương án từ 1)
    assert list(np.argsort(kq["hang_II"]) + 1) == [2, 1, 4, 3]
    assert list(kq["hang_II"]) == [2, 1, 4, 3]


def test_promethee_I():
    M = chay()["quan_he_I"]
    R = {(a + 1, b + 1) for a in range(4) for b in range(a + 1, 4) if M[a, b] == "R"}
    assert R == {(1, 4), (2, 4)}
    # các cặp còn lại có quan hệ P (theo chiều này hoặc chiều ngược lại)
    for a in range(4):
        for b in range(a + 1, 4):
            if (a + 1, b + 1) not in R:
                assert M[a, b] in ("P", "P-")
                assert {M[a, b], M[b, a]} == {"P", "P-"}  # đối xứng


@pytest.mark.parametrize("kieu", KIEU)
def test_promethee_III_alpha_015(kieu):
    assert cap_chong_nhau(chay(0.15, kieu)) == set()  # bốn khoảng không chồng nhau


@pytest.mark.parametrize("kieu", KIEU)
def test_promethee_III_alpha_05(kieu):
    # khoảng của phương án 1 chồng với CẢ BA phương án 2, 3, 4 (và chỉ các cặp đó)
    assert cap_chong_nhau(chay(0.5, kieu)) == {(1, 2), (1, 3), (1, 4)}


def test_sigma_hai_kieu_khac_nhau():
    """Hai kiểu sigma cho khoảng khác nhau (chỉ cùng kết luận trên ví dụ này)."""
    a, b = chay(kieu="n-1"), chay(kieu="n")
    np.testing.assert_allclose(a["tam_III"], a["phi"])           # kiểu n-1: tâm = phi
    np.testing.assert_allclose(b["tam_III"], a["phi"] * 3 / 4)   # kiểu n: tâm = (n-1)/n * phi
    assert not np.allclose(a["sigma"], b["sigma"])


def test_profile():
    kq = chay()
    np.testing.assert_allclose(kq["profile"] @ kq["w"], kq["phi"])
    np.testing.assert_allclose(kq["profile"][:, 0], [0.4, -0.1333, 0.6667, -0.9333], atol=5e-5)


def test_pi_ma_tran():
    pi = chay()["pi"]
    ky_vong = [[0, 0.2, 0.425, 0.5], [0.425, 0, 0.5, 0.4], [0.1, 0.4, 0, 0.5], [0.5, 0.35, 0.5, 0]]
    np.testing.assert_allclose(pi, ky_vong, atol=1e-12)


def test_trong_so_tu_chuan_hoa():
    """Nhập trọng số tùy ý thì tự chia cho tổng (promethee.pdf, tr. 168)."""
    a = pm.chay_promethee(X, HUONG, [5, 3, 2], HAM)
    np.testing.assert_allclose(a["phi"], chay()["phi"])


@pytest.mark.parametrize("loai, ts, d, ky_vong", [
    # Table 5.3 (promethee.pdf, tr. 170)
    ("usual", {}, [-1, 0, 0.1, 5], [0, 0, 1, 1]),
    ("u_shape", {"q": 1}, [-1, 0.5, 1, 1.5], [0, 0, 0, 1]),
    ("v_shape", {"p": 2}, [-1, 0, 1, 2, 3], [0, 0, 0.5, 1, 1]),
    ("level", {"q": 1, "p": 2}, [-1, 1, 1.5, 2, 2.5], [0, 0, 0.5, 0.5, 1]),
    ("linear", {"q": 1, "p": 3}, [-1, 1, 2, 3, 4], [0, 0, 0.5, 1, 1]),
    ("gaussian", {"s": 1}, [-1, 0, 1, 2], [0, 0, 1 - np.exp(-0.5), 1 - np.exp(-2)]),
])
def test_ham_uu_tien(loai, ts, d, ky_vong):
    np.testing.assert_allclose(pm.ham_uu_tien(loai, **ts)(np.array(d, dtype=float)), ky_vong)


def test_kiem_tra_dau_vao():
    with pytest.raises(ValueError):
        pm.ham_uu_tien("linear", q=3, p=1)       # cần q < p
    with pytest.raises(ValueError):
        pm.chay_promethee(X, HUONG, [-1, 1, 1], HAM)  # trọng số âm
    with pytest.raises(ValueError):
        pm.chay_promethee(X, HUONG, W, HAM, kieu_sigma="abc")
