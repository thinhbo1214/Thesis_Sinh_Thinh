"""Bước 3 + 4: so sánh X-learner và DR-learner (EconML) trên Dunnhumby "The Complete Journey".

Tuần 3 (thay đổi ghi trong notes/thay-doi-phan-A-tuan-3.md): chỉ đổi đầu vào / đầu ra từ X5 sang Dunnhumby,
thuật toán giữ nguyên. Đơn vị quan sát = cặp (hộ, chiến dịch) trong hh_campaign.csv của Thịnh (75.000 cặp):
  T = TREATED (hộ được gửi chiến dịch), Y = SPEND_PER_WEEK (chi tiêu USD/tuần trong cửa sổ chiến dịch).
Mỗi hộ có 30 dòng nên fold chia theo HỘ (StratifiedGroupKFold), phân tầng theo T và Y > 0.
Thêm Bước 4b: fit X-learner và DR-learner trên toàn bộ 75.000 cặp, dự đoán uplift cho mỗi hộ tại ngày
ref = DAY lớn nhất + 1 (chiến dịch giả định, xem src/config.py) -> data/processed/ho/hh_uplift.csv.
Dữ liệu Dunnhumby là dữ liệu QUAN SÁT (việc gửi không ngẫu nhiên) nên Qini dưới đây chỉ mang tính tham khảo.

Phương án chính (19/12/2026, tham số UPLIFT_* và BOOTSTRAP_THEO_HO trong src/config.py):
  (1) chỉ học trên chiến dịch cùng loại với chiến dịch chấm điểm (TypeA): B/C gửi cho 0,5-11% số hộ nên hơn nửa
      nhóm chứng không có overlap; (2) bỏ cặp có propensity out-of-fold ngoài [0,05; 0,95], min_propensity 0,05;
  (3) bootstrap theo hộ. Mốc cũ (mọi chiến dịch, không cắt): python -m src.data_driven.run --toan-bo.
  hh_uplift.csv có thêm e_score, trong_overlap (propensity của từng hộ với chiến dịch giả định).

Bước 3: 5 fold chung (stratify theo T và Y, seed cố định) cho mọi mô hình, dự đoán uplift out-of-fold.
  - X-learner : XLearner(models=LGBM, cate_models=LGBM, propensity_model=LogReg)
  - DR-learner: DRLearner(model_propensity=LogReg, model_regression=LGBM, model_final=LGBM,
                          min_propensity=0.02, cv=5)
  - Mốc so sánh: response model (LGBM dự đoán Y trên nhóm T=1) và xếp ngẫu nhiên.
Bước 4: đổi điểm thành thứ hạng phần trăm trong từng fold -> Qini và uplift ở top 30%,
  bootstrap theo cặp 500 lần cho khoảng tin cậy 95% của Qini(DR) - Qini(X).

Định nghĩa Qini dùng ở đây (đơn vị: USD/tuần trên mỗi cặp nhóm T; X5: tỷ lệ trên tổng số khách nhóm T):
  Q(phi) = [Y_T(phi) - Y_C(phi) * N_T(phi) / N_C(phi)] / N_T
  với phi = tỷ lệ cặp được nhắm (xếp theo điểm giảm dần), Y_T/Y_C = tổng Y trong nhóm T/C,
  N_T/N_C = số khách nhóm T/C nằm trong phần được nhắm. Q(1) = ATE.
  Hệ số Qini = diện tích dưới Q(phi) trừ diện tích dưới đường ngẫu nhiên (0,0)-(1,Q(1)).

Qini hiệu chỉnh AIPW (thêm 19/12/2026, vì Qini thô ở trên bị thiên lệch chọn mẫu trên dữ liệu quan sát):
  Trong mỗi fold, học thêm mô hình phụ trên 4 fold còn lại: e(x) = P(T=1|x) (LogReg, cắt về [0,02; 0,98] như
  min_propensity của DR-learner), mu_1(x), mu_0(x) = E[Y|T,x] (LGBM riêng cho từng nhóm T).
  Pseudo-outcome doubly robust cho từng cặp:
    Gamma = mu_1 - mu_0 + T (Y - mu_1) / e - (1 - T) (Y - mu_0) / (1 - e),   E[Gamma | x] = CATE(x).
  Q_DR(phi) = tổng Gamma trong phần được nhắm / tổng số cặp; Q_DR(1) = ATE (AIPW).
  Hệ số Qini hiệu chỉnh = diện tích dưới Q_DR(phi) trừ 0,5 * Q_DR(1). Uplift top 30% hiệu chỉnh = TB Gamma trong top 30%.
  Lưu ý: mô hình phụ cùng họ với DR-learner nên chỉ số này có thể hơi lợi cho DR-learner.

Chạy từ gốc repo: python -m src.data_driven.run   (sau python -m src.data_driven.features)
Đọc data/processed/ho/features_train.parquet, features_score.parquet; ghi kết quả tổng hợp vào data/processed/
(results.csv, promethee_matrix.csv, promethee_criteria.csv), kết quả từng hộ vào data/processed/ho/
(predictions_pairs.csv, hh_uplift.csv - chỉ local) và hình vào outputs/figures/qini.png, qini_dr.png.
"""
import argparse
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
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from src import config as C
from src.config import OUTCOME
from src.paths import DATA_HO, DATA_PROCESSED, FIGURES, tao_thu_muc

