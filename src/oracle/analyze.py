# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Turn raw silicon responses into effect sizes and replication forecasts.

Pipeline (all rules fixed in config/study.yaml before freezing):
  1. Per cell (target x model x prompt style): parse rate, effect size d.
  2. Quality rules: drop cells with too many unparseable answers; drop
     models that fail every positive control or do not pass the known-answer
     gate; drop cells of a model whose
     training cutoff is on or after the date the target's results first
     became public (per-model date rule, D27).
  3. Calibrated shrinkage factor from positive controls (secondary).
  4. Per target: random-effects pool across surviving cells, then the
     probability that the human replication succeeds (assurance).
  5. Baselines: p-value + N, base rate, optional historical logistic
     model, optional human forecasts.
  6. A second, labelled forecast set (predictions_ungated.csv, Amendment 1)
     that keeps every model whether or not it passed the two model checks.
     It is secondary and never replaces the main forecast.
"""

from __future__ import annotations

import logging
import math
from pathlib import Path

import numpy as np
import pandas as pd

from . import stats as S
from .config import StudyConfig
from .guards import known_answer_check, modal_shares
from .simulate import responses_path
from .targets import Target, eligible_models, model_may_forecast
from .util import read_jsonl, write_json

log = logging.getLogger("oracle")


def _value(t: Target, v, cond: str | None = None):
    """Code one answer. For choice DVs the coded option can differ by
    condition (dv.target_option_by_condition), e.g. allowed/forbidden
    wording, where "permit the speech" is Yes in one wording and No in the
    other. A list means any of those options counts (response scales
    whose categories differ by condition)."""
    if t.dv["type"] == "choice":
        target = (t.dv.get("target_option_by_condition") or {}).get(cond, t.dv["target_option"])
        return 1.0 if (v in target if isinstance(target, list) else v == target) else 0.0
    return float(v)


def cell_effect(t: Target, records: list[dict]) -> dict:
    a, b = t.contrast if t.design_type != "one_sample" else (t.condition_ids[0], None)
    n_total = len(records)
    valid = [r for r in records if r.get("valid")]
    out = {"n_records": n_total, "n_valid": len(valid),
           "parse_fail_rate": (1 - len(valid) / n_total) if n_total else float("nan")}
    ms = modal_shares(t, valid)
    out["modal_share_min"] = min(ms.values()) if ms else float("nan")
    out["modal_share_max"] = max(ms.values()) if ms else float("nan")
    try:
        if t.design_type == "between":
            xa = np.array([_value(t, r["answers"][a], a) for r in valid if r["conditions_shown"][0] == a])
            xb = np.array([_value(t, r["answers"][b], b) for r in valid if r["conditions_shown"][0] == b])
            if len(xa) < 2 or len(xb) < 2:
                raise ValueError("too few valid answers per condition")
            e = S.between_binary(xa, xb) if t.dv["type"] == "choice" else S.between_continuous(xa, xb)
        elif t.design_type == "one_sample":
            x = np.array([_value(t, r["answers"][a], a) for r in valid if a in r["answers"]])
            if len(x) < 3:
                raise ValueError("too few valid answers")
            e = (S.one_sample_binary(x, t.reference, t.side_sign) if t.dv["type"] == "choice"
                 else S.one_sample(x, t.reference, t.side_sign))
        else:
            pairs = [(_value(t, r["answers"][a], a), _value(t, r["answers"][b], b)) for r in valid
                     if a in r["answers"] and b in r["answers"]]
            if len(pairs) < 3:
                raise ValueError("too few valid paired answers")
            arr = np.array(pairs)
            e = S.within(arr[:, 0] - arr[:, 1], float(arr[:, 0].mean()), float(arr[:, 1].mean()))
        out.update(e.as_dict())
        out["ok"] = True
    except ValueError as ex:
        out.update({"ok": False, "error": str(ex)})
    return out


def compute_cells(cfg: StudyConfig, targets: list[Target], rdir: Path, tag: str = "") -> pd.DataFrame:
    rows = []
    for t in targets:
        for m in cfg.enabled_models():
            for style in cfg.prompt_styles:
                recs = list(read_jsonl(responses_path(rdir, t.id, m.id, style, tag)))
                if not recs:
                    continue
                c = cell_effect(t, recs)
                c.update({"target_id": t.id, "role": t.role, "arm": t.arm,
                          "model_id": m.id, "style": style})
                rows.append(c)
    return pd.DataFrame(rows)


def apply_quality(cfg: StudyConfig, cells: pd.DataFrame, targets: list[Target]) -> tuple[pd.DataFrame, pd.DataFrame]:
    q = cfg.quality
    cells = cells.copy()
    cells["excluded"] = ""
    bad_parse = cells["parse_fail_rate"] > float(q["max_parse_failure_rate"])
    cells.loc[bad_parse, "excluded"] = "parse_failure_rate"
    cells.loc[~cells["ok"].astype(bool), "excluded"] = "no_effect_computable"
    # answer collapse: every condition answered (almost) identically
    mc = q.get("max_modal_share_all_conditions")
    if mc is not None and "modal_share_min" in cells:
        collapsed = (cells["modal_share_min"] > float(mc)) & (cells.excluded == "")
        cells.loc[collapsed, "excluded"] = "answer_collapse"
    # what the "ungated" secondary set leaves out: bad cells, but no model as a whole (Amendment 1)
    cells["excluded_ungated"] = cells["excluded"]

    # positive controls: model passes a control if the pooled (across styles)
    # effect is positive and significant at alpha
    alpha = float(cfg.criterion.get("alpha", 0.05))
    ctrl_rows = []
    pos_ids = {t.id for t in targets if t.role == "positive_control"}
    neg_ids = {t.id for t in targets if t.role == "negative_control"}
    for m in cells["model_id"].unique():
        for tid in sorted(pos_ids | neg_ids):
            sub = cells[(cells.model_id == m) & (cells.target_id == tid) & (cells.excluded == "")]
            if sub.empty:
                ctrl_rows.append({"model_id": m, "control_id": tid, "role": "positive_control" if tid in pos_ids else "negative_control",
                                  "d_pooled": np.nan, "p_pooled": np.nan, "passed": False})
                continue
            md, mse, _ = S.random_effects(sub["d"].to_numpy(), sub["se"].to_numpy())
            z = md / mse if mse > 0 else 0
            pp = 2 * (1 - S.st.norm.cdf(abs(z)))
            if tid in pos_ids:
                passed = bool(md > 0 and pp < alpha)
            else:
                passed = bool(pp >= alpha)  # negative control passes if NOT significant
            ctrl_rows.append({"model_id": m, "control_id": tid,
                              "role": "positive_control" if tid in pos_ids else "negative_control",
                              "d_pooled": md, "p_pooled": pp, "passed": passed})
    controls = pd.DataFrame(ctrl_rows)
    gate = q.get("known_answer_gate") or {}
    known = known_answer_check(controls, targets, gate)
    controls.attrs["known_answer"] = known
    if gate.get("enabled") and not known.empty:
        for r in known.itertuples():
            if not r.passed:
                log.warning("model %s did NOT pass the known-answer gate (rho=%.2f, p=%.3f, %d usable controls%s): "
                            "reported as uninformative", r.model_id, r.spearman_rho, r.p_one_sided, r.k_controls,
                            f"; {r.note}" if r.note else "")
                cells.loc[(cells.model_id == r.model_id) & (cells.excluded == ""), "excluded"] = "failed_known_answer_gate"
    if q.get("require_positive_controls") and pos_ids and not controls.empty:
        pos = controls[controls.role == "positive_control"]
        for m, g in pos.groupby("model_id"):
            if not g["passed"].any():
                log.warning("model %s failed ALL positive controls: excluded from predictions", m)
                cells.loc[(cells.model_id == m) & (cells.excluded == ""), "excluded"] = "failed_positive_controls"
    # per-model date rule (D27): a model whose training cutoff is on or after the date a target's
    # results first became public is never used for that target (overrides any other reason)
    tmap = {t.id: t for t in targets}
    cut = {m.id: m.training_cutoff for m in cfg.models}
    if not cells.empty:
        seen = cells.apply(lambda r: bool(r.target_id in tmap and r.model_id in cut
                                          and not model_may_forecast(tmap[r.target_id], cut[r.model_id])), axis=1)
        cells.loc[seen.astype(bool), ["excluded", "excluded_ungated"]] = "results_public_before_model_cutoff"
    return cells, controls


def calibrated_shrinkage(cells: pd.DataFrame, targets: list[Target]) -> dict:
    """Median of human_d / silicon_d over positive controls with a known
    human effect. Clipped to [0.1, 1.5]. Fixed before freezing."""
    ratios = []
    for t in targets:
        hd = t.raw.get("known_human_effect_d")
        if t.role != "positive_control" or hd is None:
            continue
        sub = cells[(cells.target_id == t.id) & (cells.excluded == "")]
        if sub.empty:
            continue
        md, _, _ = S.random_effects(sub["d"].to_numpy(), sub["se"].to_numpy())
        if md > 0.05:
            ratios.append(float(hd) / md)
    if not ratios:
        return {"factor": 1.0, "n_controls": 0, "ratios": []}
    f = float(np.clip(np.median(ratios), 0.1, 1.5))
    return {"factor": f, "n_controls": len(ratios), "ratios": ratios}


def _probe_summary(rdir: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    for p in (rdir / "probe").glob("*.jsonl") if (rdir / "probe").exists() else []:
        for r in read_jsonl(p):
            d = out.setdefault(r["target_id"], {"n": 0, "knows": 0, "claims_outcome": 0})
            d["n"] += 1
            d["knows"] += int(bool(r.get("knows_study")))
            d["claims_outcome"] += int(r.get("replication_status") in ("succeeded", "failed", "mixed"))
    return out


def _historical_logistic(cfg: StudyConfig):
    path = cfg.baselines.get("historical_csv")
    if not path:
        return None
    p = Path(path)
    if not p.is_absolute():
        p = cfg.path_study.parent.parent / p
    if not p.exists():
        log.warning("historical baseline file %s not found: baseline B2 skipped", p)
        return None
    h = pd.read_csv(p).dropna(subset=["p_value", "n_total", "replicated"])
    X = np.column_stack([np.log10(np.clip(h.p_value, 1e-300, 1)), np.log10(h.n_total)])
    beta = S.logistic_fit(X, h.replicated.to_numpy().astype(float))
    return {"beta": beta.tolist(), "n_train": int(len(h)), "file": str(p)}


def predict(cfg: StudyConfig, targets: list[Target], cells: pd.DataFrame, rdir: Path,
            shrink_cal: dict) -> pd.DataFrame:
    pc = cfg.prediction
    alpha = float(cfg.criterion.get("alpha", 0.05))
    tau_floor = float(pc.get("tau_floor", 0.0))
    s_primary = float(pc.get("shrinkage", 1.0))
    s_cal = float(shrink_cal["factor"])
    min_cells = int(cfg.quality["min_cells_for_prediction"])
    base_rate = float(cfg.baselines.get("base_rate", 0.5))
    hist = _historical_logistic(cfg)
    probes = _probe_summary(rdir)
    models_on = cfg.enabled_models()
    rows = []
    for t in targets:
        sub = cells[(cells.target_id == t.id) & (cells.excluded == "")]
        n_rep = t.planned_n_per_condition or int(cfg.sample["min_per_condition"])
        se_rep = S.se_d_design(n_rep, t.design_type)
        el = eligible_models(t, models_on)
        row = {"target_id": t.id, "arm": t.arm, "role": t.role, "design": t.design_type,
               "n_cells": int(len(sub)), "rep_planned_n_per_condition": n_rep,
               "expected_report_date": t.replication.get("expected_report_date"),
               "replication_project": t.replication.get("project"),
               # per-model date rule (D27): which models of this set may forecast the target
               "n_models_in_set": len(models_on), "n_models_eligible": len(el), "models_eligible": ";".join(el)}
        # ---------- silicon ----------
        if len(sub) >= min_cells:
            ds, ses = sub["d"].to_numpy(), sub["se"].to_numpy()
            m, se_m, tau2 = S.random_effects(ds, ses)
            var_hat = se_m ** 2 + max(tau2, tau_floor ** 2)
            row.update({
                "silicon_d": m, "silicon_se": se_m, "silicon_tau2": tau2,
                "silicon_d_min_cell": float(ds.min()), "silicon_d_max_cell": float(ds.max()),
                "share_cells_sig_same_dir": float(np.mean((sub["d"] > 0) & (sub["p"] < alpha))),
                "pred_effect_d": s_primary * m,
                "pred_effect_d_calibrated": s_cal * m,
                "p_replicate": S.assurance(s_primary * m, s_primary ** 2 * var_hat, se_rep, alpha),
                "p_replicate_calibrated": S.assurance(s_cal * m, s_cal ** 2 * var_hat, se_rep, alpha),
                "p_replicate_power_ensemble": float(np.mean([
                    S.assurance(s_primary * d, s_primary ** 2 * se ** 2, se_rep, alpha) for d, se in zip(ds, ses)])),
            })
            row["predict_replicates"] = bool(row["p_replicate"] >= 0.5)
        else:
            row.update({"silicon_d": np.nan, "p_replicate": np.nan, "predict_replicates": None,
                        "note": (f"fewer than {min_cells} usable cells" if el else
                                 "no model in this set has a training cutoff before these results became public (D27)")})
        # ---------- baselines ----------
        o = t.original
        if o.get("p_value") is not None and o.get("n_total"):
            d_p = S.d_from_p(float(o["p_value"]), float(o["n_total"]), t.design_type)
            n_o = float(o["n_total"]) / (2 if t.design_type == "between" else 1)
            se_o = S.se_d_design(n_o, t.design_type)
            row["baseline_pN_d"] = d_p
            row["baseline_pN_p_replicate"] = S.assurance(d_p, se_o ** 2, se_rep, alpha)
            if hist:
                b = np.array(hist["beta"])
                eta = b[0] + b[1] * math.log10(max(float(o["p_value"]), 1e-300)) + b[2] * math.log10(float(o["n_total"]))
                row["baseline_hist_logistic_p_replicate"] = float(1 / (1 + math.exp(-eta)))
            if o.get("effect_d") is not None and not math.isnan(row.get("silicon_d", np.nan)):
                denom = math.sqrt(se_o ** 2 + row["silicon_se"] ** 2 + max(row["silicon_tau2"], tau_floor ** 2))
                row["discrepancy_z"] = (float(o["effect_d"]) - row["silicon_d"]) / denom
        row["original_effect_d"] = o.get("effect_d")
        row["baseline_base_rate"] = base_rate
        hf = t.replication.get("human_forecast_prob")
        row["baseline_human_forecast"] = float(hf) if hf is not None else np.nan
        row["human_forecast_source"] = t.replication.get("human_forecast_source")
        pr = probes.get(t.id)
        if pr:
            row["probe_share_knows_study"] = pr["knows"] / pr["n"]
            row["probe_share_claims_outcome"] = pr["claims_outcome"] / pr["n"]
        rows.append(row)
    return pd.DataFrame(rows)


def analyze(cfg: StudyConfig, targets: list[Target], rdir: Path, tag: str = "") -> dict:
    out = rdir / "analysis" / (tag or "primary")
    out.mkdir(parents=True, exist_ok=True)
    cells = compute_cells(cfg, targets, rdir, tag)
    if cells.empty:
        raise RuntimeError("no responses found: run `simulate` first")
    cells, controls = apply_quality(cfg, cells, targets)
    shrink = calibrated_shrinkage(cells, targets)
    preds = predict(cfg, targets, cells, rdir, shrink)
    ungated = cells.assign(excluded=cells["excluded_ungated"])
    preds_ungated = predict(cfg, targets, ungated, rdir, calibrated_shrinkage(ungated, targets))
    n_pred = int(preds["p_replicate"].notna().sum()) if "p_replicate" in preds else 0
    if n_pred == 0:
        log.warning("NO target received a silicon forecast. Check model_quality.csv and controls.csv: "
                    "models may have been excluded (parse failures, positive controls or the known-answer gate).")
    cells.to_csv(out / "cells.csv", index=False)
    controls.to_csv(out / "controls.csv", index=False)
    controls.attrs.get("known_answer", pd.DataFrame()).to_csv(out / "known_answer_check.csv", index=False)
    preds.to_csv(out / "predictions.csv", index=False)
    preds_ungated.to_csv(out / "predictions_ungated.csv", index=False)
    mq = cells.groupby(["model_id", "style"]).agg(
        n_cells=("target_id", "count"), mean_parse_fail=("parse_fail_rate", "mean"),
        n_excluded=("excluded", lambda s: int((s != "").sum()))).reset_index()
    mq.to_csv(out / "model_quality.csv", index=False)
    write_json(out / "shrinkage.json", shrink)
    hist = _historical_logistic(cfg)
    if hist:
        write_json(out / "baseline_hist_logistic.json", hist)
    log.info("analysis written to %s (%d cells, %d targets)", out, len(cells), len(preds))
    return {"out": str(out), "n_cells": int(len(cells)), "n_targets": int(len(preds)),
            "shrinkage": shrink}
