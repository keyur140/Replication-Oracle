# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Statistics: effect sizes, replication probability, scoring metrics.

All effects are expressed as Cohen's d, signed so that a positive value
is the direction the original study claimed (contrast[0] - contrast[1]).
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
from scipy import stats as st

LOGIT_TO_D = math.sqrt(3) / math.pi


@dataclass
class Effect:
    d: float
    se: float
    p: float
    n_a: int
    n_b: int
    stat: float
    test: str
    mean_a: float
    mean_b: float

    def as_dict(self) -> dict:
        return self.__dict__.copy()


def between_binary(xa: np.ndarray, xb: np.ndarray) -> Effect:
    """Two independent proportions -> log odds ratio -> d (Chinn 2000).
    0.5 continuity correction keeps it finite when a cell is empty."""
    na, nb = len(xa), len(xb)
    a, b = xa.sum(), xb.sum()
    c, dd = na - a, nb - b
    lor = math.log((a + .5) * (dd + .5) / ((c + .5) * (b + .5)))
    se_lor = math.sqrt(1 / (a + .5) + 1 / (b + .5) + 1 / (c + .5) + 1 / (dd + .5))
    # two-proportion z test (pooled) for the p-value
    p_pool = (a + b) / (na + nb)
    se0 = math.sqrt(max(p_pool * (1 - p_pool) * (1 / na + 1 / nb), 1e-12))
    z = (a / na - b / nb) / se0
    p = 2 * st.norm.sf(abs(z))
    return Effect(lor * LOGIT_TO_D, se_lor * LOGIT_TO_D, float(p), na, nb, float(z),
                  "two_proportion_z", float(a / na), float(b / nb))


D_CAP = 10.0   # largest |d| a cell can have before the small-sample correction


def _cap(d: float) -> float:
    """When almost every answer is the same number the SD is close to zero and d has no
    meaning (values in the hundreds). The cap that applied at SD = 0 applies there too
    (Amendment 1)."""
    return max(-D_CAP, min(D_CAP, d))


def between_continuous(xa: np.ndarray, xb: np.ndarray) -> Effect:
    """Hedges' g with Welch's t-test p-value."""
    na, nb = len(xa), len(xb)
    ma, mb = xa.mean(), xb.mean()
    va, vb = xa.var(ddof=1), xb.var(ddof=1)
    sp = math.sqrt(((na - 1) * va + (nb - 1) * vb) / (na + nb - 2))
    if sp == 0:
        d = 0.0 if ma == mb else math.copysign(D_CAP, ma - mb)  # degenerate: cap
    else:
        d = _cap((ma - mb) / sp)
    j = 1 - 3 / (4 * (na + nb) - 9)
    g = d * j
    se = math.sqrt((na + nb) / (na * nb) + g ** 2 / (2 * (na + nb)))
    if va == 0 and vb == 0:
        t, p = (0.0, 1.0) if ma == mb else (math.copysign(1e6, ma - mb), 0.0)
    else:
        t, p = st.ttest_ind(xa, xb, equal_var=False)
    return Effect(float(g), float(se), float(p), na, nb, float(t), "welch_t", float(ma), float(mb))


def within(diff: np.ndarray, mean_a: float, mean_b: float) -> Effect:
    """Paired design: d_z = mean(diff) / sd(diff), paired t-test."""
    n = len(diff)
    sd = diff.std(ddof=1)
    if sd == 0:
        dz = 0.0 if diff.mean() == 0 else math.copysign(D_CAP, diff.mean())
        t, p = (0.0, 1.0) if diff.mean() == 0 else (math.copysign(1e6, diff.mean()), 0.0)
    else:
        dz = _cap(diff.mean() / sd)
        t, p = st.ttest_1samp(diff, 0.0)
    se = math.sqrt(1 / n + dz ** 2 / (2 * n))
    return Effect(float(dz), float(se), float(p), n, n, float(t), "paired_t", mean_a, mean_b)


def one_sample(x: np.ndarray, reference: float, sign: float) -> Effect:
    """One-sample design: d = sign * (mean(x) - reference) / sd(x), one-sample t-test.
    `sign` is +1 when the original claimed a mean above the reference, -1 when below,
    so a positive d always means "in the original direction"."""
    e = within(sign * (x - reference), float(x.mean()), float(reference))
    return Effect(e.d, e.se, e.p, e.n_a, e.n_b, e.stat, "one_sample_t", e.mean_a, e.mean_b)


def one_sample_binary(x: np.ndarray, reference: float, sign: float) -> Effect:
    """One-sample design with a choice outcome: the share choosing the coded option is
    tested against a fixed proportion (for example 0.5). d is the difference in log odds,
    logit(p_hat) - logit(reference), converted with sqrt(3)/pi (Chinn 2000), the same
    conversion `between_binary` uses; 0.5 continuity correction keeps it finite.
    p-value: exact two-sided binomial test. `sign` is +1 when the original claimed a share
    above the reference, -1 when below, so a positive d means "in the original direction"."""
    n = len(x)
    a = float(x.sum())
    ref = float(reference)
    lo = math.log((a + .5) / (n - a + .5)) - math.log(ref / (1 - ref))
    se = math.sqrt(1 / (a + .5) + 1 / (n - a + .5))
    p = st.binomtest(int(round(a)), n, ref, alternative="two-sided").pvalue
    z = (a / n - ref) / math.sqrt(ref * (1 - ref) / n)
    return Effect(float(sign * lo * LOGIT_TO_D), float(se * LOGIT_TO_D), float(p), n, n,
                  float(sign * z), "one_sample_binomial", float(a / n), ref)


