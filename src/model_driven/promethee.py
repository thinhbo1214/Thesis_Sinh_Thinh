"""Thư viện PROMETHEE I, II, III thuần (chỉ dùng numpy). Không biết gì về ưu đãi hay khách hàng.

Điểm xuất phát: promethee.py của Sinh (ví dụ 2.9, đã kiểm chứng với ví dụ tính tay và với
notes/scripts/kiem_tra_vi_du_promethee.py). Công thức giữ nguyên, chỉ tổ chức lại thành hàm.
Giao diện web sẽ gọi hàm chay_promethee().

Công thức (Brans & Mareschal, promethee.pdf, tr. 170-175; xem notes/promethee.md):
  d_j(a,b) = g_j(a) - g_j(b)  (đảo dấu nếu tiêu chí cần nhỏ),  P_j(a,b) = F_j(d_j(a,b)) trong [0, 1]
  pi(a,b)  = sum_j w_j P_j(a,b)
  phi+(a)  = 1/(n-1) sum_x pi(a,x),  phi-(a) = 1/(n-1) sum_x pi(x,a),  phi = phi+ - phi-
  profile  phi_j(a) = 1/(n-1) sum_x [P_j(a,x) - P_j(x,a)],  phi(a) = sum_j w_j phi_j(a)
PROMETHEE III KHÔNG có trong promethee.pdf (tr. 168). Hai cách tính, chọn bằng kieu_sigma:
  "n-1" (mặc định): tâm = phi(a); sigma(a)^2 = 1/(n-1) sum_{b != a} [pi(a,b) - pi(b,a) - phi(a)]^2
  "n"   (theo notes/promethee.md mục 4): tâm = phibar(a) = 1/n sum_{b in A} [pi(a,b) - pi(b,a)],
        sigma(a)^2 = 1/n sum_{b in A} [pi(a,b) - pi(b,a) - phibar(a)]^2  (tính cả b = a)
  Khoảng [tâm - alpha*sigma, tâm + alpha*sigma]; a P b khi cận dưới a > cận trên b; chồng nhau = I.
  CẦN đối chiếu bài gốc Brans, Mareschal & Vincke (1984) - notes/cau-hoi-mo.md Q10.

Chạy ví dụ tính tay:  python -m src.model_driven.promethee
"""
import sys

import numpy as np

SAI_SO = 1e-9  # số thực trong máy có sai số rất nhỏ, nên không so sánh bằng == trực tiếp


# ---------------------------------------------------------------
# BƯỚC 1. Hàm ưu tiên: đổi độ chênh d thành mức ưu tiên P (từ 0 đến 1)
# Sáu kiểu theo Table 5.3 (promethee.pdf, tr. 170). Kiểu 1, 3, 5 giữ nguyên từ bản của Sinh;
# kiểu 2, 4, 6 thêm mới theo đúng định nghĩa trong bảng.
# ---------------------------------------------------------------
def usual(d):
    """Kiểu 1: cứ hơn là ưu tiên tuyệt đối."""
    return np.where(d > SAI_SO, 1.0, 0.0)


def u_shape(d, q):
    """Kiểu 2: chỉ ưu tiên (tuyệt đối) khi độ chênh vượt q."""
    return np.where(d > q + SAI_SO, 1.0, 0.0)


def v_shape(d, p):
    """Kiểu 3: tăng đều từ 0 đến 1, chạm 1 khi d >= p."""
    return np.clip(d / p, 0, 1)


def level(d, q, p):
    """Kiểu 4: 0 khi d <= q; 1/2 khi q < d <= p; 1 khi d > p."""
    return np.where(d > p + SAI_SO, 1.0, np.where(d > q + SAI_SO, 0.5, 0.0))


def linear(d, q, p):
    """Kiểu 5 (sách gọi 'V-shape with indifference'): d <= q coi như ngang nhau,
    d >= p ưu tiên tuyệt đối, ở giữa tăng đều."""
    return np.clip((d - q) / (p - q), 0, 1)


def gaussian(d, s):
    """Kiểu 6: 1 - exp(-d^2 / (2 s^2)) khi d > 0."""
    return np.where(d > SAI_SO, 1.0 - np.exp(-d ** 2 / (2 * s ** 2)), 0.0)


THAM_SO = {  # loại hàm -> các tham số cần nhập
    "usual": (), "u_shape": ("q",), "v_shape": ("p",),
    "level": ("q", "p"), "linear": ("q", "p"), "gaussian": ("s",),
}
_HAM = {"usual": usual, "u_shape": u_shape, "v_shape": v_shape,
        "level": level, "linear": linear, "gaussian": gaussian}


