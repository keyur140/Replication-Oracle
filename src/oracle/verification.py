# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Triple verification of a run (idea carried over from MEWS).

Layer 1  Provenance: every sampled response record is rebuilt from the
         target files and the master seed: same persona, same condition,
         same prompt (SHA-256), same call seed, and the prompt passes the
         leak scan.
Layer 2  Independent recomputation: pooled effects, forecast
         probabilities and scores are recomputed with DIFFERENT code
         (numerical integration, SciPy/statsmodels/scikit-learn where
         installed) and compared with the pipeline's numbers.
Layer 3  Re-execution: the whole analysis is re-run from the raw replies
         in a fresh folder and must give the same predictions.

`python oracle.py verify-run --run RUN` writes verification/verify_<tag>.json
and exits non-zero if any check fails.
"""

from __future__ import annotations

import logging
import math
import shutil
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import integrate, optimize
from scipy import stats as st

from . import stats as S
from .config import StudyConfig
from .guards import scan_messages
from .personas import assign_condition, sample_persona
from .prompts import build_messages, within_order
from .runlog import is_frozen
from .simulate import responses_path
from .targets import Target
from .util import derive_seed, read_jsonl, sha256_text, utc_now, write_json

log = logging.getLogger("oracle")
TOL = 1e-6


def _check(name: str, ok: bool, detail: str = "") -> dict:
    return {"check": name, "passed": bool(ok), "detail": detail}


# ------------------------------------------------------------------ layer 1
def layer1_provenance(cfg: StudyConfig, targets: list[Target], rdir: Path, tag: str = "",
                      per_cell: int = 25) -> list[dict]:
    out = []
    n_rec = n_bad = n_leak = 0
    bad_examples = []
    for t in targets:
        for m in cfg.enabled_models():
            for style in cfg.prompt_styles:
                recs = list(read_jsonl(responses_path(rdir, t.id, m.id, style, tag)))
                if not recs:
                    continue
                step = max(1, len(recs) // per_cell)
                for r in recs[::step][:per_cell]:
                    n_rec += 1
                    idx = int(r["index"])
                    persona = sample_persona(cfg.master_seed, t.id, idx, t.population)
                    conds = ([assign_condition(cfg.master_seed, t.id, idx, t.condition_ids)]
                             if t.design_type != "within" else within_order(cfg.master_seed, t, idx))
                    msgs, _ = build_messages(style, t, persona, conds)
                    problems = []
                    if persona.as_dict() != r.get("persona"):
                        problems.append("persona")
                    if conds != r.get("conditions_shown"):
                        problems.append("conditions")
                    if sha256_text(repr(msgs)) != r.get("prompt_sha256"):
                        problems.append("prompt_sha256")
                    for a in r.get("attempts", []):
                        want = derive_seed(cfg.master_seed, "call", t.id, m.id, style, idx, a["attempt"], tag)
                        if a.get("seed") != want:
                            problems.append("call_seed")
                            break
                    if scan_messages(msgs, t):
                        n_leak += 1
                    if problems:
                        n_bad += 1
                        if len(bad_examples) < 5:
                            bad_examples.append(f"{t.id}/{m.id}/{style}#{idx}: {problems}")
    out.append(_check("V1.1 records rebuild from targets + seed (persona, condition, prompt hash, call seed)",
                      n_bad == 0 and n_rec > 0, f"{n_rec} records sampled, {n_bad} mismatched {bad_examples}"))
    out.append(_check("V1.2 every sampled prompt passes the leak scan", n_leak == 0, f"{n_leak} with leak terms"))
    out.append(layer1_hosts(cfg, targets, rdir, tag))
    return out


def layer1_hosts(cfg: StudyConfig, targets: list[Target], rdir: Path, tag: str = "") -> dict:
    """Every reply of a model that is pinned to one host came from that host (Amendment 1).
    Reads all replies, not a sample."""
    seen, bad = {}, {}
    for m in cfg.enabled_models():
        if not m.extra.get("host_name"):
            continue
        hosts = {a.get("host") for t in targets for style in cfg.prompt_styles
                 for r in read_jsonl(responses_path(rdir, t.id, m.id, style, tag))
                 for a in r.get("attempts", []) if not a.get("error")}
        seen[m.id] = sorted(map(str, hosts))
        if hosts - {m.extra["host_name"]}:
            bad[m.id] = seen[m.id]
    return _check("V1.3 every reply of a host-pinned model came from its pinned host", not bad,
                  f"hosts seen {seen}" if seen else "no host-pinned model in this run")


# ------------------------------------------------------------------ layer 2
def _dl_independent(d: np.ndarray, se: np.ndarray) -> tuple[float, float, float]:
    """DerSimonian-Laird written a second way (statsmodels if installed)."""
    try:
        from statsmodels.stats.meta_analysis import combine_effects
        r = combine_effects(d, se ** 2, method_re="dl")
        return float(r.mean_effect_re), float(r.sd_eff_w_re), float(r.tau2)
    except Exception:  # noqa: BLE001
        v = se ** 2
        w = np.reciprocal(v)
        fe = np.average(d, weights=w)
        q = float(w @ (d - fe) ** 2)
        tau2 = max(0.0, (q - (len(d) - 1)) / (w.sum() - (w ** 2).sum() / w.sum())) if len(d) > 1 else 0.0
        wr = np.reciprocal(v + tau2)
        return float(np.average(d, weights=wr)), float(wr.sum() ** -0.5), float(tau2)


def _assurance_numeric(m: float, var: float, se_rep: float, alpha: float) -> float:
    """P(replication significant in the original direction), by integrating
    the power curve over the predicted effect distribution."""
    z = st.norm.isf(alpha / 2)
    sd = math.sqrt(var)
    f = lambda d: st.norm.sf(z - d / se_rep) * st.norm.pdf(d, m, sd)  # noqa: E731
    val, _ = integrate.quad(f, m - 12 * sd, m + 12 * sd, limit=200)
    return float(val)


def layer2_analysis(cfg: StudyConfig, targets: list[Target], adir: Path, ungated: bool = False) -> list[dict]:
    out = []
    cells = pd.read_csv(adir / "cells.csv")
    if ungated:                       # the labelled secondary set that keeps every model (Amendment 1)
        cells["excluded"] = cells["excluded_ungated"]
    preds = pd.read_csv(adir / ("predictions_ungated.csv" if ungated else "predictions.csv")).set_index("target_id")
    label = " (ungated secondary set)" if ungated else ""
    tmap = {t.id: t for t in targets}
    alpha = float(cfg.criterion.get("alpha", 0.05))
    floor = float(cfg.prediction.get("tau_floor", 0.0))
    s = float(cfg.prediction.get("shrinkage", 1.0))
    md = mp = 0.0
    n = 0
    for tid, row in preds.iterrows():
        if pd.isna(row.get("silicon_d")) or tid not in tmap:
            continue
        sub = cells[(cells.target_id == tid) & (cells.excluded.fillna("") == "")]
        m, se_m, tau2 = _dl_independent(sub.d.to_numpy(float), sub.se.to_numpy(float))
        md = max(md, abs(m - row.silicon_d))
        t = tmap[tid]
        n_rep = t.planned_n_per_condition or int(cfg.sample["min_per_condition"])
        se_rep = S.se_d_design(n_rep, t.design_type)
        p = _assurance_numeric(s * m, s ** 2 * (se_m ** 2 + max(tau2, floor ** 2)), se_rep, alpha)
        mp = max(mp, abs(p - row.p_replicate))
        n += 1
    out.append(_check(f"V2.1 pooled silicon effects recomputed independently{label}", md < 1e-6, f"{n} targets, max |diff| {md:.2e}"))
    out.append(_check(f"V2.2 forecast probabilities recomputed by numerical integration{label}", mp < 1e-5,
                      f"{n} targets, max |diff| {mp:.2e}"))
    return out


def _auc_independent(p, y) -> float:
    try:
        from sklearn.metrics import roc_auc_score
        return float(roc_auc_score(y, p))
    except Exception:  # noqa: BLE001
        u = st.mannwhitneyu(p[y == 1], p[y == 0], alternative="two-sided").statistic
        return float(u / ((y == 1).sum() * (y == 0).sum()))


def _firth_independent(X: np.ndarray, y: np.ndarray, fix_last: bool) -> float:
    """Penalised log-likelihood maximum by direct optimisation (no Newton)."""
    def npll(b):
        bb = np.r_[b, 0.0] if fix_last else b
        mu = np.clip(1 / (1 + np.exp(-np.clip(X @ bb, -30, 30))), 1e-12, 1 - 1e-12)
        info = X.T @ (X * (mu * (1 - mu))[:, None])
        return -(np.sum(y * np.log(mu) + (1 - y) * np.log(1 - mu)) + 0.5 * np.linalg.slogdet(info)[1])
    k = X.shape[1] - (1 if fix_last else 0)
    best = optimize.minimize(npll, np.zeros(k), method="BFGS")
    nm = optimize.minimize(npll, best.x, method="Nelder-Mead", options={"xatol": 1e-10, "fatol": 1e-12, "maxiter": 40000})
    return float(-min(best.fun, nm.fun))


def _incremental_independent(p_new, p_base, y, method: str = "ml") -> float:
    lg = lambda p: np.log(np.clip(p, 1e-4, 1 - 1e-4) / (1 - np.clip(p, 1e-4, 1 - 1e-4)))  # noqa: E731
    Xb = np.column_stack([np.ones(len(y)), lg(p_base)])
    Xf = np.column_stack([Xb, lg(p_new)])
    if method == "firth":
        return 2 * (_firth_independent(Xf, y, False) - _firth_independent(Xf, y, True))

    def fit(X):
        try:
            import statsmodels.api as sm
            return float(sm.Logit(y, X).fit(disp=0).llf)
        except Exception:  # noqa: BLE001
            nll = lambda b: -np.sum(y * (X @ b) - np.logaddexp(0, X @ b))  # noqa: E731
            return float(-optimize.minimize(nll, np.zeros(X.shape[1]), method="BFGS").fun)
    return 2 * (fit(Xf) - fit(Xb))


def layer2_scores(cfg: StudyConfig, score_dir: Path) -> list[dict]:
    from .util import read_json
    out = []
    per = pd.read_csv(score_dir / "per_target.csv")
    if "in_main_test" in per and per.in_main_test.any():      # main test under the stopping rule (PROTOCOL 5.5)
        per = per[per.in_main_test]
    elif "outcome_after_freeze" in per:                        # interim run, or a freeze scored before v1.6.1
        per = per[per.outcome_after_freeze]
    metrics = pd.read_csv(score_dir / "metrics.csv")
    crit = cfg.criterion["primary"]
    m = metrics[(metrics.criterion == crit) & (metrics.subset == "all") & (metrics.forecaster == "silicon_primary")]
    s2 = per.dropna(subset=["p_replicate"])
    p, y = s2.p_replicate.to_numpy(float), s2[crit].to_numpy(float)
    if len(m) and len(s2) >= 2:
        b = float(np.mean(np.square(p - y)))
        out.append(_check("V2.3 Brier recomputed", abs(b - float(m.brier.iloc[0])) < TOL, f"{b:.6f}"))
        if len(np.unique(y)) == 2:
            a = _auc_independent(p, y)
            out.append(_check("V2.4 AUC recomputed (scikit-learn or Mann-Whitney)", abs(a - float(m.auc.iloc[0])) < TOL, f"{a:.6f}"))
    res = read_json(score_dir / "scores.json").get("H1_incremental_validity", {})
    if "lr_stat" in res:
        s3 = per.dropna(subset=["p_replicate", "baseline_pN_p_replicate"])
        lr = _incremental_independent(s3.p_replicate.to_numpy(float), s3.baseline_pN_p_replicate.to_numpy(float),
                                      s3[crit].to_numpy(float), res.get("method", "ml"))
        out.append(_check(f"V2.5 H1 likelihood-ratio statistic recomputed ({res.get('method', 'ml')}; statsmodels, BFGS or Nelder-Mead)",
                          abs(lr - res["lr_stat"]) < 1e-3 * max(1, abs(lr)), f"{lr:.5f} vs {res['lr_stat']:.5f}"))
    return out


# ------------------------------------------------------------------ layer 3
def layer3_reexecute(cfg: StudyConfig, targets: list[Target], rdir: Path, tag: str = "") -> list[dict]:
    from .analyze import analyze
    a_old = rdir / "analysis" / (tag or "primary") / "predictions.csv"
    with tempfile.TemporaryDirectory() as tmp:
        t_rdir = Path(tmp) / rdir.name
        shutil.copytree(rdir, t_rdir, ignore=shutil.ignore_patterns("analysis", "report", "scores", "verification", "logs"))
        (t_rdir / "logs").mkdir(exist_ok=True)
        analyze(cfg, targets, t_rdir, tag=tag)
        new = pd.read_csv(t_rdir / "analysis" / (tag or "primary") / "predictions.csv")
    old = pd.read_csv(a_old)
    num = [c for c in old.columns if c in new and pd.api.types.is_numeric_dtype(old[c])]
    o, n = old.set_index("target_id")[num], new.set_index("target_id")[num]
    same_ids = set(o.index) == set(n.index)
    diff = float(np.nanmax(np.abs(o.sort_index().to_numpy(float) - n.sort_index().to_numpy(float)))) if same_ids and num else float("inf")
    return [_check("V3.1 analysis re-run from raw replies gives the same predictions", same_ids and diff < 1e-9,
                   f"max |diff| {diff:.2e}")]


def verify_run(cfg: StudyConfig, targets: list[Target], rdir: Path, tag: str = "", score_dir: Path | None = None) -> dict:
    checks = layer1_provenance(cfg, targets, rdir, tag)
    adir = rdir / "analysis" / (tag or "primary")
    if (adir / "predictions.csv").exists():
        checks += layer2_analysis(cfg, targets, adir)
        if (adir / "predictions_ungated.csv").exists():
            checks += layer2_analysis(cfg, targets, adir, ungated=True)
        checks += layer3_reexecute(cfg, targets, rdir, tag)
    if score_dir and (score_dir / "scores.json").exists():
        checks += layer2_scores(cfg, score_dir)
    res = {"utc": utc_now(), "run_id": rdir.name, "tag": tag or "primary", "checks": checks,
           "n_checks": len(checks), "n_failed": sum(not c["passed"] for c in checks),
           "all_passed": all(c["passed"] for c in checks)}
    write_json((rdir / "after_freeze" if is_frozen(rdir) else rdir) / "verification" / f"verify_{tag or 'primary'}.json", res)
    return res