sys.stdout.reconfigure(encoding="utf-8")

SEED = 42
N_FOLDS = 5
N_BOOT = 500
TOP = 0.30
MIN_PROP_TOAN_BO = 0.02  # min_propensity của mốc --toan-bo (cấu hình trước 19/12/2026)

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
    """Bảng huấn luyện (cặp hộ, chiến dịch) và bảng chấm điểm (mỗi hộ một dòng) từ features.py."""
    df = pd.read_parquet(DATA_HO / "features_train.parquet")
    score = pd.read_parquet(DATA_HO / "features_score.parquet")
    feat_cols = [c for c in df.columns if c not in ("household_key", "CAMPAIGN", "T", "Y")]
    assert len(df) == 75_000 and not df[feat_cols].isna().any().any()
    assert list(score.columns[1:]) == feat_cols and not score[feat_cols].isna().any().any()
    X = df[feat_cols].to_numpy(dtype=float)
    T = df["T"].to_numpy(dtype=int)
    Y = df["Y"].to_numpy(dtype=float)
    return df[["household_key", "CAMPAIGN"]], X, T, Y, feat_cols, score


def chon_mau(ids, X, T, Y, feat_cols, loai_cd, cat_e):
    """Phương án chính (19/12/2026): (1) chỉ giữ cặp thuộc chiến dịch loại `loai_cd`; (2) bỏ cặp có propensity
    out-of-fold (LogReg, 5 fold theo hộ, học trên mẫu sau bước 1) ngoài [cat_e, 1 - cat_e].
    Trả về mặt nạ chọn và mô hình propensity học trên toàn mẫu sau bước 1 (để đánh dấu overlap cho bảng chấm điểm)."""
    groups = ids["household_key"].to_numpy()
    keep = np.ones(len(Y), dtype=bool)
    if loai_cd is not None:
        keep = np.zeros(len(Y), dtype=bool)
        for t in loai_cd:
            keep |= X[:, feat_cols.index(f"TYPE_{t}")] == 1
        print(f"  (1) Chỉ giữ chiến dịch {', '.join(loai_cd)}: {keep.sum():,} / {len(Y):,} cặp, "
              f"{ids.loc[keep, 'CAMPAIGN'].nunique()} chiến dịch, T=1 {T[keep].mean():.2%}")
    e_model = None
    if cat_e is not None:
        idx = np.flatnonzero(keep)
        Xs, Ts, Ys, gs = X[idx], T[idx], Y[idx], groups[idx]
        e = np.empty(len(idx))
        skf = StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=SEED)
        for tr, te in skf.split(Xs, 2 * Ts + (Ys > 0).astype(int), gs):
            e[te] = logreg().fit(Xs[tr], Ts[tr]).predict_proba(Xs[te])[:, 1]
        ok = (e >= cat_e) & (e <= 1 - cat_e)
        keep[idx[~ok]] = False
        e_model = logreg().fit(Xs, Ts)
        print(f"  (2) Giữ cặp có propensity trong [{cat_e}, {1 - cat_e}]: bỏ {(~ok).sum():,} cặp "
              f"(nhóm T bỏ {np.mean(~ok[Ts == 1]):.1%}, nhóm C bỏ {np.mean(~ok[Ts == 0]):.1%}), còn {keep.sum():,} cặp")
    return keep, e_model


