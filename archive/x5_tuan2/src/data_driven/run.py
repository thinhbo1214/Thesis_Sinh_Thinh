"""Bước 3 + 4: so sánh X-learner và DR-learner (EconML) trên X5 RetailHero.

Bước 3: 5 fold chung (stratify theo T và Y, seed cố định) cho mọi mô hình, dự đoán uplift out-of-fold.
  - X-learner : XLearner(models=LGBM, cate_models=LGBM, propensity_model=LogReg)
  - DR-learner: DRLearner(model_propensity=LogReg, model_regression=LGBM, model_final=LGBM,
                          min_propensity=0.02, cv=5)
  - Mốc so sánh: response model (LGBM dự đoán Y trên nhóm T=1) và xếp ngẫu nhiên.
Bước 4: đổi điểm thành thứ hạng phần trăm trong từng fold -> Qini và uplift ở top 30%,
  bootstrap theo cặp 500 lần cho khoảng tin cậy 95% của Qini(DR) - Qini(X).

Định nghĩa Qini dùng ở đây (đơn vị: tỷ lệ trên tổng số khách nhóm T):
  Q(phi) = [Y_T(phi) - Y_C(phi) * N_T(phi) / N_C(phi)] / N_T
  với phi = tỷ lệ khách được nhắm (xếp theo điểm giảm dần), Y_T/Y_C = số người mua trong nhóm T/C,
  N_T/N_C = số khách nhóm T/C nằm trong phần được nhắm. Q(1) = ATE.
  Hệ số Qini = diện tích dưới Q(phi) trừ diện tích dưới đường ngẫu nhiên (0,0)-(1,Q(1)).

Chạy từ gốc repo: python -m src.data_driven.run
Đọc data/processed/features.parquet, data/raw/uplift_train.csv; ghi kết quả vào
data/processed/ và hình vào outputs/figures/.
"""
import sys
import time

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from econml.dr import DRLearner
from econml.metalearners import XLearner
from lightgbm import LGBMRegressor
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src.paths import DATA_PROCESSED, DATA_RAW, FIGURES

sys.stdout.reconfigure(encoding="utf-8")

SEED = 42
N_FOLDS = 5
N_BOOT = 500
TOP = 0.30

X_L, DR_L, RESP, RAND = "X-learner", "DR-learner", "Response model", "Ngẫu nhiên"
MODELS = [X_L, DR_L, RESP, RAND]


def lgbm() -> LGBMRegressor:
    # Cấu hình giống nhau cho mọi mô hình (random_state/verbose không đổi cách học).
    return LGBMRegressor(n_estimators=120, learning_rate=0.05, num_leaves=8,
                         min_child_samples=200, reg_lambda=5, random_state=SEED, verbose=-1)


def logreg():
    return make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))


# ----------------------------------------------------------------------------- dữ liệu
def load_data():
    feats = pd.read_parquet(DATA_PROCESSED / "features.parquet")
    train = pd.read_csv(DATA_RAW / "uplift_train.csv")
    df = train.merge(feats, on="client_id", how="left", validate="one_to_one")
    feat_cols = [c for c in feats.columns if c != "client_id"]
    assert len(df) == 200_039 and not df[feat_cols].isna().any().any()
    X = df[feat_cols].to_numpy(dtype=float)
    T = df["treatment_flg"].to_numpy(dtype=int)
    Y = df["target"].to_numpy(dtype=float)
    return df["client_id"].to_numpy(), X, T, Y, feat_cols


# ----------------------------------------------------------------------------- bước 3
def fit_predict(X_tr, T_tr, Y_tr, X_te, rng):
    """Trả về (dự đoán, số giây huấn luyện + dự đoán) cho từng mô hình."""
    preds, secs = {}, {}

    t0 = time.perf_counter()
    x_est = XLearner(models=lgbm(), cate_models=lgbm(), propensity_model=logreg())
    x_est.fit(Y_tr, T_tr, X=X_tr)  # Y đứng trước T
    preds[X_L] = np.ravel(x_est.effect(X_te))
    secs[X_L] = time.perf_counter() - t0

    t0 = time.perf_counter()
    dr_est = DRLearner(model_propensity=logreg(), model_regression=lgbm(), model_final=lgbm(),
                       min_propensity=0.02, cv=5, random_state=SEED)
    dr_est.fit(Y_tr, T_tr, X=X_tr)
    preds[DR_L] = np.ravel(dr_est.effect(X_te))
    secs[DR_L] = time.perf_counter() - t0

    t0 = time.perf_counter()
    resp = lgbm().fit(X_tr[T_tr == 1], Y_tr[T_tr == 1])
    preds[RESP] = resp.predict(X_te)
    secs[RESP] = time.perf_counter() - t0

    t0 = time.perf_counter()
    preds[RAND] = rng.random(len(X_te))
    secs[RAND] = time.perf_counter() - t0
    return preds, secs


