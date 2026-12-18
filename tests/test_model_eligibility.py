# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Per-model date rule (D27): a model never forecasts a target whose results
were public on or before its own training cutoff."""
import copy
import dataclasses
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from oracle.analyze import analyze  # noqa: E402
from oracle.config import load_config  # noqa: E402
from oracle.score import score  # noqa: E402
from oracle.simulate import responses_path, simulate  # noqa: E402
from oracle.targets import eligibility_report, eligible_models, load_targets, model_may_forecast  # noqa: E402
from oracle.util import ROOT, sha256_file, sha256_text  # noqa: E402
from oracle.verification import layer2_scores  # noqa: E402


def _post(date):
    t = next(t for t in load_targets([ROOT / "targets" / "demo"]) if t.role == "target")
    t = copy.deepcopy(t)
    t.raw["replication"]["first_public_date"] = date
    return t


def test_rule_is_strictly_after_the_models_own_cutoff():
    t = _post("2024-06-30")
    assert model_may_forecast(t, "2024-06-29")
    assert not model_may_forecast(t, "2024-06-30")        # same day: the model may have seen it
    assert not model_may_forecast(t, "2025-01-31")
    live = copy.deepcopy(t)
    live.raw["arm"] = "live"
    assert model_may_forecast(live, "2099-12-31")          # live results are not public at all


def test_primary_set_may_use_every_model_for_every_approved_target():
    """The confirmatory analysis is untouched by D27: every approved target is
    after every primary model's cutoff."""
    cfg = load_config()
    ms = [m for m in cfg.enabled_models() if not m.is_mock]
    rows = eligibility_report(load_targets(), cfg.latest_cutoff(), ms)
    tg = [r for r in rows if r["role"] == "target"]
    assert tg and all(r["eligible"] and r["use"] == "all" for r in tg)


def test_robustness_set_counts_follow_each_models_cutoff():
    cfg = load_config(model_set="robustness")
    ms = cfg.enabled_models()
    ts = [t for t in load_targets() if t.role == "target"]
    for t in ts:
        want = [m.id for m in ms if t.arm != "post_cutoff"
                or str(t.replication["first_public_date"]) > m.training_cutoff]
        assert eligible_models(t, ms) == want
    rows = eligibility_report(ts, cfg.latest_cutoff(), ms)
    # the set-level rule is the special case "every model may forecast it"
    assert all(r["eligible"] == (r["use"] == "all") for r in rows)


def _two_mocks(cutoff_late):
    cfg = load_config(only_models=["mock"])
    late = dataclasses.replace(cfg.models[[m.id for m in cfg.models].index("mock")],
                               id="mock_late", training_cutoff=cutoff_late, extra=dict(cfg.models[0].extra))
    cfg.models.append(late)
    return cfg


def test_simulate_skips_and_analysis_drops_cells_after_a_models_cutoff(tmp_path):
    ts = load_targets([ROOT / "targets" / "demo"])
    tg = [t for t in ts if t.role == "target"]
    first = tg[0]
    first.raw["replication"]["first_public_date"] = "2026-03-01"       # after mock_late's cutoff
    # 1) simulate with the late model's real cutoff: it is never asked about the other targets
    cfg = _two_mocks("2026-01-15")
    s = simulate(cfg, ts, tmp_path / "a", limit_per_cell=12)
    skipped = {k for k, v in s.items() if "skipped" in v}
    assert skipped == {f"{t.id}/mock_late" for t in tg[1:]}
    assert responses_path(tmp_path / "a", first.id, "mock_late", cfg.prompt_styles[0]).exists()
    assert not responses_path(tmp_path / "a", tg[1].id, "mock_late", cfg.prompt_styles[0]).exists()
    # 2) answers that exist anyway (e.g. a cutoff corrected later) are dropped by the analysis
    early = _two_mocks("1900-01-01")
    simulate(early, ts, tmp_path / "b", limit_per_cell=12)
    analyze(cfg, ts, tmp_path / "b")
    cells = pd.read_csv(tmp_path / "b" / "analysis" / "primary" / "cells.csv")
    late_cells = cells[(cells.model_id == "mock_late") & (cells.role == "target")]
    dropped = late_cells[late_cells.excluded == "results_public_before_model_cutoff"]
    assert set(dropped.target_id) == {t.id for t in tg[1:]}
    assert not (late_cells[late_cells.target_id == first.id].excluded == "results_public_before_model_cutoff").any()
    preds = pd.read_csv(tmp_path / "b" / "analysis" / "primary" / "predictions.csv").set_index("target_id")
    assert preds.loc[first.id, "n_models_eligible"] == 2 and preds.loc[tg[1].id, "n_models_eligible"] == 1
    assert (preds.loc[[t.id for t in tg], "n_models_in_set"] == 2).all()
    assert preds.loc[tg[1].id, "models_eligible"] == "mock"
    # a target no model may forecast gets no silicon forecast, with the reason
    none = _two_mocks("2026-01-15")
    none.models[[m.id for m in none.models].index("mock")].training_cutoff = "2026-02-01"
    analyze(none, ts, tmp_path / "b")                                  # same answers, re-analysed
    p2 = pd.read_csv(tmp_path / "b" / "analysis" / "primary" / "predictions.csv").set_index("target_id")
    assert np.isnan(p2.loc[tg[1].id, "p_replicate"]) and "D27" in p2.loc[tg[1].id, "note"]