# ----------------------------------------------------------------------------- bước 3
def fit_predict(X_tr, T_tr, Y_tr, X_te, rng, min_prop):
    """Trả về (dự đoán, số giây huấn luyện + dự đoán) cho từng mô hình."""
    preds, secs = {}, {}

    t0 = time.perf_counter()
    x_est = XLearner(models=lgbm(), cate_models=lgbm(), propensity_model=logreg())
    x_est.fit(Y_tr, T_tr, X=X_tr)  # Y đứng trước T
    preds[X_L] = np.ravel(x_est.effect(X_te))
    secs[X_L] = time.perf_counter() - t0

    t0 = time.perf_counter()
    dr_est = DRLearner(model_propensity=logreg(), model_regression=lgbm(), model_final=lgbm(),
                       min_propensity=min_prop, cv=5, random_state=SEED)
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


def fit_full_predict(X, T, Y, X_score, min_prop):
    """Bước 4b (thêm ở tuần 3): fit X-learner và DR-learner (cùng cấu hình Bước 3) trên toàn bộ dữ liệu,
    dự đoán uplift cho bảng chấm điểm (mỗi hộ một dòng)."""
    x_est = XLearner(models=lgbm(), cate_models=lgbm(), propensity_model=logreg())
    x_est.fit(Y, T, X=X)
    dr_est = DRLearner(model_propensity=logreg(), model_regression=lgbm(), model_final=lgbm(),
                       min_propensity=min_prop, cv=5, random_state=SEED)
    dr_est.fit(Y, T, X=X)
    return {X_L: np.ravel(x_est.effect(X_score)), DR_L: np.ravel(dr_est.effect(X_score))}


def fit_nuisance(X_tr, T_tr, Y_tr, X_te):
    """Mô hình phụ cho Qini hiệu chỉnh: e(x), mu_0(x), mu_1(x) học trên các fold khác, dự đoán trên fold kiểm tra."""
    e = logreg().fit(X_tr, T_tr).predict_proba(X_te)[:, 1]
    mu1 = lgbm().fit(X_tr[T_tr == 1], Y_tr[T_tr == 1]).predict(X_te)
    mu0 = lgbm().fit(X_tr[T_tr == 0], Y_tr[T_tr == 0]).predict(X_te)
    return e, mu0, mu1


def aipw_scores(T, Y, e, mu0, mu1, e_clip):
    """Pseudo-outcome doubly robust Gamma; e được cắt về [e_clip, 1 - e_clip]."""
    e = np.clip(e, e_clip, 1 - e_clip)
    return mu1 - mu0 + T * (Y - mu1) / e - (1 - T) * (Y - mu0) / (1 - e)