def cross_fit(X, T, Y):
    n = len(Y)
    strata = 2 * T + Y.astype(int)  # 4 nhóm (T, Y)
    skf = StratifiedKFold(n_splits=N_FOLDS, shuffle=True, random_state=SEED)
    rng = np.random.default_rng(SEED)
    fold = np.empty(n, dtype=int)
    raw = {m: np.empty(n) for m in MODELS}
    rank = {m: np.empty(n) for m in MODELS}
    fit_secs = {m: [] for m in MODELS}

    for k, (tr, te) in enumerate(skf.split(X, strata)):
        t0 = time.time()
        preds, secs = fit_predict(X[tr], T[tr], Y[tr], X[te], rng)
        for m in MODELS:
            fit_secs[m].append(secs[m])
        fold[te] = k
        for m, p in preds.items():
            raw[m][te] = p
            rank[m][te] = pd.Series(p).rank(pct=True).to_numpy()  # thứ hạng % trong fold
        print(f"  Fold {k + 1}: n_test={len(te):,}, T=1 {T[te].mean():.2%}, Y=1 {Y[te].mean():.2%}, "
              f"uplift TB X={preds[X_L].mean():+.4f}, DR={preds[DR_L].mean():+.4f} "
              f"({time.time() - t0:.0f} giây)")
    return fold, raw, rank, fit_secs


# ----------------------------------------------------------------------------- bước 4
class Ranking:
    """Thứ tự xếp hạng của một mô hình, tính sẵn để bootstrap chỉ cần đổi trọng số."""

    def __init__(self, score, y, t):
        self.order = np.argsort(-score, kind="stable")
        s = score[self.order]
        # chỉ giữ điểm cuối của mỗi nhóm điểm bằng nhau (xử lý hòa hạng)
        self.ends = np.r_[np.flatnonzero(s[1:] != s[:-1]), len(s) - 1]
        self.y = y[self.order]
        self.t = t[self.order]

    def curve(self, w):
        w = w[self.order]
        wt, wc = w * self.t, w * (1 - self.t)
        nt, nc = np.cumsum(wt)[self.ends], np.cumsum(wc)[self.ends]
        yt, yc = np.cumsum(wt * self.y)[self.ends], np.cumsum(wc * self.y)[self.ends]
        n = np.cumsum(w)[self.ends]
        ratio = np.divide(nt, nc, out=np.zeros_like(nt), where=nc > 0)
        q = (yt - yc * ratio) / nt[-1]
        return np.r_[0.0, n / n[-1]], np.r_[0.0, q]

    def qini(self, w):
        x, q = self.curve(w)
        return np.trapezoid(q, x) - 0.5 * q[-1]


def uplift_top(top, y, t, w):
    wt, wc = w * t * top, w * (1 - t) * top
    return wt @ y / wt.sum() - wc @ y / wc.sum()


def evaluate(rank, fold, T, Y):
    n = len(Y)
    ones = np.ones(n)
    rankings = {m: Ranking(rank[m], Y, T) for m in MODELS}
    tops = {m: (rank[m] > 1 - TOP).astype(float) for m in MODELS}

    point_q = {m: rankings[m].qini(ones) for m in MODELS}
    point_u = {m: uplift_top(tops[m], Y, T, ones) for m in MODELS}

    print("  Qini theo từng fold (thứ hạng trong fold):")
    fold_qini = {}
    for m in MODELS:
        fold_qini[m] = np.array([
            Ranking(rank[m][fold == k], Y[fold == k], T[fold == k]).qini(ones[fold == k])
            for k in range(N_FOLDS)])
        print(f"    {m:15s} " + "  ".join(f"{v:+.4f}" for v in fold_qini[m]))

    # bootstrap theo cặp: cùng một mẫu lặp lại cho mọi mô hình
    rng = np.random.default_rng(SEED)
    boot_q = np.empty((N_BOOT, len(MODELS)))
    boot_u = np.empty((N_BOOT, len(MODELS)))
    t0 = time.time()
    for b in range(N_BOOT):
        w = np.bincount(rng.integers(0, n, n), minlength=n).astype(float)
        for j, m in enumerate(MODELS):
            boot_q[b, j] = rankings[m].qini(w)
            boot_u[b, j] = uplift_top(tops[m], Y, T, w)
    print(f"  Bootstrap {N_BOOT} lần xong sau {time.time() - t0:.0f} giây")

    ci = lambda a: np.percentile(a, [2.5, 97.5])
    rows = []
    for j, m in enumerate(MODELS):
        ql, qh = ci(boot_q[:, j])
        ul, uh = ci(boot_u[:, j])
        rows.append(dict(model=m, qini=point_q[m], qini_ci_low=ql, qini_ci_high=qh,
                         uplift_top30=point_u[m], uplift_top30_ci_low=ul,
                         uplift_top30_ci_high=uh, boot_share_gt_0=np.nan))

    ix, idr = MODELS.index(X_L), MODELS.index(DR_L)
    dq = boot_q[:, idr] - boot_q[:, ix]
    du = boot_u[:, idr] - boot_u[:, ix]
    rows.append(dict(model="DR - X", qini=point_q[DR_L] - point_q[X_L],
                     qini_ci_low=ci(dq)[0], qini_ci_high=ci(dq)[1],
                     uplift_top30=point_u[DR_L] - point_u[X_L],
                     uplift_top30_ci_low=ci(du)[0], uplift_top30_ci_high=ci(du)[1],
                     boot_share_gt_0=(dq > 0).mean()))
    curves = {m: rankings[m].curve(ones) for m in MODELS}
    return pd.DataFrame(rows), curves, fold_qini