def ham_uu_tien(loai, **tham_so):
    """Trả về hàm d -> P cho một tiêu chí, ví dụ ham_uu_tien("linear", q=0.5, p=3)."""
    if loai not in _HAM:
        raise ValueError(f"Hàm ưu tiên '{loai}' không có; chọn một trong {list(_HAM)}")
    can = THAM_SO[loai]
    thieu = [t for t in can if t not in tham_so]
    if thieu:
        raise ValueError(f"Hàm '{loai}' cần tham số {thieu}")
    ts = {t: float(tham_so[t]) for t in can}  # bỏ qua tham số thừa
    if loai in ("v_shape",) and ts["p"] <= 0 or loai == "gaussian" and ts["s"] <= 0:
        raise ValueError(f"Hàm '{loai}' cần tham số dương, nhận {ts}")
    if loai in ("level", "linear") and not ts["p"] > ts["q"] >= 0:
        raise ValueError(f"Hàm '{loai}' cần 0 <= q < p, nhận {ts}")
    return lambda d: _HAM[loai](d, **ts)


def tinh_P(cot, huong, ham):
    """Ma trận P của MỘT tiêu chí. Ô [a, b] = mức ưu tiên của a so với b."""
    cot = np.asarray(cot, dtype=float)
    d = cot[:, None] - cot[None, :]   # d[a, b] = giá trị của a - giá trị của b
    if huong == "min":                # tiêu chí càng nhỏ càng tốt thì đảo dấu
        d = -d
    elif huong != "max":
        raise ValueError(f"huong phải là 'max' hoặc 'min', nhận '{huong}'")
    P = np.asarray(ham(d), dtype=float)
    np.fill_diagonal(P, 0)            # không so một phương án với chính nó
    return P


# ---------------------------------------------------------------
# BƯỚC 2. Gộp các tiêu chí theo trọng số
# ---------------------------------------------------------------
def chuan_hoa_trong_so(w):
    """Trọng số không âm, chia cho tổng (promethee.pdf, tr. 168: phần mềm tự chuẩn hóa)."""
    w = np.asarray(w, dtype=float)
    if (w < 0).any() or w.sum() <= 0:
        raise ValueError("Trọng số phải không âm và có tổng dương")
    return w / w.sum()


def tinh_pi(cac_P, w):
    """pi(a, b) = w1*P1 + w2*P2 + ..."""
    return sum(wj * Pj for wj, Pj in zip(w, cac_P))


# ---------------------------------------------------------------
# BƯỚC 3. Các luồng (PROMETHEE I và II)
# ---------------------------------------------------------------
def tinh_luong(pi):
    n = len(pi)
    phi_cong = pi.sum(axis=1) / (n - 1)   # tổng HÀNG: a thắng các phương án khác bao nhiêu
    phi_tru = pi.sum(axis=0) / (n - 1)    # tổng CỘT:  a bị các phương án khác thắng bao nhiêu
    return phi_cong, phi_tru, phi_cong - phi_tru


def hang_II(phi):
    """Hạng PROMETHEE II: 1 = phi lớn nhất. Hai phi bằng nhau (trong SAI_SO) cùng hạng."""
    phi = np.asarray(phi)
    return np.array([1 + int((phi > v + SAI_SO).sum()) for v in phi])


# ---------------------------------------------------------------
# BƯỚC 4. Quan hệ giữa a và b: "P" (a hơn b), "P-" (b hơn a), "I" (bàng quan), "R" (không so sánh được)
# ---------------------------------------------------------------
def quan_he_I(phi_cong, phi_tru, a, b):
    """PROMETHEE I: chỉ kết luận khi hai luồng đồng thuận."""
    hon_cong = phi_cong[a] - phi_cong[b]  # > 0: a mạnh hơn
    hon_tru = phi_tru[b] - phi_tru[a]     # > 0: a ít bị thua hơn
    if abs(hon_cong) <= SAI_SO and abs(hon_tru) <= SAI_SO:
        return "I"
    if hon_cong >= -SAI_SO and hon_tru >= -SAI_SO:
        return "P"
    if hon_cong <= SAI_SO and hon_tru <= SAI_SO:
        return "P-"
    return "R"


def ma_tran_quan_he(ham_quan_he, n):
    """Ma trận n x n các quan hệ, ô [a, b] = quan hệ của a với b (đường chéo để trống).
    Bản vòng lặp (dễ đọc, dùng để đối chiếu); chay_promethee() dùng bản vector hóa bên dưới."""
    M = np.full((n, n), "", dtype=object)
    for a in range(n):
        for b in range(n):
            if a != b:
                M[a, b] = ham_quan_he(a, b)
    return M