def cross_fit(X, T, Y, groups, min_prop=C.UPLIFT_MIN_PROPENSITY):
    n = len(Y)
    G = np.empty(n)  # pseudo-outcome AIPW out-of-fold
    e_oof = np.empty(n)
    strata = 2 * T + (Y > 0).astype(int)  # 4 nhóm (T, Y > 0); Y liên tục nên dùng Y > 0
    skf = StratifiedGroupKFold(n_splits=N_FOLDS, shuffle=True, random_state=SEED)  # mọi dòng của một hộ cùng fold
    rng = np.random.default_rng(SEED)
    fold = np.empty(n, dtype=int)
    raw = {m: np.empty(n) for m in MODELS}
    rank = {m: np.empty(n) for m in MODELS}
    fit_secs = {m: [] for m in MODELS}

    for k, (tr, te) in enumerate(skf.split(X, strata, groups)):
        t0 = time.time()
        preds, secs = fit_predict(X[tr], T[tr], Y[tr], X[te], rng, min_prop)
        for m in MODELS:
            fit_secs[m].append(secs[m])
        fold[te] = k
        for m, p in preds.items():
            raw[m][te] = p
            rank[m][te] = pd.Series(p).rank(pct=True).to_numpy()  # thứ hạng % trong fold
        e, mu0, mu1 = fit_nuisance(X[tr], T[tr], Y[tr], X[te])  # không dùng rng: dự đoán 4 mô hình không đổi
        e_oof[te] = e
        G[te] = aipw_scores(T[te], Y[te], e, mu0, mu1, min_prop)
        print(f"  Fold {k + 1}: n_test={len(te):,}, T=1 {T[te].mean():.2%}, Y TB {Y[te].mean():.2f}, "
              f"uplift TB X={preds[X_L].mean():+.4f}, DR={preds[DR_L].mean():+.4f}, "
              f"ATE AIPW={G[te].mean():+.4f} ({time.time() - t0:.0f} giây)")
    clipped = np.mean((e_oof < min_prop) | (e_oof > 1 - min_prop))
    print(f"  Propensity out-of-fold: [p1, p99] = [{np.percentile(e_oof, 1):.3f}, {np.percentile(e_oof, 99):.3f}], "
          f"tỷ lệ bị cắt về [{min_prop}, {1 - min_prop}]: {clipped:.1%}")
    return fold, raw, rank, fit_secs, G


# ----------------------------------------------------------------------------- bước 4
class Ranking:
    """Thứ tự xếp hạng của một mô hình, tính sẵn để bootstrap chỉ cần đổi trọng số."""

    def __init__(self, score, y, t, g):
        self.order = np.argsort(-score, kind="stable")
        s = score[self.order]
        # chỉ giữ điểm cuối của mỗi nhóm điểm bằng nhau (xử lý hòa hạng)
        self.ends = np.r_[np.flatnonzero(s[1:] != s[:-1]), len(s) - 1]
        self.y = y[self.order]
        self.t = t[self.order]
        self.g = g[self.order]  # pseudo-outcome AIPW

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

    def curve_dr(self, w):
        """Đường Qini hiệu chỉnh: Q_DR(phi) = tổng w*Gamma trong phần được nhắm / tổng w."""
        w = w[self.order]
        n = np.cumsum(w)[self.ends]
        q = np.cumsum(w * self.g)[self.ends] / n[-1]
        return np.r_[0.0, n / n[-1]], np.r_[0.0, q]

    def qini_dr(self, w):
        x, q = self.curve_dr(w)
        return np.trapezoid(q, x) - 0.5 * q[-1]


def uplift_top(top, y, t, w):
    wt, wc = w * t * top, w * (1 - t) * top
    return wt @ y / wt.sum() - wc @ y / wc.sum()


def uplift_top_dr(top, g, w):
    wt = w * top
    return wt @ g / wt.sum()


METRICS = ["qini", "uplift_top30", "qini_dr", "uplift_top30_dr"]  # thô (2 cột đầu) và hiệu chỉnh AIPW


