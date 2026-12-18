# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Rolling locked waves (D25, PROTOCOL 5.5): the stopping rule, wave
ownership of targets, between-wave change detection, and scoring several
waves together."""
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from oracle import waves as W  # noqa: E402
from oracle.config import load_config  # noqa: E402
from oracle.score import score  # noqa: E402
from oracle.targets import load_targets  # noqa: E402
from oracle.util import sha256_file, sha256_text  # noqa: E402
from oracle.verification import layer2_scores  # noqa: E402

RULE = {"main_test_targets": 3, "main_test_end_date": "2030-06-30"}


def _frame(locks, pubs):
    return pd.DataFrame({"wave_lock_date": locks, "date_public": pubs})


def test_registered_rule_is_60_or_end_date():
    w = W.rule(load_config().raw)
    assert w["main_test_targets"] == 60
    assert w["main_test_end_date"] == "2028-12-31"


def test_goal_reached_sets_stop_date_and_keeps_ties():
    df = _frame(["2027-01-01"] * 5, ["2026-06-01", "2027-03-01", "2027-03-01", "2027-03-01", "2027-09-01"])
    ok = pd.Series(True, index=df.index)
    count, main, s = W.stopping(df, ok, RULE, today="2027-10-01")
    # post-cutoff outcome public before the lock counts from the lock date
    assert count.iloc[0] == "2027-01-01"
    assert s["due"] and s["status"] == "MAIN TEST"
    assert s["stop_date"] == "2027-03-01"
    # the goal is 3, but all ties on the stop date are in: 4 targets; the later one is an update
    assert int(main.sum()) == 4 and not main.iloc[4]
    assert s["n_after_stop"] == 1


def test_interim_before_goal_and_end_date():
    df = _frame(["2027-01-01"] * 2, ["2027-02-01", "2027-03-01"])
    count, main, s = W.stopping(df, pd.Series(True, index=df.index), RULE, today="2027-04-01")
    assert not s["due"] and s["status"] == "INTERIM" and s["stop_date"] is None
    assert not main.any()


def test_end_date_stops_with_what_counts():
    df = _frame(["2030-01-01"] * 3, ["2030-02-01", "2030-07-15", "2030-08-01"])
    count, main, s = W.stopping(df, pd.Series(True, index=df.index), RULE, today="2030-09-01")
    # the third target counts on 2030-08-01, after the end date: the end date wins
    assert s["due"] and s["stop_date"] == "2030-06-30"
    assert main.tolist() == [True, False, False]


def test_unscorable_targets_never_count():
    df = _frame(["2027-01-01"] * 4, ["2027-02-01"] * 4)
    ok = pd.Series([True, True, False, True], index=df.index)
    _, main, s = W.stopping(df, ok, RULE, today="2027-03-01")
    assert s["n_counted_so_far"] == 3 and main.tolist() == [True, True, False, True]


# ---------------------------------------------------------------- synthetic waves
PIPE = ["config/study.yaml", "src/oracle/waves.py"]


def _make_wave(tmp: Path, name: str, utc: str, preds: pd.DataFrame, manifest_extra=None, model_set="primary"):
    f = tmp / name
    f.mkdir()
    preds.insert(0, "freeze_id", name)
    preds.to_csv(f / "predictions_primary.csv", index=False)
    lines = [f"{sha256_file(ROOT / p)}  {p}" for p in PIPE] + (manifest_extra or [])
    manifest = "\n".join(lines) + "\n"
    (f / "MANIFEST.sha256").write_text(manifest, encoding="utf-8")
    (f / "ROOT_HASH.txt").write_text(sha256_text(manifest) + "\n", encoding="utf-8")
    (f / "freeze.json").write_text(json.dumps({"freeze_id": name, "utc": utc, "dry_run": True, "run_id": "none",
                                               "model_set": model_set, "root_hash_sha256": sha256_text(manifest)}))
    return f


@pytest.fixture()
def demo():
    ts = [t for t in load_targets([ROOT / "targets" / "demo"]) if t.role == "target"]
    rng = np.random.default_rng(7)
    rows = []
    for t in ts:
        p = float(rng.uniform(0.1, 0.9))
        rows.append({"target_id": t.id, "arm": "post_cutoff", "role": "target", "design": t.design_type,
                     "rep_planned_n_per_condition": 100, "p_replicate": p, "baseline_pN_p_replicate": float(rng.uniform(0.2, 0.8)),
                     "baseline_base_rate": 0.5, "silicon_d": float(rng.normal(0.3, 0.2)), "pred_effect_d": float(rng.normal(0.3, 0.2)),
                     "original_effect_d": 0.4,
                     "baseline_pN_d": 0.4, "discrepancy_z": float(rng.normal())})
    oc = pd.read_csv(ROOT / "targets" / "demo" / "demo_outcomes.csv")
    return ts, pd.DataFrame(rows), oc


def test_first_wave_owns_a_target_and_changes_are_reported(tmp_path, demo):
    ts, preds, _ = demo
    w0 = _make_wave(tmp_path, "w0", "2027-01-10T00:00:00Z", preds.iloc[:8].copy(),
                    [f"{'a' * 64}  targets/specs/X.yaml"])
    w1 = _make_wave(tmp_path, "w1", "2027-04-10T00:00:00Z", preds.iloc[6:].copy(),
                    [f"{'b' * 64}  targets/specs/X.yaml", f"{'c' * 64}  src/oracle/new_module.py"])
    (w1 / "OSF_REGISTERED_DATE.txt").write_text("2027-04-12\n")
    assert W.lock_date(w1) == "2027-04-12"
    allp, dups = W.load_predictions([w1, w0])            # order given does not matter
    assert len(allp) == len(preds) and allp.target_id.is_unique
    assert {d["target_id"] for d in dups} == set(preds.target_id.iloc[6:8])
    assert all(d["kept_wave"] == 0 for d in dups)
    ch = W.between_wave_changes([w0, w1])
    kinds = {(c["kind"], c["file"]) for c in ch}
    assert ("target spec", "targets/specs/X.yaml") in kinds
    assert ("pipeline", "src/oracle/new_module.py") in kinds


def test_series_guard_refuses_mixed_model_sets(tmp_path, demo):
    _, preds, _ = demo
    a = _make_wave(tmp_path, "a", "2027-01-10T00:00:00Z", preds.iloc[:3].copy())
    b = _make_wave(tmp_path, "b", "2027-02-10T00:00:00Z", preds.iloc[3:6].copy(), model_set="robustness")
    assert W.check_series([a, b])


def test_scoring_two_waves_main_test_and_interim(tmp_path, demo):
    ts, preds, oc = demo
    w0 = _make_wave(tmp_path, "w0", "2027-01-10T00:00:00Z", preds.iloc[:9].copy())
    w1 = _make_wave(tmp_path, "w1", "2027-04-10T00:00:00Z", preds.iloc[9:].copy())
    # wave 0 outcomes were public before its lock (post-cutoff); wave 1 outcomes later in 2027
    oc = oc.copy()
    oc.loc[oc.target_id.isin(preds.target_id.iloc[:9]), "date_public"] = "2026-12-01"
    late = preds.target_id.iloc[9:].tolist()
    for k, tid in enumerate(late):
        oc.loc[oc.target_id == tid, "date_public"] = f"2027-0{5 + k % 3}-01"
    oc_path = tmp_path / "outcomes.csv"
    oc.to_csv(oc_path, index=False)
    cfg = load_config(only_models=["mock"])
    cfg.raw["scoring"]["bootstrap_reps"] = 200
    cfg.raw["waves"] = {"main_test_targets": 11, "main_test_end_date": "2030-12-31"}
    out = tmp_path / "scores"
    res = score(cfg, [w1, w0], oc_path, ts, out, today="2027-12-01")
    sr = res["stopping_rule"]
    assert res["analysis_status"] == "MAIN TEST" and sr["due"]
    per = pd.read_csv(out / "per_target.csv")
    # the 11th target counts on a wave-1 outcome date; later targets are a labelled update
    assert per.in_main_test.sum() == sr["n_main_test"] >= 11
    assert sr["n_main_test"] + sr["n_after_stop"] == len(preds)
    assert "lr_stat" in res["H1_incremental_validity"]
    assert all(c["passed"] for c in layer2_scores(cfg, out))
    m = pd.read_csv(out / "metrics.csv")
    assert (m[(m.subset == "all") & (m.forecaster == "silicon_primary")].n == sr["n_main_test"]).all()
    # same freezes, before the goal is reached: interim, no confirmatory tests
    cfg.raw["waves"] = {"main_test_targets": 60, "main_test_end_date": "2030-12-31"}
    res2 = score(cfg, [w0, w1], oc_path, ts, tmp_path / "scores2", today="2027-12-01")
    assert res2["analysis_status"].startswith("INTERIM")
    assert "skipped" in res2["H1_incremental_validity"] and "skipped" in res2["H3_disagreement"]
    b = tmp_path / "scores2" / "bootstrap_comparisons.csv"
    assert b.stat().st_size <= 1   # no bootstrap tests in an interim run