# ---------------------------------------------------------------------
# Standard errors for the human replication and the original study
# ---------------------------------------------------------------------
def se_d_design(n_per_condition: float, design: str) -> float:
    n = float(n_per_condition)
    return math.sqrt(2 / n) if design == "between" else math.sqrt(1 / n)


def d_from_p(p: float, n_total: float, design: str) -> float:
    """Effect size implied by a two-sided p-value and total N alone
    (this is all the p-value+N baseline is allowed to see)."""
    z = st.norm.isf(max(min(p, 1 - 1e-12), 1e-300) / 2)
    n_cond = n_total / 2 if design == "between" else n_total
    return z * se_d_design(n_cond, design)


# ---------------------------------------------------------------------
# Replication probability ("assurance")
# ---------------------------------------------------------------------
def assurance(d_hat: float, var_hat: float, se_rep: float, alpha: float = 0.05) -> float:
    """P(replication is significant in the original direction).

    The true effect is uncertain: delta ~ N(d_hat, var_hat). The
    replication estimate is d_rep ~ N(delta, se_rep^2). Success means
    d_rep / se_rep > z_(1-alpha/2). Integrating over delta gives a
    closed form. With var_hat = 0 this is ordinary power.
    """
    z = st.norm.isf(alpha / 2)
    return float(st.norm.cdf((d_hat - z * se_rep) / math.sqrt(se_rep ** 2 + var_hat)))


def random_effects(ds: np.ndarray, ses: np.ndarray) -> tuple[float, float, float]:
    """DerSimonian-Laird pooling across model x prompt cells.
    Returns (mean, se_of_mean, tau2)."""
    k = len(ds)
    w = 1 / ses ** 2
    m_fe = np.sum(w * ds) / np.sum(w)
    q = np.sum(w * (ds - m_fe) ** 2)
    c = np.sum(w) - np.sum(w ** 2) / np.sum(w)
    tau2 = max(0.0, (q - (k - 1)) / c) if k > 1 and c > 0 else 0.0
    wr = 1 / (ses ** 2 + tau2)
    m = float(np.sum(wr * ds) / np.sum(wr))
    se = float(math.sqrt(1 / np.sum(wr)))
    return m, se, float(tau2)


# ---------------------------------------------------------------------
# Scoring metrics
# ---------------------------------------------------------------------
def brier(p: np.ndarray, y: np.ndarray) -> float:
    return float(np.mean((p - y) ** 2))


def log_loss(p: np.ndarray, y: np.ndarray, eps: float = 1e-6) -> float:
    p = np.clip(p, eps, 1 - eps)
    return float(-np.mean(y * np.log(p) + (1 - y) * np.log(1 - p)))


def auc(p: np.ndarray, y: np.ndarray) -> float:
    pos, neg = p[y == 1], p[y == 0]
    if len(pos) == 0 or len(neg) == 0:
        return float("nan")
    ranks = st.rankdata(np.concatenate([pos, neg]))
    return float((ranks[:len(pos)].sum() - len(pos) * (len(pos) + 1) / 2) / (len(pos) * len(neg)))


def logistic_fit(X: np.ndarray, y: np.ndarray, l2: float = 1e-6, iters: int = 100) -> np.ndarray:
    """Plain Newton-Raphson logistic regression (intercept added)."""
    X1 = np.column_stack([np.ones(len(X)), X])
    beta = np.zeros(X1.shape[1])
    for _ in range(iters):
        eta = np.clip(X1 @ beta, -30, 30)
        mu = 1 / (1 + np.exp(-eta))
        W = mu * (1 - mu)
        H = X1.T @ (X1 * W[:, None]) + l2 * np.eye(X1.shape[1])
        g = X1.T @ (y - mu) - l2 * beta
        step = np.linalg.solve(H, g)
        beta = beta + step
        if np.max(np.abs(step)) < 1e-8:
            break
    return beta


def calibration(p: np.ndarray, y: np.ndarray) -> tuple[float, float]:
    """Calibration intercept and slope: logit(P(y)) = a + b * logit(p).
    Perfect calibration: a = 0, b = 1."""
    lp = np.log(np.clip(p, 1e-4, 1 - 1e-4) / (1 - np.clip(p, 1e-4, 1 - 1e-4)))
    if len(np.unique(y)) < 2:
        return float("nan"), float("nan")
    b = logistic_fit(lp[:, None], y)
    return float(b[0]), float(b[1])