def evaluate(rank, fold, T, Y, G, groups=None):
    """groups (household_key) + C.BOOTSTRAP_THEO_HO: bootstrap lấy mẫu lại theo hộ; không có thì theo dòng."""
    n = len(Y)
    ones = np.ones(n)
    rankings = {m: Ranking(rank[m], Y, T, G) for m in MODELS}
    tops = {m: (rank[m] > 1 - TOP).astype(float) for m in MODELS}

    def metrics(m, w):  # theo thứ tự METRICS
        r, top = rankings[m], tops[m]
        return r.qini(w), uplift_top(top, Y, T, w), r.qini_dr(w), uplift_top_dr(top, G, w)

    point = {m: metrics(m, ones) for m in MODELS}

    print("  Qini theo từng fold (thứ hạng trong fold), thô | hiệu chỉnh AIPW:")
    fold_qini, fold_qini_dr = {}, {}
    for m in MODELS:
        rk = [Ranking(rank[m][fold == k], Y[fold == k], T[fold == k], G[fold == k]) for k in range(N_FOLDS)]
        fold_qini[m] = np.array([r.qini(np.ones(len(r.y))) for r in rk])
        fold_qini_dr[m] = np.array([r.qini_dr(np.ones(len(r.y))) for r in rk])
        print(f"    {m:15s} " + "  ".join(f"{v:+.4f}" for v in fold_qini[m]) + "  |  "
              + "  ".join(f"{v:+.4f}" for v in fold_qini_dr[m]))

    # bootstrap: cùng một mẫu lặp lại cho mọi mô hình và mọi chỉ số
    theo_ho = groups is not None and C.BOOTSTRAP_THEO_HO
    if theo_ho:  # mỗi lần rút H hộ có hoàn lại; trọng số của một dòng = số lần hộ của nó được rút
        code, uniq = pd.factorize(groups)
        H = len(uniq)
    rng = np.random.default_rng(SEED)
    boot = np.empty((N_BOOT, len(MODELS), len(METRICS)))
    t0 = time.time()
    for b in range(N_BOOT):
        if theo_ho:
            w = np.bincount(rng.integers(0, H, H), minlength=H)[code].astype(float)
        else:
            w = np.bincount(rng.integers(0, n, n), minlength=n).astype(float)
        for j, m in enumerate(MODELS):
            boot[b, j] = metrics(m, w)
    print(f"  Bootstrap {N_BOOT} lần theo {'hộ' if theo_ho else 'dòng'} xong sau {time.time() - t0:.0f} giây")

    def row(name, pt, bs):  # pt: điểm ước lượng theo METRICS, bs: (N_BOOT, len(METRICS))
        r = dict(model=name)
        for i, c in enumerate(METRICS):
            lo, hi = np.percentile(bs[:, i], [2.5, 97.5])
            r.update({c: pt[i], f"{c}_ci_low": lo, f"{c}_ci_high": hi})
        return r

    rows = [dict(row(m, point[m], boot[:, j]), boot_share_gt_0=np.nan, boot_share_dr_gt_0=np.nan)
            for j, m in enumerate(MODELS)]
    ix, idr = MODELS.index(X_L), MODELS.index(DR_L)
    diff = boot[:, idr] - boot[:, ix]
    rows.append(dict(row("DR - X", np.subtract(point[DR_L], point[X_L]), diff),
                     boot_share_gt_0=(diff[:, 0] > 0).mean(),      # Qini thô (DR) > Qini thô (X)
                     boot_share_dr_gt_0=(diff[:, 2] > 0).mean()))  # Qini hiệu chỉnh (DR) > (X)
    curves = {m: rankings[m].curve(ones) for m in MODELS}
    curves_dr = {m: rankings[m].curve_dr(ones) for m in MODELS}
    return pd.DataFrame(rows), curves, curves_dr, fold_qini, fold_qini_dr


# ----------------------------------------------------------------------------- PROMETHEE
# Từ 19/12/2026 các tiêu chí dùng bản hiệu chỉnh AIPW (bản thô bị thiên lệch trên dữ liệu quan sát;
# vẫn còn trong results.csv để tham khảo).
CRITERIA_INFO = [  # (cột, mô tả, hướng, đơn vị)
    ("qini_dr", "Hệ số Qini hiệu chỉnh AIPW trên toàn bộ dự đoán out-of-fold", "max", "USD/tuần"),
    ("uplift_top10_dr", "Uplift hiệu chỉnh AIPW trong 10% cặp xếp cao nhất", "max", "USD/tuần"),
    ("uplift_top30_dr", "Uplift hiệu chỉnh AIPW trong 30% cặp xếp cao nhất", "max", "USD/tuần"),
    ("qini_dr_ci_width", "Độ rộng KTC 95% bootstrap của Qini hiệu chỉnh (độ chính xác ước lượng)", "min", "USD/tuần"),
    ("qini_dr_fold_std", "Độ lệch chuẩn Qini hiệu chỉnh giữa 5 fold (độ ổn định)", "min", "USD/tuần"),
    ("fit_seconds_per_fold", "Thời gian huấn luyện + dự đoán trung bình mỗi fold", "min", "giây"),
]


