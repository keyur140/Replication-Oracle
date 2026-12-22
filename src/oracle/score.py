# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Score frozen forecasts against real replication outcomes.

Scoring only runs on a VERIFIED freeze: the forecasts are read from the
registry folder, never from the live analysis folder, and every hash
must still match. Several waves of one series (rolling locked waves,
PROTOCOL section 5.5, D25) are scored together by passing every wave's
freeze; the registered stopping rule (src/oracle/waves.py) then decides
which targets form the main test, and a run before the stop date is
labelled INTERIM.

outcomes/outcomes.csv columns (one row per target, entered by hand from
the published replication):
  target_id, rep_effect_d, rep_se, rep_p_value, date_public, source_url, notes
rep_effect_d is signed: positive = same direction as the original.
"""

from __future__ import annotations

import logging
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as st

from . import stats as S
from .config import StudyConfig
from .registry import verify
from .targets import Target
from .util import read_json, write_json

log = logging.getLogger("oracle")

FORECASTS = {
    "silicon_primary": "p_replicate",
    "silicon_calibrated": "p_replicate_calibrated",
    "silicon_power_ensemble": "p_replicate_power_ensemble",
    "baseline_p_and_N": "baseline_pN_p_replicate",
    "baseline_hist_logistic": "baseline_hist_logistic_p_replicate",
    "baseline_base_rate": "baseline_base_rate",
    "human_forecast": "baseline_human_forecast",
}
PRIMARY = "silicon_primary"
UNGATED = "ungated"     # every model, whether or not it passed the model checks (Amendment 1): secondary
COMPARATORS = ["baseline_p_and_N", "baseline_base_rate", "baseline_hist_logistic", "human_forecast"]


def outcome_flags(row: pd.Series, t: Target, alpha: float) -> dict:
    d_rep, se_rep, p_rep = float(row.rep_effect_d), float(row.rep_se), float(row.rep_p_value)
    o = t.original
    n_o = float(o["n_total"]) / (2 if t.design_type == "between" else 1)
    se_o = S.se_d_design(n_o, t.design_type)
    d33 = se_o * (st.norm.isf(alpha / 2) + st.norm.ppf(1 / 3))
    return {
        "direction_and_p05": int(d_rep > 0 and p_rep < alpha),
        "small_telescopes_d33": int(d_rep + st.norm.isf(0.05) * se_rep >= d33),
        "original_in_rep_pi95": int(abs(float(o["effect_d"]) - d_rep) <= 1.96 * math.sqrt(se_o ** 2 + se_rep ** 2)),
    }


def _metrics(p: np.ndarray, y: np.ndarray) -> dict:
    a, b = S.calibration(p, y)
    return {"n": int(len(y)), "brier": S.brier(p, y), "log_loss": S.log_loss(p, y),
            "auc": S.auc(p, y), "accuracy@0.5": float(np.mean((p >= 0.5) == (y == 1))),
            "calibration_intercept": a, "calibration_slope": b,
            "mean_forecast": float(p.mean()), "observed_rate": float(y.mean())}


def score(cfg: StudyConfig, freeze_dir: Path | list[Path], outcomes_csv: Path, targets: list[Target],
          out_dir: Path, force: bool = False, interim_tests: bool = False, today: str | None = None,
          stop_date: str | None = None) -> dict:
    """Score one freeze, or several waves of one series (rolling locked waves,
    PROTOCOL 5.5). The stopping rule decides the main-test set; before the
    stop date the run is INTERIM and the confirmatory tests are skipped
    unless `interim_tests` is set (then they are labelled interim).
    `stop_date` is for the robustness model set: it is reported on the
    primary series' stop date instead of a count of its own (D27)."""
    from . import waves as W
    fdirs = W.order(list(freeze_dir) if isinstance(freeze_dir, (list, tuple)) else [freeze_dir])
    problems = W.check_series(fdirs)
    if problems:
        raise SystemExit("Scoring refused: " + "; ".join(problems))
    vs = {f.name: verify(f) for f in fdirs}
    bad = {k: x for k, x in vs.items() if not x["verified"]}
    if bad and not force:
        raise SystemExit(f"Freeze(s) {sorted(bad)} FAILED verification: {bad}. "
                         "Scoring refused: something changed after the freeze.")
    v = vs[fdirs[0].name] if len(fdirs) == 1 else {
        "verified": not bad, "files_ok": int(sum(x["files_ok"] for x in vs.values())), "per_wave": vs}
    metas = [read_json(f / "freeze.json") for f in fdirs]
    alpha = float(cfg.criterion.get("alpha", 0.05))
    reps = int(cfg.scoring["bootstrap_reps"])
    seed = cfg.master_seed
    tmap = {t.id: t for t in targets}
    out_dir.mkdir(parents=True, exist_ok=True)

    preds, dups = W.load_predictions(fdirs, "primary")
    if preds.empty:
        raise SystemExit("no frozen target forecasts found in the given freeze(s)")
    oc = pd.read_csv(outcomes_csv)
    # an outcome must have become public AFTER its wave was locked for live targets
    df = preds.merge(oc, on="target_id", how="inner")
    df = df[df.role == "target"].copy() if "role" in df else df.copy()
    if df.empty:
        raise SystemExit("no scored targets yet: outcomes.csv has no rows matching frozen targets")
    late = df[(df.arm == "live") & (df.date_public.astype(str).str[:10] <= df.wave_lock_date.astype(str))]
    if not late.empty:
        log.warning("live targets whose outcome date is on/before their wave's lock date (flagged, scored separately): %s",
                    list(late.target_id))
    df["outcome_after_freeze"] = ~df.target_id.isin(late.target_id)
    flags = df.apply(lambda r: pd.Series(outcome_flags(r, tmap[r.target_id], alpha)), axis=1)
    df = pd.concat([df, flags], axis=1)

    # ---- stopping rule (rolling locked waves, D25): which targets form the main test ----
    crit0 = cfg.criterion["primary"]
    scorable = df.outcome_after_freeze & df[crit0].notna()
    for col in ("p_replicate", "baseline_pN_p_replicate"):
        if col in df:
            scorable &= df[col].notna()
    df["count_date"], df["in_main_test"], stop = W.stopping(df, scorable, W.rule(cfg.raw), today,
                                                            fixed_stop=stop_date)
    run_tests = bool(stop["due"] or interim_tests)
    if stop["due"]:
        main_mask = df.in_main_test
        analysis_status = "MAIN TEST"
    else:
        main_mask = df.outcome_after_freeze
        analysis_status = ("INTERIM (confirmatory tests computed on request; NOT the main test)" if interim_tests
                           else "INTERIM (descriptive track record; confirmatory tests not computed)")
    df.to_csv(out_dir / "per_target.csv", index=False)

    criteria = [cfg.criterion["primary"]] + list(cfg.criterion.get("secondary", []))
    metric_rows, boot_rows = [], []
    subsets = {"all": df[main_mask]}
    for arm in sorted(df.arm.unique()):
        subsets[f"arm={arm}"] = df[(df.arm == arm) & main_mask]
    if "probe_share_claims_outcome" in df:
        subsets["no_model_claims_outcome"] = df[main_mask & (df.probe_share_claims_outcome.fillna(0) == 0)]
    if stop["due"] and (scorable & ~df.in_main_test).any():
        subsets["update_after_stop"] = df[scorable & ~df.in_main_test]
    # per-model date rule (D27): when some targets are forecast by only part of the set,
    # the targets every model of the set may forecast are also scored on their own
    if {"n_models_eligible", "n_models_in_set"} <= set(df.columns):
        full = df.n_models_eligible.fillna(-1).astype(int) == df.n_models_in_set.fillna(-2).astype(int)
        if (main_mask & ~full).any():
            subsets["all_models_eligible"] = df[main_mask & full]

    for crit in criteria:
        for sname, sub in subsets.items():
            for fname, col in FORECASTS.items():
                if col not in sub or sub[col].isna().all():
                    continue
                s2 = sub.dropna(subset=[col])
                if len(s2) < 2:
                    continue
                m = _metrics(s2[col].to_numpy(float), s2[crit].to_numpy(float))
                m.update({"criterion": crit, "subset": sname, "forecaster": fname})
                metric_rows.append(m)
            # paired bootstrap: silicon vs each comparator on the shared targets (a test: skipped in interim runs)
            for comp in (COMPARATORS if run_tests else []):
                c1, c2 = FORECASTS[PRIMARY], FORECASTS[comp]
                if c2 not in sub:
                    continue
                s2 = sub.dropna(subset=[c1, c2])
                if len(s2) < 5:
                    continue
                y = s2[crit].to_numpy(float)
                for mname, fn in [("brier", S.brier), ("log_loss", S.log_loss)]:
                    obs, lo, hi, p1 = S.bootstrap_diff(fn, s2[c1].to_numpy(float), s2[c2].to_numpy(float), y, reps, seed)
                    boot_rows.append({"criterion": crit, "subset": sname, "metric": mname,
                                      "silicon_minus": comp, "n": len(s2), "diff": obs,
                                      "ci95_low": lo, "ci95_high": hi,
                                      "p_one_sided_silicon_not_better": p1})
    metrics = pd.DataFrame(metric_rows)
    if not metrics.empty:
        lead = ["criterion", "subset", "forecaster"]
        metrics = metrics[lead + [c for c in metrics.columns if c not in lead]]
    boots = pd.DataFrame(boot_rows)
    metrics.to_csv(out_dir / "metrics.csv", index=False)
    boots.to_csv(out_dir / "bootstrap_comparisons.csv", index=False)

    # ---- effect size accuracy (H2) ----
    main = subsets["all"]
    eff = {} if run_tests else {"skipped": stop.get("note", "interim")}
    for name, col in [] if not run_tests else [("silicon", "pred_effect_d"), ("silicon_calibrated", "pred_effect_d_calibrated"),
                      ("original_reported", "original_effect_d"), ("baseline_p_and_N", "baseline_pN_d")]:
        if col not in main:
            continue
        s2 = main.dropna(subset=[col, "rep_effect_d"])
        if len(s2) >= 3:
            rho, prho = st.spearmanr(s2[col], s2.rep_effect_d)
            eff[name] = {"n": len(s2), "spearman": float(rho), "spearman_p": float(prho),
                         "mae": float(np.mean(np.abs(s2[col] - s2.rep_effect_d))),
                         "mean_signed_error": float(np.mean(s2[col] - s2.rep_effect_d))}
    # ---- H1 (incremental): does silicon add information beyond p and N? ----
    h1inc = {}
    need = ["p_replicate", "baseline_pN_p_replicate"]
    s1 = main.dropna(subset=need) if all(c in main for c in need) else main.iloc[0:0]
    if not run_tests:
        h1inc = {"n": int(len(s1)), "skipped": stop.get("note", "interim")}
    elif len(s1) >= 10 and s1[cfg.criterion["primary"]].nunique() == 2:
        y = s1[cfg.criterion["primary"]].to_numpy(float)
        ps, pb = s1.p_replicate.to_numpy(float), s1.baseline_pN_p_replicate.to_numpy(float)
        fb = str((cfg.raw.get("scoring") or {}).get("h1_separation_fallback", "firth"))
        h1inc = S.incremental_validity(ps, pb, y, separation_fallback=fb)
        rng = np.random.default_rng(seed + 1)
        bs = []
        for _ in range(min(reps, 5000)):
            idx = rng.integers(0, len(y), len(y))
            if len(np.unique(y[idx])) < 2:
                continue
            bs.append(S.incremental_validity(ps[idx], pb[idx], y[idx], separation_fallback=fb)["coef_new"])
        h1inc.update({"n": int(len(y)), "coef_new_ci95": [float(x) for x in np.percentile(bs, [2.5, 97.5])] if bs else None,
                      "supported": bool(h1inc["p_one_sided"] < float(cfg.criterion.get("alpha", 0.05)))})
    else:
        h1inc = {"n": int(len(s1)), "note": "fewer than 10 scored targets (or no variation in outcomes)"}

    # ---- H3: does silicon-original disagreement predict failure beyond p & N? ----
    h3 = {}
    need = ["discrepancy_z", "baseline_pN_p_replicate"]
    s3 = main.dropna(subset=need) if all(c in main for c in need) else main.iloc[0:0]
    if not run_tests:
        h3 = {"n": int(len(s3)), "skipped": stop.get("note", "interim")}
    elif len(s3) >= 10:
        y = s3[cfg.criterion["primary"]].to_numpy(float)
        lp = np.log(np.clip(s3.baseline_pN_p_replicate, 1e-4, 1 - 1e-4) / (1 - np.clip(s3.baseline_pN_p_replicate, 1e-4, 1 - 1e-4)))
        X = np.column_stack([lp, s3.discrepancy_z.to_numpy(float)])
        beta = S.logistic_fit(X, y)
        rng = np.random.default_rng(seed)
        bs = []
        for _ in range(min(reps, 5000)):
            idx = rng.integers(0, len(y), len(y))
            if len(np.unique(y[idx])) < 2:
                continue
            bs.append(S.logistic_fit(X[idx], y[idx])[2])
        lo, hi = np.percentile(bs, [2.5, 97.5]) if bs else (np.nan, np.nan)
        h3 = {"n": int(len(y)), "coef_discrepancy_z": float(beta[2]), "ci95": [float(lo), float(hi)],
              "coef_logit_pN": float(beta[1]), "intercept": float(beta[0]),
              "prediction": "negative coefficient = bigger original-vs-silicon gap, lower replication odds",
              "supported": bool(hi < 0)}
    else:
        h3 = {"n": int(len(s3)), "note": "fewer than 10 scored targets: H3 not tested yet"}

    # ---- robustness: score every single model x prompt cell (specification curve) ----
    owner = dict(zip(preds.target_id, preds.wave_run_id))
    spec = _spec_curve(cfg, owner, main, alpha)
    if spec is not None:
        spec.to_csv(out_dir / "spec_curve_cells.csv", index=False)
    # ---- why does silicon fail? study features as moderators (pre-specified, secondary) ----
    from .features import load_scheme, moderator_analysis, reliability
    scheme = load_scheme()
    if scheme.get("features") and run_tests:
        gap, err = moderator_analysis(main, targets, scheme, cfg.criterion["primary"],
                                      float(cfg.prediction.get("tau_floor", 0.0)))
        gap.to_csv(out_dir / "features_gap.csv", index=False)
        err.to_csv(out_dir / "features_error.csv", index=False)
        reliability(targets, scheme).to_csv(out_dir / "features_reliability.csv", index=False)
    loo = _leave_one_model_out(cfg, owner, main, alpha)
    if loo is not None:
        loo.to_csv(out_dir / "leave_one_model_out.csv", index=False)

    # ---- secondary forecast sets: temperature 0.7 rerun, disguised materials ----
    sec_rows = []
    crit = cfg.criterion["primary"]
    sec_tags = sorted({f.stem.replace("predictions_", "") for fd in fdirs for f in fd.glob("predictions_*.csv")}
                      - {"primary", UNGATED})
    for tag in sec_tags:
        sp, dsec = W.load_predictions(fdirs, tag)
        dups += dsec
        if sp.empty:
            continue
        sp = sp[["target_id", "p_replicate", "silicon_d"]].rename(
            columns={"p_replicate": "p_sec", "silicon_d": "d_sec"})
        j = main.merge(sp, on="target_id", how="inner").dropna(subset=["p_sec", "p_replicate"])
        row = {"forecast_set": tag, "n": int(len(j))}
        if len(j) >= 2:
            row.update({f"{k}_{tag}": v for k, v in _metrics(j.p_sec.to_numpy(float), j[crit].to_numpy(float)).items()
                        if k in ("brier", "auc")})
            row.update({"brier_primary_same_targets": S.brier(j.p_replicate.to_numpy(float), j[crit].to_numpy(float))})
        if len(j) >= 3:
            row["spearman_with_primary"] = float(st.spearmanr(j.p_sec, j.p_replicate)[0])
            row["mean_abs_diff_p"] = float(np.mean(np.abs(j.p_sec - j.p_replicate)))
            dd = j.dropna(subset=["d_sec", "silicon_d"])
            if len(dd) >= 3:
                row["mean_d_shift"] = float(np.mean(dd.d_sec - dd.silicon_d))
        sec_rows.append(row)
    if sec_rows:
        pd.DataFrame(sec_rows).to_csv(out_dir / "secondary_forecast_sets.csv", index=False)
    ungated, dung = _ungated_set(cfg, fdirs, df, stop, run_tests, crit)
    dups += dung
    if ungated:
        write_json(out_dir / "ungated_forecast_set.json", ungated)
    mem = _memorisation_signature(owner, main, tmap)
    if mem is not None:
        mem.to_csv(out_dir / "memorisation_signature.csv", index=False)

    changes = W.between_wave_changes(fdirs)
    if changes:
        log.warning("%d file(s) changed between waves (possible deviations; see scores.json)", len(changes))
    result = {"freeze": ", ".join(m["freeze_id"] for m in metas),
              "root_hash": ", ".join(m["root_hash_sha256"] for m in metas), "verification": v,
              "analysis_status": analysis_status, "stopping_rule": stop,
              "waves": [{"wave": i, "freeze_id": m["freeze_id"], "lock_date": W.lock_date(f),
                         "n_targets": int((preds.wave == i).sum())} for i, (m, f) in enumerate(zip(metas, fdirs))],
              "between_wave_changes": changes, "duplicate_forecasts_ignored": dups,
              "n_scored": int(len(main)), "n_flagged_late": int(len(late)),
              "effect_size_accuracy": eff, "H1_incremental_validity": h1inc, "H3_disagreement": h3,
              "ungated_forecast_set": ungated}
    write_json(out_dir / "scores.json", result)
    log.info("scores written to %s", out_dir)
    return result


