# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""'Why does silicon fail?' Study features vs silicon-human gaps.

Each target spec may carry:
  features:         codes from coder 1 (objective + judgement features)
  features_coder2:  independent codes from coder 2 (judgement features only)

After scoring, each feature is tested as a moderator of
  gap   = silicon_d - rep_effect_d   (random-effects meta-regression)
  error = |p_replicate - replicated| (OLS)
with Holm correction across features. Pre-specified, secondary.
"""

from __future__ import annotations

import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as st

from .targets import Target
from .util import CONFIG_DIR, load_yaml


def load_scheme(path: Path | None = None) -> dict:
    p = path or CONFIG_DIR / "features.yaml"
    return load_yaml(p) if p.exists() else {"features": {}, "analysis": {}}


def validate_features(targets: list[Target], scheme: dict) -> list[str]:
    errs = []
    feats = scheme.get("features", {})
    for t in targets:
        for block in ("features", "features_coder2"):
            codes = t.raw.get(block) or {}
            for k, v in codes.items():
                if k not in feats:
                    errs.append(f"{t.id}: unknown feature '{k}' in {block}")
                    continue
                f = feats[k]
                if v is None:
                    continue
                if f["type"] in ("categorical", "ordinal") and v not in f["levels"]:
                    errs.append(f"{t.id}: {k}={v!r} not in {f['levels']}")
                if f["type"] == "binary" and v not in (0, 1, True, False):
                    errs.append(f"{t.id}: {k} must be 0/1")
                if f["type"] == "numeric":
                    try:
                        float(v)
                    except (TypeError, ValueError):
                        errs.append(f"{t.id}: {k} must be numeric")
    return errs


def completeness(targets: list[Target], scheme: dict) -> pd.DataFrame:
    rows = []
    for name, f in scheme.get("features", {}).items():
        c1 = sum((t.raw.get("features") or {}).get(name) is not None for t in targets if t.role == "target")
        c2 = sum((t.raw.get("features_coder2") or {}).get(name) is not None for t in targets if t.role == "target")
        rows.append({"feature": name, "kind": f["kind"], "coded_by_coder1": c1,
                     "coded_by_coder2": c2 if f["kind"] == "judgement" else None,
                     "n_targets": sum(t.role == "target" for t in targets)})
    return pd.DataFrame(rows)


def cohen_kappa(a: list, b: list) -> float:
    pairs = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
    if len(pairs) < 2:
        return float("nan")
    cats = sorted({str(x) for p in pairs for x in p})
    n = len(pairs)
    po = sum(str(x) == str(y) for x, y in pairs) / n
    pe = sum((sum(str(x) == c for x, _ in pairs) / n) * (sum(str(y) == c for _, y in pairs) / n) for c in cats)
    return float((po - pe) / (1 - pe)) if pe < 1 else 1.0


def reliability(targets: list[Target], scheme: dict) -> pd.DataFrame:
    rows = []
    for name, f in scheme.get("features", {}).items():
        if f["kind"] != "judgement":
            continue
        a = [(t.raw.get("features") or {}).get(name) for t in targets if t.role == "target"]
        b = [(t.raw.get("features_coder2") or {}).get(name) for t in targets if t.role == "target"]
        n = sum(x is not None and y is not None for x, y in zip(a, b))
        rows.append({"feature": name, "n_double_coded": n, "cohen_kappa": cohen_kappa(a, b),
                     "percent_agree": (sum(str(x) == str(y) for x, y in zip(a, b) if x is not None and y is not None) / n) if n else np.nan})
    return pd.DataFrame(rows)


def _design(df: pd.DataFrame, name: str, f: dict, min_level: int):
    """Return (X columns for this feature, labels) or None if too sparse."""
    x = df[name]
    if f["type"] in ("numeric", "binary") or (f["type"] == "ordinal"):
        v = pd.to_numeric(x, errors="coerce").astype(float)
        if f["type"] == "binary":
            if min(int((v == 1).sum()), int((v == 0).sum())) < min_level:
                return None
        if v.std(ddof=0) == 0 or v.isna().all():
            return None
        return v.to_numpy()[:, None], [name]
    counts = x.value_counts()
    keep = [lv for lv in f["levels"] if counts.get(lv, 0) >= min_level]
    if len(keep) < 2:
        return None
    ref = keep[0]
    cols = [(x == lv).astype(float).to_numpy() for lv in keep[1:]]
    mask_other = ~x.isin(keep)
    X = np.column_stack(cols)
    X[mask_other.to_numpy()] = np.nan
    return X, [f"{name}={lv} (vs {ref})" for lv in keep[1:]]


def meta_regression(y: np.ndarray, v: np.ndarray, X: np.ndarray) -> dict:
    """Mixed-effects meta-regression, method-of-moments tau^2.
    Returns coefficients (excluding intercept), SEs and an omnibus test."""
    k = len(y)
    Xi = np.column_stack([np.ones(k), X])
    p = Xi.shape[1]
    W = np.diag(1 / v)
    XtWX_inv = np.linalg.pinv(Xi.T @ W @ Xi)
    b = XtWX_inv @ Xi.T @ W @ y
    resid = y - Xi @ b
    qe = float(resid @ W @ resid)
    P = W - W @ Xi @ XtWX_inv @ Xi.T @ W
    tr = float(np.trace(P))
    tau2 = max(0.0, (qe - (k - p)) / tr) if tr > 0 else 0.0
    Ws = np.diag(1 / (v + tau2))
    cov = np.linalg.pinv(Xi.T @ Ws @ Xi)
    b = cov @ Xi.T @ Ws @ y
    se = np.sqrt(np.diag(cov))
    bb, cc = b[1:], cov[1:, 1:]
    chi2 = float(bb @ np.linalg.pinv(cc) @ bb)
    return {"coef": bb.tolist(), "se": se[1:].tolist(), "tau2_resid": tau2,
            "omnibus_chi2": chi2, "df": len(bb), "p": float(st.chi2.sf(chi2, len(bb)))}


def ols(y: np.ndarray, X: np.ndarray) -> dict:
    k = len(y)
    Xi = np.column_stack([np.ones(k), X])
    b, *_ = np.linalg.lstsq(Xi, y, rcond=None)
    resid = y - Xi @ b
    dof = max(k - Xi.shape[1], 1)
    s2 = float(resid @ resid) / dof
    cov = s2 * np.linalg.pinv(Xi.T @ Xi)
    bb, cc = b[1:], cov[1:, 1:]
    F = float(bb @ np.linalg.pinv(cc) @ bb) / len(bb)
    return {"coef": bb.tolist(), "se": np.sqrt(np.diag(cov))[1:].tolist(),
            "F": F, "df": len(bb), "p": float(st.f.sf(F, len(bb), dof))}


def holm(pvals: list[float]) -> list[float]:
    idx = [i for i, p in enumerate(pvals) if not math.isnan(p)]
    order = sorted(idx, key=lambda i: pvals[i])
    m = len(order)
    adj = [float("nan")] * len(pvals)
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, min(1.0, (m - rank) * pvals[i]))
        adj[i] = running
    return adj


def moderator_analysis(per_target: pd.DataFrame, targets: list[Target], scheme: dict,
                       crit: str, tau_floor: float) -> tuple[pd.DataFrame, pd.DataFrame]:
    feats = scheme.get("features", {})
    min_level = int(scheme.get("analysis", {}).get("min_targets_per_feature_level", 5))
    fmap = {t.id: (t.raw.get("features") or {}) for t in targets}
    df = per_target.copy()
    for name in feats:
        df[name] = df.target_id.map(lambda i, n=name: fmap.get(i, {}).get(n))
    gap_rows, err_rows = [], []
    have_gap = all(c in df for c in ["silicon_d", "rep_effect_d", "silicon_se", "rep_se"])
    for name, f in feats.items():
        sub = df.dropna(subset=[name])
        if len(sub) < 2 * min_level:
            gap_rows.append({"feature": name, "n": len(sub), "note": "too few coded targets"})
            err_rows.append({"feature": name, "n": len(sub), "note": "too few coded targets"})
            continue
        d = _design(sub, name, f, min_level)
        if d is None:
            gap_rows.append({"feature": name, "n": len(sub), "note": "too little variation"})
            err_rows.append({"feature": name, "n": len(sub), "note": "too little variation"})
            continue
        X, labels = d
        ok = ~np.isnan(X).any(axis=1)
        if have_gap:
            s = sub[ok].dropna(subset=["silicon_d", "rep_effect_d"])
            okg = ok & sub.silicon_d.notna().to_numpy() & sub.rep_effect_d.notna().to_numpy()
            if okg.sum() >= 2 * min_level:
                y = (sub.silicon_d - sub.rep_effect_d).to_numpy(float)[okg]
                v = (sub.silicon_se ** 2 + sub.rep_se ** 2 +
                     np.maximum(sub.get("silicon_tau2", 0).fillna(0), tau_floor ** 2)).to_numpy(float)[okg]
                r = meta_regression(y, v, X[okg])
                gap_rows.append({"feature": name, "n": int(okg.sum()), "terms": "; ".join(labels),
                                 "coef": "; ".join(f"{c:.3f}" for c in r["coef"]),
                                 "se": "; ".join(f"{c:.3f}" for c in r["se"]),
                                 "chi2": r["omnibus_chi2"], "df": r["df"], "p": r["p"]})
        oke = ok & sub.p_replicate.notna().to_numpy() if "p_replicate" in sub else None
        if oke is not None and oke.sum() >= 2 * min_level:
            y = np.abs(sub.p_replicate.to_numpy(float) - sub[crit].to_numpy(float))[oke]
            r = ols(y, X[oke])
            err_rows.append({"feature": name, "n": int(oke.sum()), "terms": "; ".join(labels),
                             "coef": "; ".join(f"{c:.3f}" for c in r["coef"]),
                             "se": "; ".join(f"{c:.3f}" for c in r["se"]),
                             "F": r["F"], "df": r["df"], "p": r["p"]})
    gap, err = pd.DataFrame(gap_rows), pd.DataFrame(err_rows)
    for t in (gap, err):
        if "p" in t:
            t["p_holm"] = holm(t["p"].astype(float).tolist())
    return gap, err
