"""Kiểm tra lại ví dụ tính tay trong Report_Week1_Sinh.pdf, mục 2.6 (Bảng 5-7).

Công thức theo Brans & Mareschal (promethee.pdf, tr. 170-175):
  P_j theo Table 5.3, pi(a,b) = sum_j w_j P_j(a,b),
  phi+ = 1/(n-1) sum_x pi(a,x), phi- = 1/(n-1) sum_x pi(x,a), phi = phi+ - phi-.
PROMETHEE III KHÔNG có trong promethee.pdf (tr. 168). Phần III ở dưới cài theo
định nghĩa thường gặp của Brans, Mareschal & Vincke (1984) do Claude nhớ lại,
CẦN đối chiếu bài gốc trước khi dùng.

Chạy: python notes/scripts/kiem_tra_vi_du_promethee.py
"""
import numpy as np

names = ["A1 Giam 10%", "A2 Freeship", "A3 Hoan tien 50k", "A4 Nhan doi diem"]
#               C1 uplift  C2 chi phi  C3 rui ro
X = np.array([[6.0, 35, 4.0],
              [4.5, 20, 2.0],
              [7.0, 50, 6.0],
              [2.0, 10, 1.5]])
direction = np.array([+1, -1, -1])  # +1 max, -1 min
w = np.array([0.5, 0.3, 0.2])


def usual(d):
    return (d > 0).astype(float)


def vshape(d, p):
    return np.clip(d / p, 0, 1)


def linear(d, q, p):
    return np.clip((d - q) / (p - q), 0, 1)


funcs = [lambda d: linear(d, 0.5, 3), lambda d: vshape(d, 20), usual]

n, k = X.shape
P = np.zeros((k, n, n))  # P[j, a, b]
for j in range(k):
    d = direction[j] * (X[:, j][:, None] - X[:, j][None, :])
    P[j] = funcs[j](d)
    np.fill_diagonal(P[j], 0)
pi = np.tensordot(w, P, axes=1)
phi_p = pi.sum(1) / (n - 1)
phi_m = pi.sum(0) / (n - 1)
phi = phi_p - phi_m

np.set_printoptions(precision=4, suppress=True)
print("Ma tran pi(a,b):\n", pi)
print("\n{:<18} {:>7} {:>7} {:>7}".format("", "phi+", "phi-", "phi"))
for i in np.argsort(-phi):
    print(f"{names[i]:<18} {phi_p[i]:7.4f} {phi_m[i]:7.4f} {phi[i]:+7.4f}")
print("Tong phi =", round(phi.sum(), 12))

# Profile (5.21) va kiem tra (5.20)
prof = ((P - P.transpose(0, 2, 1)).sum(2) / (n - 1)).T  # n x k
assert np.allclose(prof @ w, phi)
print("\nProfile phi_j(a):\n", prof)

# PROMETHEE I (5.15)
print("\nPROMETHEE I:")
for a in range(n):
    for b in range(a + 1, n):
        sp = np.sign(round(phi_p[a] - phi_p[b], 12))
        sm = np.sign(round(phi_m[b] - phi_m[a], 12))  # >0 nghia la a yeu hon it hon
        if sp == 0 and sm == 0:
            rel = "I"
        elif sp >= 0 and sm >= 0:
            rel = f"{names[a][:2]} P {names[b][:2]}"
        elif sp <= 0 and sm <= 0:
            rel = f"{names[b][:2]} P {names[a][:2]}"
        else:
            rel = "R (khong so sanh duoc)"
        print(f"  {names[a][:2]} vs {names[b][:2]}: {rel}")


# PROMETHEE III (dinh nghia do Claude nho lai, CAN KIEM TRA):
#   net(a,b) = pi(a,b) - pi(b,a); phibar(a) = mean_b net(a,b); sigma_a = std_b net(a,b)
#   khoang [phibar - alpha*sigma, phibar + alpha*sigma]; a P b neu x_a > y_b, nguoc lai I.
def prom3(alpha, include_self):
    net = pi - pi.T
    out = []
    for a in range(n):
        vals = net[a] if include_self else np.delete(net[a], a)
        m, s = vals.mean(), vals.std()
        out.append((m - alpha * s, m + alpha * s))
    return out


for include_self in (True, False):
    for alpha in (0.15, 0.5):
        iv = prom3(alpha, include_self)
        print(f"\nPROMETHEE III alpha={alpha}, tinh ca b=a: {include_self}")
        for i in np.argsort(-phi):
            print(f"  {names[i]:<18} [{iv[i][0]:+.4f}, {iv[i][1]:+.4f}]")
        ov = [(names[a][:2], names[b][:2]) for a in range(n) for b in range(a + 1, n)
              if iv[a][0] <= iv[b][1] and iv[b][0] <= iv[a][1]]
        print("  Cap chong nhau (I):", ov or "khong co")