def ma_tran_quan_he_I(phi_cong, phi_tru):
    """PROMETHEE I cho mọi cặp cùng lúc (numpy). Cùng quy tắc và thứ tự xét như quan_he_I().
    Thêm ở tuần 3 để chạy được với hàng nghìn phương án (mỗi hộ một phương án)."""
    phi_cong, phi_tru = np.asarray(phi_cong, dtype=float), np.asarray(phi_tru, dtype=float)
    hon_cong = phi_cong[:, None] - phi_cong[None, :]
    hon_tru = phi_tru[None, :] - phi_tru[:, None]
    M = np.select(
        [(np.abs(hon_cong) <= SAI_SO) & (np.abs(hon_tru) <= SAI_SO),
         (hon_cong >= -SAI_SO) & (hon_tru >= -SAI_SO),
         (hon_cong <= SAI_SO) & (hon_tru <= SAI_SO)],
        ["I", "P", "P-"], "R").astype(object)
    np.fill_diagonal(M, "")
    return M


def ma_tran_quan_he_III(x, y):
    """PROMETHEE III cho mọi cặp cùng lúc (numpy). Cùng quy tắc như quan_he_III()."""
    x, y = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    M = np.select([x[:, None] > y[None, :] + SAI_SO, x[None, :] > y[:, None] + SAI_SO],
                  ["P", "P-"], "I").astype(object)
    np.fill_diagonal(M, "")
    return M


# ---------------------------------------------------------------
# BƯỚC 5. Profile: luồng ròng khi chỉ xét riêng từng tiêu chí
# ---------------------------------------------------------------
def tinh_profile(cac_P):
    return np.column_stack([tinh_luong(Pj)[2] for Pj in cac_P])


# ---------------------------------------------------------------
# BƯỚC 6. PROMETHEE III: mỗi phương án là một khoảng [x, y]
# ---------------------------------------------------------------
def tinh_khoang(pi, phi, alpha, kieu_sigma="n-1"):
    """Trả về (tam, sigma, x, y). Xem docstring đầu file về hai kiểu sigma."""
    n = len(pi)
    hieu = pi - pi.T                          # pi(a,b) - pi(b,a); đường chéo = 0
    if kieu_sigma == "n-1":
        tam = np.asarray(phi, dtype=float)
        binh_phuong = (hieu - tam[:, None]) ** 2
        np.fill_diagonal(binh_phuong, 0)      # bỏ ô a so với chính a
        sigma = np.sqrt(binh_phuong.sum(axis=1) / (n - 1))
    elif kieu_sigma == "n":
        tam = hieu.sum(axis=1) / n            # phibar, tính cả b = a (đóng góp 0)
        sigma = np.sqrt(((hieu - tam[:, None]) ** 2).sum(axis=1) / n)
    else:
        raise ValueError("kieu_sigma phải là 'n-1' hoặc 'n'")
    return tam, sigma, tam - alpha * sigma, tam + alpha * sigma


def quan_he_III(x, y, a, b):
    if x[a] > y[b] + SAI_SO:
        return "P"
    if x[b] > y[a] + SAI_SO:
        return "P-"
    return "I"


# ---------------------------------------------------------------
# HÀM CHÍNH: giao diện web gọi hàm này
# ---------------------------------------------------------------
def chay_promethee(X, huong, w, ham, alpha=0.15, kieu_sigma="n-1"):
    """Chạy PROMETHEE I, II, III.

    X     : ma trận đánh giá n phương án x k tiêu chí
    huong : list k phần tử "max" / "min"
    w     : list k trọng số không âm (tự chuẩn hóa về tổng 1)
    ham   : list k phần tử, mỗi phần tử là hàm d -> P, hoặc dict như {"loai": "linear", "q": 0.5, "p": 3}
    Trả về dict: w (đã chuẩn hóa), P (k x n x n), pi, phi_cong, phi_tru, phi, hang_II, quan_he_I,
                 profile (n x k), tam_III, sigma, can_duoi, can_tren, quan_he_III.
    """
    X = np.asarray(X, dtype=float)
    n, k = X.shape
    if n < 2:
        raise ValueError("Cần ít nhất 2 phương án")
    if not (len(huong) == len(w) == len(ham) == k):
        raise ValueError(f"huong, w, ham phải có đúng {k} phần tử (số tiêu chí)")
    w = chuan_hoa_trong_so(w)
    ham = [ham_uu_tien(**h) if isinstance(h, dict) else h for h in ham]

    cac_P = [tinh_P(X[:, j], huong[j], ham[j]) for j in range(k)]
    pi = tinh_pi(cac_P, w)
    phi_cong, phi_tru, phi = tinh_luong(pi)
    profile = tinh_profile(cac_P)
    tam, sigma, x, y = tinh_khoang(pi, phi, alpha, kieu_sigma)

    # kiểm tra tính chất (promethee.pdf, tr. 174-175)
    assert abs(phi.sum()) < 1e-9, "tổng phi phải bằng 0"
    assert np.allclose(profile @ w, phi), "phi phải bằng tích vô hướng profile . w"

    return dict(
        w=w, P=np.stack(cac_P), pi=pi, phi_cong=phi_cong, phi_tru=phi_tru, phi=phi,
        hang_II=hang_II(phi),
        quan_he_I=ma_tran_quan_he_I(phi_cong, phi_tru),
        profile=profile, tam_III=tam, sigma=sigma, can_duoi=x, can_tren=y,
        quan_he_III=ma_tran_quan_he_III(x, y),
    )