# ----------------------------------------------------------------------------- PROMETHEE
CRITERIA_INFO = [  # (cột, mô tả, hướng, đơn vị)
    ("qini", "Hệ số Qini trên toàn bộ dự đoán out-of-fold", "max", "tỷ lệ"),
    ("uplift_top10", "Uplift thực tế trong 10% khách xếp cao nhất", "max", "tỷ lệ"),
    ("uplift_top30", "Uplift thực tế trong 30% khách xếp cao nhất", "max", "tỷ lệ"),
    ("qini_ci_width", "Độ rộng KTC 95% bootstrap của Qini (độ chính xác ước lượng)", "min", "tỷ lệ"),
    ("qini_fold_std", "Độ lệch chuẩn Qini giữa 5 fold (độ ổn định)", "min", "tỷ lệ"),
    ("fit_seconds_per_fold", "Thời gian huấn luyện + dự đoán trung bình mỗi fold", "min", "giây"),
]


def decision_matrix(results, fold_qini, fit_secs, rank, T, Y) -> pd.DataFrame:
    """Ma trận quyết định cho PROMETHEE: phương án = mô hình, cột = tiêu chí."""
    res = results.set_index("model")
    ones = np.ones(len(Y))
    rows = []
    for m in MODELS:
        rows.append(dict(
            model=m,
            qini=res.loc[m, "qini"],
            uplift_top10=uplift_top((rank[m] > 0.9).astype(float), Y, T, ones),
            uplift_top30=res.loc[m, "uplift_top30"],
            qini_ci_width=res.loc[m, "qini_ci_high"] - res.loc[m, "qini_ci_low"],
            qini_fold_std=fold_qini[m].std(ddof=1),
            fit_seconds_per_fold=float(np.mean(fit_secs[m])),
        ))
    return pd.DataFrame(rows)


def plot_qini(curves, results, ate, path):
    grid = np.linspace(0, 1, 1001)
    style = {  # 3 mô hình chính: bảng màu đã kiểm tra mù màu; mốc ngẫu nhiên: xám trung tính
        X_L: dict(color="#257de0", lw=2, zorder=4),
        DR_L: dict(color="#f47230", lw=2, zorder=5),
        RESP: dict(color="#00b894", lw=2, zorder=3),
        RAND: dict(color="#9c9c9c", lw=1.5, zorder=2),
    }
    qini = results.set_index("model")["qini"]
    ink, ink2, hair = "#191919", "#666666", "#e6e6e6"

    fig, ax = plt.subplots(figsize=(8.5, 5.4), dpi=200)
    ax.plot([0, 100], [0, ate * 100], ls=(0, (4, 3)), lw=1, color=ink2, zorder=1,
            label="Đường cơ sở ngẫu nhiên (lý thuyết)")
    ys = {}
    for m in MODELS:
        x, q = curves[m]
        ys[m] = np.interp(grid, x, q) * 100
        ax.plot(grid * 100, ys[m], solid_capstyle="round", solid_joinstyle="round",
                label=f"{m}  (Qini = {qini[m]:.4f})", **style[m])

    # Nhãn trực tiếp. Mọi đường hội tụ ở x=100% nên không ghi ở cuối đường. Đường Qini đi lên,
    # nên phía trên-trái và dưới-phải của một điểm trên đường luôn trống.
    def label(m, x_frac, above):
        i = int(np.argmin(np.abs(grid - x_frac)))
        off, ha, va = ((-6, 6), "right", "bottom") if above else ((6, -6), "left", "top")
        ax.annotate(m, (grid[i] * 100, ys[m][i]), xytext=off, textcoords="offset points",
                    ha=ha, va=va, fontsize=8.5, color=ink)

    # X và DR bám sát nhau: ghi nhãn mỗi đường tại nơi nó vượt đường kia nhiều nhất
    mid = np.flatnonzero((grid >= 0.2) & (grid <= 0.8))
    for m, other in [(X_L, DR_L), (DR_L, X_L)]:
        lead = ys[m][mid] - ys[other][mid]
        i = mid[np.argmax(lead)]
        label(m, grid[i], above=lead.max() > 0)
    label(RESP, 0.55, above=False)
    label(RAND, 0.50, above=True)

    ax.axvline(TOP * 100, color="#cfcfcf", lw=1, zorder=0)
    ax.text(TOP * 100 + 0.8, ax.get_ylim()[0], "top 30%", color=ink2, fontsize=8,
            va="bottom", ha="left")

    ax.set_xlim(0, 100)
    ax.set_xlabel("Tỷ lệ khách được nhắm, xếp theo điểm giảm dần (%)", color=ink)
    ax.set_ylabel("Lượt mua tăng thêm cộng dồn\n(% trên tổng số khách nhóm T)", color=ink)
    ax.set_title("Đường Qini (dự đoán out-of-fold, 5 fold, 200.039 khách)",
                 loc="left", color=ink, fontsize=11)
    ax.grid(axis="y", color=hair, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bdbdbd")
    ax.tick_params(colors=ink2, labelsize=8.5)
    ax.legend(loc="upper left", frameon=False, fontsize=8.5, labelcolor=ink)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)