def bootstrap_diff(metric, p1: np.ndarray, p2: np.ndarray, y: np.ndarray, reps: int, seed: int):
    """Paired bootstrap over targets of metric(p1) - metric(p2).
    Returns (observed, ci_low, ci_high, one-sided p that p1 is not better).
    For Brier and log loss, lower is better, so 'better' = diff < 0."""
    rng = np.random.default_rng(seed)
    n = len(y)
    obs = metric(p1, y) - metric(p2, y)
    diffs = np.empty(reps)
    for i in range(reps):
        idx = rng.integers(0, n, n)
        diffs[i] = metric(p1[idx], y[idx]) - metric(p2[idx], y[idx])
    lo, hi = np.percentile(diffs, [2.5, 97.5])
    p_one = float((np.sum(diffs >= 0) + 1) / (reps + 1))
    return float(obs), float(lo), float(hi), p_one


def logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-4, 1 - 1e-4)
    return np.log(p / (1 - p))


def _loglik(X: np.ndarray, y: np.ndarray, beta: np.ndarray) -> float:
    X1 = np.column_stack([np.ones(len(y)), X])
    p = np.clip(1 / (1 + np.exp(-np.clip(X1 @ beta, -30, 30))), 1e-12, 1 - 1e-12)
    return float(np.sum(y * np.log(p) + (1 - y) * np.log(1 - p)))


def _firth_fit(X1: np.ndarray, y: np.ndarray, free: np.ndarray | None = None,
               iters: int = 200) -> tuple[np.ndarray, float]:
    """Firth (1993) penalised logistic regression, X1 includes the intercept.
    Penalty: 0.5 * log det(X1' W X1) on the FULL design (as in R logistf),
    so a constrained fit (some coefficients fixed at 0 via `free`) gives the
    penalised likelihood-ratio test of Heinze & Schemper (2002)."""
    k = X1.shape[1]
    free = np.ones(k, bool) if free is None else free
    beta = np.zeros(k)

    def pll(b):
        mu = 1 / (1 + np.exp(-np.clip(X1 @ b, -30, 30)))
        mu = np.clip(mu, 1e-12, 1 - 1e-12)
        info = X1.T @ (X1 * (mu * (1 - mu))[:, None])
        sign, logdet = np.linalg.slogdet(info)
        return float(np.sum(y * np.log(mu) + (1 - y) * np.log(1 - mu)) + 0.5 * logdet), mu, info

    cur, mu, info = pll(beta)
    for _ in range(iters):
        W = mu * (1 - mu)
        inv = np.linalg.pinv(info)
        A = X1 * np.sqrt(W)[:, None]
        h = np.einsum("ij,jk,ik->i", A, inv, A)
        U = X1.T @ (y - mu + h * (0.5 - mu))
        step = np.zeros(k)
        step[free] = np.linalg.solve(info[np.ix_(free, free)], U[free])
        step = np.clip(step, -5, 5)
        t = 1.0
        while t > 1e-4:
            nb = beta + t * step
            val, nmu, ninfo = pll(nb)
            if val >= cur - 1e-12:
                break
            t /= 2
        beta, cur, mu, info = nb, val, nmu, ninfo
        if np.max(np.abs(t * step)) < 1e-9:
            break
    return beta, cur


def separation_detected(X: np.ndarray, y: np.ndarray) -> bool:
    """Complete or quasi-complete separation in an ML logistic fit: the
    coefficients run away and fitted probabilities reach 0 or 1."""
    b = logistic_fit(X, y, l2=0.0, iters=60)
    X1 = np.column_stack([np.ones(len(y)), X])
    mu = 1 / (1 + np.exp(-np.clip(X1 @ b, -30, 30)))
    extreme = (mu < 1e-6) | (mu > 1 - 1e-6)
    return bool(np.max(np.abs(b)) > 15 or (extreme.any() and np.all((mu > 0.5) == (y > 0.5))))


def incremental_validity(p_new: np.ndarray, p_base: np.ndarray, y: np.ndarray,
                         separation_fallback: str = "firth") -> dict:
    """Does p_new carry information beyond p_base?
    Logistic regression y ~ logit(p_base) + logit(p_new); one-sided
    likelihood-ratio test that the p_new coefficient is > 0.
    If the ML fit shows separation and separation_fallback == "firth"
    (decision Q21), the Firth-penalised LR test is used instead."""
    Xb = logit(p_base)[:, None]
    Xf = np.column_stack([logit(p_base), logit(p_new)])
    sep = separation_detected(Xf, y)
    if sep and separation_fallback == "firth":
        X1 = np.column_stack([np.ones(len(y)), Xf])
        bf, pf = _firth_fit(X1, y)
        _, p0 = _firth_fit(X1, y, free=np.array([True, True, False]))
        lr = 2 * (pf - p0)
        method = "firth"
    else:
        bb, bf = logistic_fit(Xb, y), logistic_fit(Xf, y)
        lr = 2 * (_loglik(Xf, y, bf) - _loglik(Xb, y, bb))
        method = "ml"
    p_two = float(st.chi2.sf(max(lr, 0.0), 1))
    p_one = p_two / 2 if bf[2] > 0 else 1 - p_two / 2
    return {"coef_new": float(bf[2]), "coef_base": float(bf[1]), "lr_stat": float(lr), "p_one_sided": p_one,
            "method": method, "separation": sep}