def _wave(tmp: Path, preds: pd.DataFrame) -> Path:
    f = tmp / "w0"
    f.mkdir()
    preds.insert(0, "freeze_id", "w0")
    preds.to_csv(f / "predictions_primary.csv", index=False)
    manifest = f"{sha256_file(ROOT / 'oracle.py')}  oracle.py\n"
    (f / "MANIFEST.sha256").write_text(manifest, encoding="utf-8")
    (f / "ROOT_HASH.txt").write_text(sha256_text(manifest) + "\n", encoding="utf-8")
    (f / "freeze.json").write_text(json.dumps({"freeze_id": "w0", "utc": "2027-01-10T00:00:00Z", "dry_run": True,
                                               "run_id": "none", "model_set": "robustness",
                                               "root_hash_sha256": sha256_text(manifest)}))
    return f


def test_robustness_set_reports_on_the_primary_stop_date_with_a_common_subset(tmp_path):
    ts = [t for t in load_targets([ROOT / "targets" / "demo"]) if t.role == "target"]
    rng = np.random.default_rng(11)
    rows = []
    for k, t in enumerate(ts):
        rows.append({"target_id": t.id, "arm": "post_cutoff", "role": "target", "design": t.design_type,
                     "rep_planned_n_per_condition": 100, "p_replicate": float(rng.uniform(0.1, 0.9)),
                     "baseline_pN_p_replicate": float(rng.uniform(0.2, 0.8)), "baseline_base_rate": 0.5,
                     "silicon_d": float(rng.normal(0.3, 0.2)), "pred_effect_d": float(rng.normal(0.3, 0.2)),
                     "original_effect_d": float(rng.normal(0.5, 0.1)), "baseline_pN_d": float(rng.normal(0.4, 0.1)),
                     "discrepancy_z": 0.0, "n_models_in_set": 5, "n_models_eligible": 5 if k % 2 else 4})
    oc = pd.read_csv(ROOT / "targets" / "demo" / "demo_outcomes.csv")
    oc["date_public"] = ["2027-03-01" if k < 6 else "2027-09-01" for k in range(len(oc))]
    oc_path = tmp_path / "outcomes.csv"
    oc.to_csv(oc_path, index=False)
    f = _wave(tmp_path, pd.DataFrame(rows))
    cfg = load_config(only_models=["mock"])
    cfg.raw["scoring"]["bootstrap_reps"] = 100
    res = score(cfg, f, oc_path, ts, tmp_path / "s", today="2027-12-01", stop_date="2027-06-30")
    sr = res["stopping_rule"]
    assert sr["due"] and sr["stop_date"] == "2027-06-30" and sr["stop_date_from"] == "primary series"
    per = pd.read_csv(tmp_path / "s" / "per_target.csv")
    assert per.in_main_test.sum() == sr["n_main_test"] == 6          # only outcomes counted by the primary stop date
    m = pd.read_csv(tmp_path / "s" / "metrics.csv")
    common = m[(m.subset == "all_models_eligible") & (m.forecaster == "silicon_primary")]
    assert not common.empty and (common.n == 3).all()                 # targets every model may forecast
    assert all(c["passed"] for c in layer2_scores(cfg, tmp_path / "s"))   # independent recomputation agrees
    # before the primary stop date the robustness set is interim too
    res2 = score(cfg, f, oc_path, ts, tmp_path / "s2", today="2027-05-01", stop_date="2027-06-30")
    assert res2["analysis_status"].startswith("INTERIM")


def test_cli_refuses_a_stop_date_for_the_primary_set():
    import subprocess
    r = subprocess.run([sys.executable, str(ROOT / "oracle.py"), "score", "--freeze", "x", "--outcomes", "y",
                        "--stop-date", "2027-06-30"], capture_output=True, text=True, cwd=ROOT)
    assert r.returncode != 0 and "only for the robustness set" in (r.stderr + r.stdout)