def _ungated_set(cfg: StudyConfig, fdirs: list[Path], df: pd.DataFrame, stop: dict, run_tests: bool,
                 crit: str) -> tuple[dict, list[dict]]:
    """Score the forecasts that keep every model, whether or not it passed the
    model checks (Amendment 1). Secondary and labelled: it can never become the
    main test. It uses the same dates as the main test, and it exists so that
    there is a registered forecast to score even if no model passes."""
    from . import waves as W
    up, dups = W.load_predictions(fdirs, UNGATED)
    if up.empty:
        return {}, dups
    cols = ["target_id", crit, "count_date", "outcome_after_freeze", "baseline_pN_p_replicate", "baseline_base_rate"]
    j = df[[c for c in cols if c in df]].merge(up[["target_id", "p_replicate"]], on="target_id", how="inner")
    j = j[j.outcome_after_freeze].dropna(subset=["p_replicate", crit])
    if stop["due"]:
        j = j[j.count_date <= stop["stop_date"]]
    out = {"label": "SECONDARY: every model, whether or not it passed the known-answer gate and the positive-control rule. "
                    "Not the main test and never a replacement for it.", "n": int(len(j))}
    if len(j) < 2:
        return out, dups
    y = j[crit].to_numpy(float)
    for name, col in [("silicon_ungated", "p_replicate"), ("baseline_p_and_N", "baseline_pN_p_replicate"),
                      ("baseline_base_rate", "baseline_base_rate")]:
        if col in j and j[col].notna().all():
            out[name] = _metrics(j[col].to_numpy(float), y)
    if run_tests and "baseline_pN_p_replicate" in j:
        k = j.dropna(subset=["baseline_pN_p_replicate"])
        if len(k) >= 10 and k[crit].nunique() == 2:
            fb = str((cfg.raw.get("scoring") or {}).get("h1_separation_fallback", "firth"))
            out["incremental_validity_secondary"] = S.incremental_validity(
                k.p_replicate.to_numpy(float), k.baseline_pN_p_replicate.to_numpy(float), k[crit].to_numpy(float),
                separation_fallback=fb)
    return out, dups