# ----------------------------------------------------------------------------- main
def main():
    t_start = time.time()
    client_id, X, T, Y, feat_cols = load_data()
    ate = Y[T == 1].mean() - Y[T == 0].mean()
    print(f"Dữ liệu: {len(Y):,} khách x {len(feat_cols)} đặc trưng, ATE thô = {ate:+.4f}")
    print(f"Đặc trưng: {feat_cols}")

    print("\n== BƯỚC 3: huấn luyện 5 fold, dự đoán out-of-fold ==")
    fold, raw, rank, fit_secs = cross_fit(X, T, Y)
    for m in [X_L, DR_L]:
        p = raw[m]
        print(f"  {m:11s}: uplift TB {p.mean():+.4f}, trung vị {np.median(p):+.4f}, "
              f"[p5, p95] = [{np.percentile(p, 5):+.4f}, {np.percentile(p, 95):+.4f}], "
              f"tỷ lệ âm {np.mean(p < 0):.1%}")
    sp = pd.Series(rank[X_L]).corr(pd.Series(rank[DR_L]))
    print(f"  Tương quan thứ hạng (Spearman) X vs DR: {sp:.3f}")

    pd.DataFrame({"client_id": client_id, "uplift_x": raw[X_L], "uplift_dr": raw[DR_L]}) \
        .to_csv(DATA_PROCESSED / "predictions.csv", index=False)

    print("\n== BƯỚC 4: Qini, uplift top 30%, bootstrap theo cặp ==")
    results, curves, fold_qini = evaluate(rank, fold, T, Y)
    results.round(6).to_csv(DATA_PROCESSED / "results.csv", index=False)
    FIGURES.mkdir(parents=True, exist_ok=True)
    plot_qini(curves, results, ate, FIGURES / "qini.png")

    crit = decision_matrix(results, fold_qini, fit_secs, rank, T, Y)
    crit.round(6).to_csv(DATA_PROCESSED / "promethee_matrix.csv", index=False)
    pd.DataFrame(CRITERIA_INFO, columns=["tieu_chi", "mo_ta", "huong", "don_vi"]) \
        .to_csv(DATA_PROCESSED / "promethee_criteria.csv", index=False, encoding="utf-8-sig")

    print(f"\n  Toàn bộ khách: uplift (ATE) = {ate:+.2%}")
    print(f"  {'Mô hình':15s} {'Qini [KTC 95%]':>30s}   {'Uplift top 30% [KTC 95%]':>32s}")
    for r in results.itertuples():
        print(f"  {r.model:15s} {r.qini:+.5f} [{r.qini_ci_low:+.5f}, {r.qini_ci_high:+.5f}]   "
              f"{r.uplift_top30:+.2%} [{r.uplift_top30_ci_low:+.2%}, {r.uplift_top30_ci_high:+.2%}]")
    share = results.iloc[-1]["boot_share_gt_0"]
    print(f"  Tỷ lệ mẫu bootstrap có Qini(DR) > Qini(X): {share:.1%}")

    print("\n== Ma trận quyết định cho PROMETHEE ==")
    with pd.option_context("display.width", 200, "display.max_columns", None):
        print(crit.round(5).to_string(index=False))
    print("  Hướng: " + ", ".join(f"{c}={d}" for c, _, d, _ in CRITERIA_INFO))
    print(f"\nĐã lưu results.csv, qini.png, predictions.csv, promethee_matrix.csv, "
          f"promethee_criteria.csv (tổng {time.time() - t_start:.0f} giây)")


if __name__ == "__main__":
    main()
