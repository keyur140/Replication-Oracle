# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Tests for the guards added after the music-study and MEWS reviews."""
import copy
import sys
from pathlib import Path

import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from oracle.config import ModelSpec  # noqa: E402
from oracle.guards import known_answer_check, modal_shares, scan_target  # noqa: E402
from oracle.targets import _check, disguised_set, load_targets  # noqa: E402

STYLES = ["first_person_persona", "interview_profile", "minimal_no_persona"]


@pytest.fixture
def demo():
    return load_targets([ROOT / "targets" / "demo"])


def test_leak_scan_clean_and_planted(demo):
    t = copy.deepcopy(demo[0])
    assert scan_target(t, STYLES, 1) == []
    t.raw["design"]["conditions"][0]["text"] += " This is a replication."
    assert "replicat" in scan_target(t, STYLES, 1)


def test_leak_scan_surname_whole_word_only(demo):
    t = copy.deepcopy(demo[0])
    t.raw["original"]["citation"] = "Kahneman, D. (1979). Title."
    t.raw["design"]["conditions"][0]["text"] += " Kahnemanesque."
    assert scan_target(t, STYLES, 1) == []
    t.raw["design"]["conditions"][0]["text"] += " Kahneman said so."
    assert "Kahneman" in scan_target(t, STYLES, 1)


def test_leak_allow_list(demo):
    t = copy.deepcopy(demo[0])
    t.raw["design"]["conditions"][0]["text"] += " osf.io"
    t.raw.setdefault("screening", {})["leak_allow"] = ["osf.io"]
    assert scan_target(t, STYLES, 1) == []


def test_modal_share(demo):
    t = demo[0]
    recs = [{"answers": {"treatment": 3}}] * 9 + [{"answers": {"treatment": 4}}] + [{"answers": {"control": 5}}] * 4
    ms = modal_shares(t, recs)
    assert ms["treatment"] == pytest.approx(0.9) and ms["control"] == 1.0


def test_known_answer_gate_pass_and_fail(demo):
    ctrl = [copy.deepcopy(demo[0]) for _ in range(6)]
    for i, c in enumerate(ctrl):
        c.raw["id"] = f"C{i}"
        c.raw["role"] = "positive_control"
        c.raw["known_human_effect_d"] = [0, .1, .2, .4, .6, .9][i]
    good = pd.DataFrame({"model_id": "good", "control_id": [f"C{i}" for i in range(6)],
                         "d_pooled": [0.02, .08, .25, .35, .7, .8]})
    bad = pd.DataFrame({"model_id": "bad", "control_id": [f"C{i}" for i in range(6)],
                        "d_pooled": [0.8, .5, .3, .2, .1, .0]})
    r = known_answer_check(pd.concat([good, bad]), ctrl, {"min_controls": 6, "alpha": 0.05}).set_index("model_id")
    assert r.loc["good", "passed"] and not r.loc["bad", "passed"]


def test_known_answer_gate_needs_enough_controls(demo):
    df = pd.DataFrame({"model_id": "m", "control_id": ["DEMO_POSCTRL"], "d_pooled": [0.3]})
    r = known_answer_check(df, demo, {"min_controls": 6})
    assert r.passed.iloc[0] == False and "not passed" in r.note.iloc[0]  # noqa: E712  (Amendment 1: PROTOCOL 7.2d)


def test_result_fields_refused_in_target_spec(demo):
    raw = copy.deepcopy(demo[0].raw)
    raw["replication"]["rep_effect_d"] = 0.1
    assert any("must never be in a target spec" in e for e in _check(raw, Path("x.yaml")))


def test_disguised_set_swaps_text_and_keeps_controls(demo):
    out, missing = disguised_set(demo)
    ids = {t.id for t in out}
    assert "DEMO_POSCTRL" in ids and "DEMO_13" in missing
    d1 = [t for t in out if t.id == "DEMO_01"][0]
    assert "Demo situation" in d1.conditions[0]["text"]


def test_local_digest_pinning_rule():
    m = ModelSpec(id="x", family="f", model_name="llama3.1", backend="openai_compatible", base_url=None,
                  api_key_env=None, revision="UNPINNED", training_cutoff="2023-12-31",
                  extra={"local_digest_required": True})
    assert not m.is_pinned
    m.revision = "llama3.1@2026-11-03"
    assert not m.is_pinned          # a name is not a digest
    m.revision = "sha256:" + "a" * 64
    assert m.is_pinned


def test_firth_fallback_on_separation():
    import numpy as np
    from oracle import stats as S
    r = np.random.default_rng(1)
    n = 60
    y = (r.uniform(size=n) < 0.4).astype(float)
    pb = r.uniform(0.2, 0.9, n)
    ps = np.where(y == 1, 0.8, 0.2) + r.uniform(-0.05, 0.05, n)   # perfectly separates
    res = S.incremental_validity(ps, pb, y)
    assert res["separation"] and res["method"] == "firth"
    assert np.isfinite(res["coef_new"]) and abs(res["coef_new"]) < 20 and res["p_one_sided"] < 0.001
    plain = S.incremental_validity(r.uniform(0.1, 0.9, n), pb, y)
    assert plain["method"] == "ml" and not plain["separation"]


def test_firth_matches_direct_optimiser():
    import numpy as np
    from oracle import stats as S
    from oracle.verification import _firth_independent
    r = np.random.default_rng(3)
    X1 = np.column_stack([np.ones(50), r.normal(size=50), r.normal(size=50)])
    y = (X1[:, 2] + 0.3 * r.normal(size=50) > 0).astype(float)
    _, v = S._firth_fit(X1, y)
    _, v0 = S._firth_fit(X1, y, free=np.array([True, True, False]))
    assert abs(v - _firth_independent(X1, y, False)) < 1e-4
    assert abs(v0 - _firth_independent(X1, y, True)) < 1e-4


def test_target_option_by_condition():
    from oracle.analyze import _value

    class T:
        dv = {"type": "choice", "options": ["Yes", "No"], "target_option": "Yes",
              "target_option_by_condition": {"forbid": "No"}}
    assert _value(T, "Yes", "allow") == 1.0 and _value(T, "No", "allow") == 0.0
    assert _value(T, "No", "forbid") == 1.0 and _value(T, "Yes", "forbid") == 0.0
    T.dv["target_option_by_condition"] = {"high": ["B", "C"]}
    assert _value(T, "C", "high") == 1.0 and _value(T, "A", "high") == 0.0


def test_readiness_lists_blockers(tmp_path):
    from oracle.config import load_config
    from oracle.readiness import BLOCKER, check, write
    cfg = load_config()
    cfg.models[[m.enabled for m in cfg.models].index(True)].revision = "UNPINNED"   # an unpinned model must block
    items = check(cfg)
    assert any(i["status"] == BLOCKER and "not pinned" in i["what"] for i in items)
    # rolling locked waves (D25): the target count decides when the main test runs; it no longer blocks
    # the Wave 0 freeze (only zero targets would)
    wave0 = [i for i in items if i["area"] == "targets" and "form Wave 0" in i["what"]]
    assert wave0 and wave0[0]["status"] != BLOCKER
    md, n = write(items, tmp_path)
    assert md.exists() and n >= 1