def decision_matrix(results, fold_qini_dr, fit_secs, rank, G) -> pd.DataFrame:
    """Ma trận quyết định cho PROMETHEE: phương án = mô hình, cột = tiêu chí."""
    res = results.set_index("model")
    ones = np.ones(len(G))
    rows = []
    for m in MODELS:
        rows.append(dict(
            model=m,
            qini_dr=res.loc[m, "qini_dr"],
            uplift_top10_dr=uplift_top_dr((rank[m] > 0.9).astype(float), G, ones),
            uplift_top30_dr=res.loc[m, "uplift_top30_dr"],
            qini_dr_ci_width=res.loc[m, "qini_dr_ci_high"] - res.loc[m, "qini_dr_ci_low"],
            qini_dr_fold_std=fold_qini_dr[m].std(ddof=1),
            fit_seconds_per_fold=float(np.mean(fit_secs[m])),
        ))
    return pd.DataFrame(rows)


def plot_qini(curves, qini, ate, path, title, ylabel, baseline_label):
    grid = np.linspace(0, 1, 1001)
    style = {  # 3 mô hình chính: bảng màu đã kiểm tra mù màu; mốc ngẫu nhiên: xám trung tính
        X_L: dict(color="#257de0", lw=2, zorder=4),
        DR_L: dict(color="#f47230", lw=2, zorder=5),
        RESP: dict(color="#00b894", lw=2, zorder=3),
        RAND: dict(color="#9c9c9c", lw=1.5, zorder=2),
    }
    ink, ink2, hair = "#191919", "#666666", "#e6e6e6"

    fig, ax = plt.subplots(figsize=(8.5, 5.4), dpi=200)
    ax.plot([0, 100], [0, ate], ls=(0, (4, 3)), lw=1, color=ink2, zorder=1, label=baseline_label)
    ys = {}
    for m in MODELS:
        x, q = curves[m]
        ys[m] = np.interp(grid, x, q)  # USD/tuần (X5: x 100 thành %)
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
    ax.set_xlabel("Tỷ lệ cặp (hộ, chiến dịch) được nhắm, xếp theo điểm giảm dần (%)", color=ink)
    ax.set_ylabel(ylabel, color=ink)
    ax.set_title(title, loc="left", color=ink, fontsize=11)
    ax.grid(axis="y", color=hair, lw=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bdbdbd")
    ax.tick_params(colors=ink2, labelsize=8.5)
    ax.legend(loc="best", frameon=True, framealpha=0.9, edgecolor="none", fontsize=8.5, labelcolor=ink)
    fig.tight_layout()
    fig.savefig(path, facecolor="white")
    plt.close(fig)


# ----------------------------------------------------------------------------- main
def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--toan-bo", action="store_true",
                    help="mốc so sánh: mọi chiến dịch, không cắt propensity, min_propensity 0,02; chỉ ghi "
                         "results_toan_bo.csv và hình *_toan_bo.png (không ghi hh_uplift, promethee_matrix)")
    a = ap.parse_args()
    if a.toan_bo:
        loai_cd, cat_e, min_prop, duoi, mo_ta = None, None, MIN_PROP_TOAN_BO, "_toan_bo", "mốc: mọi chiến dịch"
    else:
        loai_cd, cat_e, min_prop, duoi = C.UPLIFT_LOAI_CD, C.UPLIFT_CAT_E, C.UPLIFT_MIN_PROPENSITY, ""
        mo_ta = "phương án chính: " + ", ".join(loai_cd or ["mọi chiến dịch"]) + \
                (f", propensity trong [{cat_e}; {1 - cat_e:.2f}]" if cat_e is not None else "")

    t_start = time.time()
    tao_thu_muc()
    ids, X, T, Y, feat_cols, score = load_data()
    print(f"Dữ liệu gốc: {len(Y):,} cặp (hộ, chiến dịch) x {len(feat_cols)} đặc trưng, Y = {OUTCOME}, "
          f"T=1 {T.mean():.2%}")
    print(f"Đặc trưng: {feat_cols}")

    print(f"\n== CHỌN MẪU ({mo_ta}) ==")
    keep, e_model = chon_mau(ids, X, T, Y, feat_cols, loai_cd, cat_e)
    ids, X, T, Y = ids[keep].reset_index(drop=True), X[keep], T[keep], Y[keep]
    groups = ids["household_key"].to_numpy()
    ate = Y[T == 1].mean() - Y[T == 0].mean()
    print(f"  Mẫu dùng: {len(Y):,} cặp, {len(np.unique(groups)):,} hộ, {ids['CAMPAIGN'].nunique()} chiến dịch, "
          f"T=1 {T.mean():.2%}, chênh lệch thô T1 - T0 = {ate:+.4f}; min_propensity = {min_prop}")

    print("\n== BƯỚC 3: huấn luyện 5 fold, dự đoán out-of-fold ==")
    fold, raw, rank, fit_secs, G = cross_fit(X, T, Y, groups, min_prop)
    ate_dr = G.mean()
    print(f"  ATE hiệu chỉnh AIPW = {ate_dr:+.4f} USD/tuần (so với chênh lệch thô {ate:+.4f})")
    for m in [X_L, DR_L]:
        p = raw[m]
        print(f"  {m:11s}: uplift TB {p.mean():+.4f}, trung vị {np.median(p):+.4f}, "
              f"[p5, p95] = [{np.percentile(p, 5):+.4f}, {np.percentile(p, 95):+.4f}], "
              f"tỷ lệ âm {np.mean(p < 0):.1%}")
    sp = pd.Series(rank[X_L]).corr(pd.Series(rank[DR_L]))
    print(f"  Tương quan thứ hạng (Spearman) X vs DR: {sp:.3f}")

    if not a.toan_bo:
        ids.assign(fold=fold, uplift_x=raw[X_L], uplift_dr=raw[DR_L]) \
            .to_csv(DATA_HO / "predictions_pairs.csv", index=False)  # có household_key -> chỉ local

    print("\n== BƯỚC 4: Qini, uplift top 30% (thô và hiệu chỉnh AIPW), bootstrap ==")
    results, curves, curves_dr, fold_qini, fold_qini_dr = evaluate(rank, fold, T, Y, G, groups)
    results.round(6).to_csv(DATA_PROCESSED / f"results{duoi}.csv", index=False)
    FIGURES.mkdir(parents=True, exist_ok=True)
    res = results.set_index("model")
    so_cap = f"{len(Y):,}".replace(",", ".")
    tieu_de = f"Dunnhumby\n{mo_ta}\n{so_cap} cặp hộ-chiến dịch, out-of-fold, 5 fold theo hộ"
    plot_qini(curves, res["qini"], ate, FIGURES / f"qini{duoi}.png",
              title=f"Đường Qini thô (chưa hiệu chỉnh) - {tieu_de}",
              ylabel="Chi tiêu tăng thêm cộng dồn\n(USD/tuần, chia cho số cặp nhóm T)",
              baseline_label="Đường cơ sở ngẫu nhiên (lý thuyết)")
    plot_qini(curves_dr, res["qini_dr"], ate_dr, FIGURES / f"qini_dr{duoi}.png",
              title=f"Đường Qini hiệu chỉnh AIPW - {tieu_de}",
              ylabel="Chi tiêu tăng thêm cộng dồn, hiệu chỉnh AIPW\n(USD/tuần, chia cho tổng số cặp)",
              baseline_label="Đường cơ sở ngẫu nhiên (lý thuyết, đến ATE AIPW)")

    print(f"\n  Chênh lệch thô T1 - T0 = {ate:+.3f}, ATE hiệu chỉnh AIPW = {ate_dr:+.3f} (USD/tuần)")
    for kieu, q, u in [("THÔ (chưa hiệu chỉnh, chỉ tham khảo)", "qini", "uplift_top30"),
                       ("HIỆU CHỈNH AIPW", "qini_dr", "uplift_top30_dr")]:
        print(f"  -- {kieu}")
        print(f"  {'Mô hình':15s} {'Qini [KTC 95%]':>30s}   {'Uplift top 30% [KTC 95%]':>32s}")
        for r in results.itertuples():
            print(f"  {r.model:15s} {getattr(r, q):+.5f} [{getattr(r, q + '_ci_low'):+.5f}, "
                  f"{getattr(r, q + '_ci_high'):+.5f}]   {getattr(r, u):+.3f} "
                  f"[{getattr(r, u + '_ci_low'):+.3f}, {getattr(r, u + '_ci_high'):+.3f}]")
    last = results.iloc[-1]
    print(f"  Tỷ lệ mẫu bootstrap có Qini(DR) > Qini(X): thô {last['boot_share_gt_0']:.1%}, "
          f"hiệu chỉnh {last['boot_share_dr_gt_0']:.1%}")

    if a.toan_bo:
        print(f"\nĐã lưu results_toan_bo.csv, qini_toan_bo.png, qini_dr_toan_bo.png "
              f"(tổng {time.time() - t_start:.0f} giây)")
        return

    crit = decision_matrix(results, fold_qini_dr, fit_secs, rank, G)
    crit.round(6).to_csv(DATA_PROCESSED / "promethee_matrix.csv", index=False)
    pd.DataFrame(CRITERIA_INFO, columns=["tieu_chi", "mo_ta", "huong", "don_vi"]) \
        .to_csv(DATA_PROCESSED / "promethee_criteria.csv", index=False, encoding="utf-8-sig")
    print("\n== Ma trận quyết định cho PROMETHEE ==")
    with pd.option_context("display.width", 200, "display.max_columns", None):
        print(crit.round(5).to_string(index=False))
    print("  Hướng: " + ", ".join(f"{c}={d}" for c, _, d, _ in CRITERIA_INFO))

    print("\n== BƯỚC 4b: fit trên mẫu đã chọn, uplift cho từng hộ tại ngày ref (chiến dịch giả định) ==")
    X_score = score[feat_cols].to_numpy(dtype=float)
    up = fit_full_predict(X, T, Y, X_score, min_prop)
    hh = pd.DataFrame({"household_key": score["household_key"], "uplift_x": up[X_L], "uplift_dr": up[DR_L]})
    if e_model is not None:  # hộ ngoài vùng overlap: uplift vẫn chấm nhưng là ngoại suy (phần B, C chưa dùng cột này)
        hh["e_score"] = e_model.predict_proba(X_score)[:, 1]
        hh["trong_overlap"] = hh["e_score"].between(cat_e, 1 - cat_e)
        print(f"  Hộ có propensity (chiến dịch giả định) trong [{cat_e}, {1 - cat_e}]: "
              f"{hh['trong_overlap'].sum():,} / {len(hh):,} ({hh['trong_overlap'].mean():.1%})")
    hh.to_csv(DATA_HO / "hh_uplift.csv", index=False)  # có household_key -> chỉ local
    for m, c in [(X_L, "uplift_x"), (DR_L, "uplift_dr")]:
        p = hh[c]
        print(f"  {m:11s}: {len(p):,} hộ, uplift TB {p.mean():+.3f} USD/tuần, trung vị {p.median():+.3f}, "
              f"tỷ lệ > 0: {(p > 0).mean():.1%}")
    print(f"  Spearman X vs DR (từng hộ): {hh.uplift_x.corr(hh.uplift_dr, method='spearman'):.3f}")
    print(f"\nĐã lưu results.csv, qini.png, qini_dr.png, promethee_matrix.csv, promethee_criteria.csv, "
          f"ho/predictions_pairs.csv, ho/hh_uplift.csv (tổng {time.time() - t_start:.0f} giây)")


if __name__ == "__main__":
    main()