# ---------------------------------------------------------------
# VÍ DỤ 2.9 (ví dụ tính tay của Sinh) - dùng cho demo và tests/test_promethee.py
# ---------------------------------------------------------------
VI_DU = dict(
    ten=["A1", "A2", "A3", "A4"],
    mo_ta=["Giảm 10%", "Miễn phí vận chuyển", "Hoàn tiền 50k", "Nhân đôi điểm thưởng"],
    #           C1 Uplift  C2 Chi phí  C3 Rủi ro
    X=np.array([[6.0, 35, 4.0],
                [4.5, 20, 2.0],
                [7.0, 50, 6.0],
                [2.0, 10, 1.5]]),
    tieu_chi=["Uplift", "Chi phí", "Rủi ro"],
    huong=["max", "min", "min"],
    w=[0.5, 0.3, 0.2],
    ham=[{"loai": "linear", "q": 0.5, "p": 3},
         {"loai": "v_shape", "p": 20},
         {"loai": "usual"}],
)


def _in_bang(tieu_de, cot, hang, so_lieu, le=3):
    print(f"\n{tieu_de}")
    print(" " * 5 + "".join(f"{c:>11}" for c in cot))
    for h, dong in zip(hang, so_lieu):
        print(f"{h:<5}" + "".join(f"{v + 0.0:>11.{le}f}" for v in dong))


def _in_quan_he(M, ten):
    for a in range(len(ten)):
        for b in range(a + 1, len(ten)):
            kq = M[a, b]
            print(f"  {ten[b]} P {ten[a]}" if kq == "P-" else f"  {ten[a]} {kq} {ten[b]}")


def main():
    sys.stdout.reconfigure(encoding="utf-8")  # để Windows in được tiếng Việt
    v = VI_DU
    ten = v["ten"]
    for kieu in ("n-1", "n"):
        print(f"\n================ kieu_sigma = {kieu} ================")
        for alpha in (0.15, 0.5):
            kq = chay_promethee(v["X"], v["huong"], v["w"], v["ham"], alpha=alpha, kieu_sigma=kieu)
            if alpha == 0.15 and kieu == "n-1":
                for j, Pj in enumerate(kq["P"]):
                    _in_bang(f"P{j + 1} ({v['tieu_chi'][j]})", ten, ten, Pj)
                _in_bang("pi(a, b)", ten, ten, kq["pi"])
                _in_bang("Các luồng", ["phi+", "phi-", "phi"], ten,
                         np.column_stack([kq["phi_cong"], kq["phi_tru"], kq["phi"]]), le=4)
                print("\nPROMETHEE II:")
                for i in np.argsort(kq["hang_II"], kind="stable"):
                    print(f"  Hạng {kq['hang_II'][i]}: {ten[i]} - {v['mo_ta'][i]} (phi = {kq['phi'][i]:+.4f})")
                print("\nPROMETHEE I (P: hơn, I: bàng quan, R: không so sánh được):")
                _in_quan_he(kq["quan_he_I"], ten)
                _in_bang("Profile", v["tieu_chi"], ten, kq["profile"])
            _in_bang(f"PROMETHEE III, alpha = {alpha}", ["tâm", "sigma", "x", "y"], ten,
                     np.column_stack([kq["tam_III"], kq["sigma"], kq["can_duoi"], kq["can_tren"]]), le=4)
            _in_quan_he(kq["quan_he_III"], ten)


if __name__ == "__main__":
    main()