def _cells(owner: dict, tag: str) -> pd.DataFrame | None:
    """Cell-level results of every wave's run, each target taken from the run
    of the wave that froze it (rolling locked waves, PROTOCOL 5.5)."""
    from .util import RUNS_DIR
    frames = []
    for rid in dict.fromkeys(owner.values()):
        cpath = RUNS_DIR / rid / "analysis" / tag / "cells.csv"
        if cpath.exists():
            c = pd.read_csv(cpath)
            frames.append(c[c.target_id.isin([t for t, r in owner.items() if r == rid])])
    return pd.concat(frames, ignore_index=True) if frames else None


def _memorisation_signature(owner: dict, main: pd.DataFrame, tmap: dict):
    """Registered memorisation check (PROTOCOL section 9): per model, absolute
    error against the published replication effect, original vs disguised
    materials, famous findings vs the rest."""
    cells = {tag: _cells(owner, tag) for tag in ("primary", "disg")}
    if cells["primary"] is None or cells["disg"] is None:
        return None
    # famous = finding_famous >= 1 ("known in the subfield" or "textbook-famous"; D24). The earlier test "== 1"
    # dated from a binary code and would have put textbook-famous findings (2) with the obscure ones.
    fam = {tid: int(int((t.raw.get("features") or {}).get("finding_famous") or 0) >= 1) for tid, t in tmap.items()}
    rows = []
    for tag, label in (("primary", "original"), ("disg", "disguised")):
        c = cells[tag]
        c = c[(c.role == "target") & (c.excluded.fillna("") == "")]
        if c.empty or "d" not in c.columns:        # nothing usable in this run (e.g. demo --limit)
            continue
        g = c.groupby(["model_id", "target_id"]).d.mean().reset_index().merge(
            main[["target_id", "rep_effect_d"]], on="target_id")
        g["famous"] = g.target_id.map(fam).fillna(0).astype(int)
        for (m, f), h in g.groupby(["model_id", "famous"]):
            rows.append({"model_id": m, "famous": f, "materials": label, "n": len(h),
                         "mae_vs_replication": float(np.mean(np.abs(h.d - h.rep_effect_d)))})
    if not rows:
        return None
    df = pd.DataFrame(rows).pivot_table(index=["model_id", "famous"], columns="materials",
                                        values="mae_vs_replication").reset_index()
    if {"original", "disguised"} <= set(df.columns):
        df["error_increase_when_disguised"] = df["disguised"] - df["original"]
    return df


