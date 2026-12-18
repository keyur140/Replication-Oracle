# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Exploratory validation study of the pipeline (synthetic data, no LLM).

Runs the REAL pipeline (simulate -> analyze -> triple verification ->
freeze -> verify -> score) on synthetic worlds where the truth is known,
using validation mock models. It answers: does the machinery recover what
was put in, do the guards catch what they should, and are the
confirmatory tests honest (false-positive rate) and sensitive (power)?

Worlds
  W1 informative   silicon tracks the TRUE effect (plus error)
  W2 null          silicon only echoes the ORIGINAL estimate: it adds no
                   information beyond p-value and N, so H1 must not fire
  W3 memorisation  one model has "memorised" the published replication
                   result of famous targets; the disguised run removes
                   the cue

Models in every world
  sil_good    fidelity 1.0, error SD 0.15
  sil_weak    fidelity 0.6, bias +0.10, error SD 0.25
  sil_noise   answers at random (carries no signal)       -> gate must fail it
  sil_collapse gives everyone the same answer              -> collapse rule must drop it
  (W3 adds sil_memo: like sil_good, but copies memorised results)

Output: runs/validation/<world>/..., docs/EXPLORATORY_VALIDATION.md,
docs/figures/validation_*.png, docs/validation_results.json

Usage:  python scripts/exploratory_validation.py [--targets 90] [--max-n 150] [--mc-sims 2000]
"""

from __future__ import annotations

import argparse
import copy
import json
import math
import shutil
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy import stats as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from oracle import stats as S  # noqa: E402
from oracle.analyze import analyze  # noqa: E402
from oracle.config import ModelSpec, load_config  # noqa: E402
from oracle.guards import scan_target  # noqa: E402
from oracle.power import simulate_power  # noqa: E402
from oracle.registry import freeze, verify  # noqa: E402
from oracle.report import forecast_report, score_report  # noqa: E402
from oracle.runlog import open_run, setup_logging  # noqa: E402
from oracle.score import score  # noqa: E402
from oracle.simulate import simulate  # noqa: E402
from oracle.targets import disguised_set, load_targets  # noqa: E402
from oracle.util import RUNS_DIR, author_lines, utc_now, write_json  # noqa: E402
from oracle.verification import layer2_scores, verify_run  # noqa: E402

OUT = RUNS_DIR / "validation"
DOCS = ROOT / "docs"
FIG = DOCS / "figures"

POP = {"description": "synthetic adults", "age": {"mean": 35, "sd": 12, "min": 18, "max": 75},
       "female_share": 0.5, "student_share": 0.2, "countries": {"United States": 0.6, "United Kingdom": 0.4}}
CONTROL_DS_8 = [0.0, 0.0, 0.10, 0.25, 0.40, 0.60, 0.90, 1.20]          # v1.1 run (before D16)
CONTROL_DS = [0.0, 0.0, 0.0, 0.10, 0.20, 0.25, 0.40, 0.50, 0.60, 0.90, 1.05, 1.20]  # D16: 12 controls
TAU_FLOORS = [0.10, 0.15, 0.20, 0.25, 0.30]


def mock(mid, **extra):
    return ModelSpec(id=mid, family=mid, model_name=mid, backend="mock", base_url=None, api_key_env=None,
                     revision="mock", training_cutoff="1900-01-01", enabled=True, extra=extra)


MODELS = [mock("sil_good", mock_fidelity=1.0, mock_noise_sd=0.15),
          mock("sil_weak", mock_fidelity=0.6, mock_bias=0.10, mock_noise_sd=0.25),
          mock("sil_noise", mock_mode="noise"),
          mock("sil_collapse", mock_mode="collapse")]
MEMO = mock("sil_memo", mock_fidelity=1.0, mock_noise_sd=0.15, mock_memorize=True)


def _dv(kind):
    if kind == "choice":
        return {"type": "choice", "question": "Which option do you choose?", "options": ["Option A", "Option B"],
                "target_option": "Option A"}
    return {"type": "numeric", "question": "How much (0 to 100)?", "min": 0, "max": 100}


def _spec(tid, role, arm, signal, dv_kind, original, replication, features, known=None, disguise=True):
    marks = f" [[D={signal:.4f}]]" + (f" [[KNOWN={known:.4f}]]" if known is not None else "")
    conds = [{"id": "treatment", "text": f"Scenario {tid}: version one of the situation.{marks}"},
             {"id": "control", "text": f"Scenario {tid}: version two of the situation."}]
    if disguise:
        conds[0]["text_disguised"] = f"Case {tid}-X: first form of an equivalent situation. [[D={signal:.4f}]]"
        conds[1]["text_disguised"] = f"Case {tid}-X: second form of an equivalent situation."
    return {"id": tid, "arm": arm, "role": role, "original": original, "replication": replication,
            "population": POP, "features": features,
            "design": {"type": "between", "conditions": conds, "dv": _dv(dv_kind),
                       "hypothesis": {"contrast": ["treatment", "control"], "direction": "treatment > control"}}}


def make_world(world: str, n_targets: int, seed: int, tdir: Path) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    if tdir.exists():
        shutil.rmtree(tdir)
    tdir.mkdir(parents=True)
    rows, outc = [], []
    for i in range(n_targets):
        tid = f"SYN_{world}_{i:03d}"
        delta = 0.0 if rng.random() < 0.45 else float(np.clip(rng.normal(0.35, 0.15), 0.05, 0.9))
        n_o = int(np.clip(round(math.exp(rng.normal(math.log(40), 0.5))), 15, 200))
        se_o = math.sqrt(2 / n_o)
        for _ in range(5000):                        # publication filter: only significant originals get published
            d_o = rng.normal(delta, se_o)
            if d_o > 0 and 2 * st.norm.sf(d_o / se_o) < 0.05:
                break
        p_o = float(2 * st.norm.sf(d_o / se_o))
        n_r = int(np.clip(round(2.5 * n_o), 50, 400))
        se_r = math.sqrt(2 / n_r)
        d_r = float(rng.normal(delta, se_r))
        p_r = float(2 * st.norm.sf(abs(d_r) / se_r))
        famous = bool(rng.random() < 0.35)
        if world == "null":
            signal = 0.6 * d_o + rng.normal(0, 0.20)    # echoes the original only
        else:
            signal = delta + rng.normal(0, 0.20)         # tracks the truth
        known = d_r if (world == "memo" and famous) else None
        feats = {"paradigm": "rating_vignette", "domain": "judgment_decision", "original_year": int(rng.integers(1975, 2018)),
                 "log10_original_n": round(math.log10(2 * n_o), 3), "original_sample_weird": int(rng.random() < .8),
                 "replication_multisite_nonweird": int(rng.random() < .5), "manipulation_explicit_information": int(rng.random() < .6),
                 "effect_requires_emotion_or_embodiment": int(rng.random() < .3), "normative_answer_salient": int(rng.random() < .3),
                 "finding_famous": int(famous)}
        spec = _spec(tid, "target", "post_cutoff", signal, "choice" if i % 2 == 0 else "numeric",
                     {"citation": f"Synthetic, S. ({1990 + i % 30}). Finding {i}. NOT A REAL STUDY.",
                      "finding_summary": "synthetic", "effect_d": round(float(d_o), 4), "n_total": 2 * n_o, "p_value": p_o},
                     {"project": "SYNTHETIC", "status": "reported", "first_public_date": "2026-01-15",
                      "planned_n_per_condition": n_r, "human_forecast_prob": None}, feats, known)
        (tdir / f"{tid}.yaml").write_text(yaml.safe_dump(spec, sort_keys=False), encoding="utf-8")
        rows.append({"target_id": tid, "true_delta": delta, "orig_d": d_o, "orig_n_per_cond": n_o, "rep_n_per_cond": n_r,
                     "rep_d": d_r, "signal": signal, "famous": famous})
        outc.append({"target_id": tid, "rep_effect_d": round(d_r, 5), "rep_se": round(se_r, 5), "rep_p_value": p_r,
                     "date_public": "2026-12-01", "source_url": "synthetic", "notes": "SYNTHETIC outcome"})
    for j, dk in enumerate(CONTROL_DS):
        cid = f"SYN_{world}_CTRL{j}"
        role = "positive_control" if dk >= 0.2 else "negative_control"
        spec = _spec(cid, role, "control", dk, "choice" if j % 2 == 0 else "numeric",
                     {"citation": "Synthetic control. NOT A REAL STUDY.", "finding_summary": "synthetic control",
                      "effect_d": None, "n_total": None, "p_value": None},
                     {"project": "SYNTHETIC", "status": "live", "planned_n_per_condition": 150}, None, disguise=False)
        spec["known_human_effect_d"] = dk
        spec.pop("features")
        (tdir / f"{cid}.yaml").write_text(yaml.safe_dump(spec, sort_keys=False), encoding="utf-8")
    pd.DataFrame(outc).to_csv(tdir / "outcomes.csv", index=False)
    truth = pd.DataFrame(rows)
    truth.to_csv(tdir / "truth.csv", index=False)
    return truth


def run_world(world: str, n_targets: int, seed: int, max_n: int) -> dict:
    t0 = time.time()
    wdir = OUT / world
    tdir = wdir / "targets"
    truth = make_world(world, n_targets, seed, tdir)
    cfg = load_config(only_models=["mock"])
    cfg.models = [copy.deepcopy(m) for m in MODELS] + ([copy.deepcopy(MEMO)] if world == "memo" else [])
    cfg.raw["sample"]["max_per_condition"] = max_n
    ts = load_targets([tdir])
    run_id = f"validation_{world}"
    if (RUNS_DIR / run_id).exists():
        shutil.rmtree(RUNS_DIR / run_id)
    rdir = open_run(run_id, cfg, "exploratory-validation", {"world": world, "seed": seed, "max_n": max_n})
    simulate(cfg, ts, rdir)
    analyze(cfg, ts, rdir)
    tags = [""]
    tsd = None
    if world == "memo":
        tsd, _ = disguised_set(ts)
        simulate(cfg, tsd, rdir, tag="disg")
        analyze(cfg, tsd, rdir, tag="disg")
        tags.append("disg")
    vr = verify_run(cfg, ts, rdir, "")
    forecast_report(rdir)
    fdir = freeze(cfg, rdir, tags, dry_run=True, note=f"exploratory validation, world {world}")
    v = verify(fdir)
    sdir = rdir / "scores" / fdir.name
    # synthetic world: the tests are computed on purpose (validation, never confirmatory)
    res = score(cfg, fdir, tdir / "outcomes.csv", ts, sdir, interim_tests=True)
    vs = layer2_scores(cfg, sdir)
    write_json(sdir / "verification_scores.json", {"checks": vs, "all_passed": all(c["passed"] for c in vs)})
    score_report(sdir)
    out = summarise(world, truth, rdir, sdir, res, vr, v, vs)
    out["minutes"] = round((time.time() - t0) / 60, 1)
    shutil.rmtree(fdir, ignore_errors=True)  # dry-run freezes are rehearsals; never uploaded
    return out


def tau_floor_sensitivity(world: str, taus=TAU_FLOORS) -> list[dict]:
    """Q2: re-analyse the SAME raw replies with different tau floors and
    score each. Simulation does not depend on tau, so only analysis and
    scoring are repeated."""
    tdir = OUT / world / "targets"
    ts = load_targets([tdir])
    src = RUNS_DIR / f"validation_{world}"
    rows = []
    for tau in taus:
        cfg = load_config(only_models=["mock"])
        cfg.models = [copy.deepcopy(m) for m in MODELS] + ([copy.deepcopy(MEMO)] if world == "memo" else [])
        cfg.raw["prediction"]["tau_floor"] = float(tau)
        rid = f"validation_{world}_tau{int(round(tau * 100)):02d}"
        rdir = RUNS_DIR / rid
        if rdir.exists():
            shutil.rmtree(rdir)
        shutil.copytree(src, rdir, ignore=shutil.ignore_patterns("analysis", "report", "scores", "verification"))
        analyze(cfg, ts, rdir)
        fdir = freeze(cfg, rdir, [""], dry_run=True, note=f"tau floor sensitivity {tau}")
        sdir = rdir / "scores" / fdir.name
        res = score(cfg, fdir, tdir / "outcomes.csv", ts, sdir, interim_tests=True)
        m = pd.read_csv(sdir / "metrics.csv")
        m = m[(m.criterion == "direction_and_p05") & (m.subset == "all") & (m.forecaster == "silicon_primary")].iloc[0]
        b = pd.read_csv(sdir / "bootstrap_comparisons.csv")
        b = b[(b.criterion == "direction_and_p05") & (b.subset == "all")]
        bpn = b[(b.metric == "brier") & (b.silicon_minus == "baseline_p_and_N")]
        h1 = res.get("H1_incremental_validity", {})
        rows.append({"world": world, "tau_floor": tau, "brier": float(m.brier), "auc": float(m.auc),
                     "log_loss": float(m.log_loss) if "log_loss" in m else None,
                     "calibration_intercept": float(m.calibration_intercept), "calibration_slope": float(m.calibration_slope),
                     "mean_forecast": float(m.mean_forecast), "observed_rate": float(m.observed_rate),
                     "H1_p": h1.get("p_one_sided"), "H1_supported": h1.get("supported"), "H1_method": h1.get("method"),
                     "brier_diff_vs_pN": float(bpn.iloc[0]["diff"]) if len(bpn) and "diff" in bpn else None})
        shutil.rmtree(fdir, ignore_errors=True)
        shutil.rmtree(rdir, ignore_errors=True)
    return rows


def summarise(world, truth, rdir, sdir, res, vr, v, vs) -> dict:
    a = rdir / "analysis" / "primary"
    cells = pd.read_csv(a / "cells.csv")
    preds = pd.read_csv(a / "predictions.csv")
    known = pd.read_csv(a / "known_answer_check.csv")
    controls = pd.read_csv(a / "controls.csv")
    tg = preds[preds.role == "target"].merge(truth, on="target_id")
    ok = tg.dropna(subset=["silicon_d"])
    # per-model recovery: pooled over styles, per target
    rec = []
    for m, g in cells[cells.role == "target"].groupby("model_id"):
        gg = g.dropna(subset=["d"]).groupby("target_id").d.mean().rename("d_model").reset_index().merge(truth, on="target_id")
        if len(gg) >= 3:
            rec.append({"model_id": m, "n_targets": len(gg), "r_with_injected_signal": float(np.corrcoef(gg.d_model, gg.signal)[0, 1]),
                        "r_with_true_effect": float(np.corrcoef(gg.d_model, gg.true_delta)[0, 1]),
                        "mean_d_minus_signal": float(np.mean(gg.d_model - gg.signal))})
    excl = cells.assign(excluded=cells.excluded.fillna("").replace("", "kept")).groupby(
        ["model_id", "excluded"]).size().unstack(fill_value=0)
    metrics = pd.read_csv(sdir / "metrics.csv")
    mm = metrics[(metrics.criterion == "direction_and_p05") & (metrics.subset == "all")][
        ["forecaster", "n", "brier", "auc", "calibration_intercept", "calibration_slope", "mean_forecast", "observed_rate"]]
    boots = pd.read_csv(sdir / "bootstrap_comparisons.csv")
    boots = boots[(boots.criterion == "direction_and_p05") & (boots.subset == "all")]
    spec = pd.read_csv(sdir / "spec_curve_cells.csv") if (sdir / "spec_curve_cells.csv").exists() else pd.DataFrame()
    sec = pd.read_csv(sdir / "secondary_forecast_sets.csv") if (sdir / "secondary_forecast_sets.csv").exists() else pd.DataFrame()
    fg = pd.read_csv(sdir / "features_gap.csv") if (sdir / "features_gap.csv").exists() and (sdir / "features_gap.csv").stat().st_size > 1 else pd.DataFrame()
    return {"world": world, "n_targets": int(len(truth)), "n_forecast": int(len(ok)),
            "replication_rate": float(np.mean((truth.rep_d > 0) & (2 * st.norm.sf(abs(truth.rep_d) / np.sqrt(2 / truth.rep_n_per_cond)) < .05))),
            "share_true_null": float(np.mean(truth.true_delta == 0)),
            "pooled_r_with_signal": float(np.corrcoef(ok.silicon_d, ok.signal)[0, 1]) if len(ok) > 2 else None,
            "pooled_r_with_true_effect": float(np.corrcoef(ok.silicon_d, ok.true_delta)[0, 1]) if len(ok) > 2 else None,
            "recovery_by_model": rec,
            "exclusions": excl.reset_index().to_dict(orient="records"),
            "known_answer": known.to_dict(orient="records"),
            "controls": controls.to_dict(orient="records"),
            "metrics": mm.to_dict(orient="records"), "bootstrap": boots.to_dict(orient="records"),
            "H1": res.get("H1_incremental_validity"), "H2": res.get("effect_size_accuracy"), "H3": res.get("H3_disagreement"),
            "spec_curve": spec.to_dict(orient="records"), "secondary_sets": sec.to_dict(orient="records"),
            "features_gap": fg.to_dict(orient="records"),
            "triple_verification": {"all_passed": vr["all_passed"], "checks": vr["checks"]},
            "freeze_verify": {"verified": v["verified"], "files_ok": v["files_ok"]},
            "score_recompute": vs}


def leak_scan_tests() -> list[dict]:
    """Plant leak words in an otherwise clean target and check the scanner."""
    base = load_targets([ROOT / "targets" / "demo"])[0]
    cases = [("clean materials", None, False),
             ("word 'replication' in the text", "This is a replication of a classic study.", True),
             ("project name (Many Labs)", "Data from Many Labs sites.", True),
             ("first author surname", "As Kahneman showed, people prefer certainty.", True),
             ("OSF link", "Materials at osf.io/abcd.", True),
             ("surname inside another word (no false alarm)", "Kahnemanesque is not a word here.", False)]
    out = []
    for name, extra, expect in cases:
        t = copy.deepcopy(base)
        t.raw["original"]["citation"] = "Kahneman, D. (1979). Prospect theory. NOT REAL."
        t.raw["replication"]["project"] = "Many Labs 9"
        if extra:
            t.raw["design"]["conditions"][0]["text"] += " " + extra
        hits = scan_target(t, ["first_person_persona", "interview_profile", "minimal_no_persona"], 20261025)
        out.append({"case": name, "expected_flag": expect, "flagged": bool(hits), "terms": hits,
                    "correct": bool(hits) == expect})
    return out


def monte_carlo(sims: int) -> dict:
    """Type I error of H1 when silicon has no signal, and power curve."""
    null = simulate_power([60, 90, 120], [0.0], r_baseline=0.45, sims=sims, seed=11)
    grid = simulate_power([90], [0.25, 0.35, 0.45, 0.55, 0.65, 0.75, 0.85], r_baseline=0.45, sims=max(500, sims // 2), seed=12)
    mde = None
    for r in grid.sort_values("silicon_signal_r").itertuples():
        if r.power_adds_info_beyond_pN >= 0.80:
            mde = {"silicon_signal_r": r.silicon_signal_r, "approx_auc_silicon": r.approx_auc_silicon,
                   "power": r.power_adds_info_beyond_pN}
            break
    return {"null": null.to_dict(orient="records"), "grid_n90": grid.to_dict(orient="records"), "mde_n90_80pct": mde}


def gate_operating_characteristics(sims: int = 4000, seed: int = 7) -> list[dict]:
    """How often does the known-answer gate pass a model, by model quality
    and number of controls? Pooled control effect = fidelity x known d +
    bias + model error + sampling error (SE 0.09, about 3 prompts x 150
    per condition)."""
    rng = np.random.default_rng(seed)
    designs = {8: CONTROL_DS_8, 12: CONTROL_DS}
    kinds = {"good (fidelity 1.0, error 0.15)": (1.0, 0.0, 0.15), "weak (fidelity 0.6, bias 0.1, error 0.25)": (0.6, 0.10, 0.25),
             "very weak (fidelity 0.3, error 0.25)": (0.3, 0.0, 0.25), "no signal (random answers)": (0.0, 0.0, 0.0)}
    out = []
    for k, ds in designs.items():
        ds = np.array(ds)
        for name, (f, b, e) in kinds.items():
            for alpha in (0.05, 0.20):
                hits = 0
                for _ in range(sims):
                    est = f * ds + b + rng.normal(0, e, len(ds)) + rng.normal(0, 0.09, len(ds))
                    rho, p2 = st.spearmanr(est, ds)
                    hits += bool(rho > 0 and (p2 / 2) < alpha)
                out.append({"n_controls": k, "model": name, "alpha": alpha, "pass_rate": hits / sims})
    return out


def memo_disguise_check() -> list[dict]:
    """Per model, error against the published replication effect on famous
    vs other findings, original vs disguised materials (world W3)."""
    tr = pd.read_csv(OUT / "memo" / "targets" / "truth.csv")
    rows = []
    for tag in ("primary", "disg"):
        c = pd.read_csv(RUNS_DIR / "validation_memo" / "analysis" / tag / "cells.csv")
        c = c[(c.role == "target") & c.excluded.fillna("").eq("")]
        g = c.groupby(["model_id", "target_id"]).d.mean().reset_index().merge(tr, on="target_id")
        for (m, fam), h in g.groupby(["model_id", "famous"]):
            rows.append({"materials": "original" if tag == "primary" else "disguised", "model_id": m,
                         "famous": bool(fam), "n": len(h), "mae_vs_published": float(np.mean(np.abs(h.d - h.rep_d))),
                         "r_vs_published": float(np.corrcoef(h.d, h.rep_d)[0, 1])})
    return rows


def figures(results: dict) -> list[str]:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return []
    FIG.mkdir(parents=True, exist_ok=True)
    made = []
    fig, axes = plt.subplots(1, 2, figsize=(10, 4), dpi=130)
    for ax, world in zip(axes, ["informative", "null"]):
        tr = pd.read_csv(OUT / world / "targets" / "truth.csv")
        pr = pd.read_csv(RUNS_DIR / f"validation_{world}" / "analysis" / "primary" / "predictions.csv").merge(tr, on="target_id")
        y = (pr.rep_d > 0) & (2 * st.norm.sf(abs(pr.rep_d) / np.sqrt(2 / pr.rep_n_per_cond)) < .05)
        ax.scatter(pr.signal, pr.silicon_d, c=np.where(y, "#2f7d4f", "#b4453a"), s=18)
        lim = [min(pr.signal.min(), pr.silicon_d.min()) - .1, max(pr.signal.max(), pr.silicon_d.max()) + .1]
        ax.plot(lim, lim, ls="--", color="#999")
        ax.set_title(f"{world}: pooled silicon effect vs injected signal")
        ax.set_xlabel("injected signal (d)")
        ax.set_ylabel("pipeline's pooled silicon d")
    fig.tight_layout()
    fig.savefig(FIG / "validation_recovery.png")
    plt.close(fig)
    made.append("figures/validation_recovery.png")
    fig, ax = plt.subplots(figsize=(6, 4), dpi=130)
    for world, col in [("informative", "#3b6ea5"), ("null", "#999999"), ("memo", "#c27c2c")]:
        p = OUT / world / "targets" / "truth.csv"
        if not p.exists():
            continue
        sd = [d for d in (RUNS_DIR / f"validation_{world}" / "scores").iterdir()][0]
        per = pd.read_csv(sd / "per_target.csv").dropna(subset=["p_replicate"])
        bins = np.linspace(0, 1, 6)
        idx = np.clip(np.digitize(per.p_replicate, bins) - 1, 0, 4)
        xs = [per.p_replicate[idx == i].mean() for i in range(5) if (idx == i).any()]
        ys = [per.direction_and_p05[idx == i].mean() for i in range(5) if (idx == i).any()]
        ax.plot(xs, ys, marker="o", color=col, label=world)
    ax.plot([0, 1], [0, 1], ls="--", color="#bbb")
    ax.set_xlabel("forecast P(replicate)")
    ax.set_ylabel("observed replication rate")
    ax.legend()
    ax.set_title("Calibration of silicon forecasts (synthetic worlds)")
    fig.tight_layout()
    fig.savefig(FIG / "validation_calibration.png")
    plt.close(fig)
    made.append("figures/validation_calibration.png")
    return made


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--targets", type=int, default=90)
    ap.add_argument("--max-n", type=int, default=150)
    ap.add_argument("--mc-sims", type=int, default=2000)
    ap.add_argument("--seed", type=int, default=20261103)
    ap.add_argument("--tau-only", action="store_true", help="only re-run the tau-floor sensitivity on existing runs")
    args = ap.parse_args()
    if args.tau_only:
        setup_logging()
        res = json.loads((DOCS / "validation_results.json").read_text())
        res["tau_floor_sensitivity"] = [r for w in ("informative", "null", "memo") for r in tau_floor_sensitivity(w)]
        write_json(DOCS / "validation_results.json", res)
        print(pd.DataFrame(res["tau_floor_sensitivity"]).to_string())
        return
    setup_logging()
    results = {"utc": utc_now(), "author": author_lines(), "settings": vars(args), "worlds": {}}
    for k, world in enumerate(["informative", "null", "memo"]):
        results["worlds"][world] = run_world(world, args.targets, args.seed + k, args.max_n)
    results["tau_floor_sensitivity"] = [r for w in results["worlds"] for r in tau_floor_sensitivity(w)]
    results["leak_scan"] = leak_scan_tests()
    results["monte_carlo"] = monte_carlo(args.mc_sims)
    results["gate_operating_characteristics"] = gate_operating_characteristics()
    results["memo_disguise_check"] = memo_disguise_check()
    results["figures"] = figures(results)
    write_json(DOCS / "validation_results.json", results)
    print(json.dumps({w: {"H1": r["H1"], "minutes": r["minutes"]} for w, r in results["worlds"].items()}, indent=1, default=str))


if __name__ == "__main__":
    main()