def _spec_curve(cfg: StudyConfig, owner: dict, main: pd.DataFrame, alpha: float):
    cells = _cells(owner, "primary")
    if cells is None:
        return None
    cells = cells[cells.excluded.fillna("") == ""]
    crit = cfg.criterion["primary"]
    rows = []
    for (m, s), g in cells.groupby(["model_id", "style"]):
        g = g.merge(main[["target_id", crit, "rep_planned_n_per_condition", "design"]], on="target_id")
        if len(g) < 3:
            continue
        p = np.array([S.assurance(r.d, r.se ** 2, S.se_d_design(r.rep_planned_n_per_condition, r.design), alpha)
                      for r in g.itertuples()])
        y = g[crit].to_numpy(float)
        rows.append({"model_id": m, "style": s, **_metrics(p, y)})
    return pd.DataFrame(rows).sort_values("brier") if rows else None


def _leave_one_model_out(cfg: StudyConfig, owner: dict, main: pd.DataFrame, alpha: float):
    """Re-pool forecasts with each model removed in turn and rescore."""
    cells = _cells(owner, "primary")
    if cells is None:
        return None
    cells = cells[cells.excluded.fillna("") == ""]
    models = sorted(cells.model_id.unique())
    if len(models) < 2:
        return None
    crit = cfg.criterion["primary"]
    tau_floor = float(cfg.prediction.get("tau_floor", 0.0))
    min_cells = int(cfg.quality["min_cells_for_prediction"])
    rows = []
    for drop in models:
        ps, ys = [], []
        for r in main.itertuples():
            g = cells[(cells.target_id == r.target_id) & (cells.model_id != drop)]
            if len(g) < min_cells:
                continue
            m, se_m, tau2 = S.random_effects(g["d"].to_numpy(), g["se"].to_numpy())
            se_rep = S.se_d_design(r.rep_planned_n_per_condition, r.design)
            ps.append(S.assurance(m, se_m ** 2 + max(tau2, tau_floor ** 2), se_rep, alpha))
            ys.append(getattr(r, crit))
        if len(ys) >= 3:
            rows.append({"dropped_model": drop, **_metrics(np.array(ps), np.array(ys, float))})
    return pd.DataFrame(rows) if rows else None
