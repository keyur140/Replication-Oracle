# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Tests for the guards added after the music-study and MEWS reviews."""
import copy
"""One-sample designs: a single condition whose mean answer is tested against
a fixed reference value (for example a scale midpoint)."""
import copy
import sys
from pathlib import Path

import numpy as np
from scipy import stats as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from oracle import stats as S  # noqa: E402
from oracle.analyze import cell_effect  # noqa: E402
from oracle.guards import scan_target  # noqa: E402
from oracle.personas import sample_persona  # noqa: E402
from oracle.prompts import build_messages  # noqa: E402
from oracle.simulate import n_participants  # noqa: E402
from oracle.targets import Target, _check  # noqa: E402

RAW = {
    "id": "TEST_ONE_SAMPLE", "arm": "live", "role": "target",
    "original": {"citation": "Test (2000).", "effect_d": 0.5, "n_total": 50, "p_value": 0.001},
    "replication": {"status": "live", "planned_n_per_condition": 100},
    "population": {"description": "test", "countries": {"United States": 1.0}},
    "design": {
        "type": "one_sample",
        "conditions": [{"id": "only", "text": "Two people did something together."}],
        "dv": {"type": "likert", "question": "Who is more responsible?", "scale_min": 1, "scale_max": 7,
               "labels": ["Definitely A", "Definitely B"]},
        "hypothesis": {"reference": 4, "side": "below", "direction": "mean below the midpoint"},
    },
}


def _target(raw=RAW):
    return Target(raw=copy.deepcopy(raw), path=Path("TEST_ONE_SAMPLE.yaml"))


def test_one_sample_spec_is_valid():
    assert _check(copy.deepcopy(RAW), Path("x.yaml")) == []


def test_one_sample_spec_needs_reference_side_and_one_condition():
    bad = copy.deepcopy(RAW)
    del bad["design"]["hypothesis"]["reference"]
    assert any("reference" in e for e in _check(bad, Path("x.yaml")))
    bad = copy.deepcopy(RAW)
    bad["design"]["hypothesis"]["side"] = "sideways"
    assert any("side" in e for e in _check(bad, Path("x.yaml")))
    bad = copy.deepcopy(RAW)
    bad["design"]["conditions"].append({"id": "second", "text": "x"})
    assert any("exactly 1 condition" in e for e in _check(bad, Path("x.yaml")))


def test_between_spec_still_needs_two_conditions_and_contrast():
    bad = copy.deepcopy(RAW)
    bad["design"]["type"] = "between"
    errs = _check(bad, Path("x.yaml"))
    assert any("at least 2 conditions" in e for e in errs)
    assert any("contrast" in e for e in errs)


def test_one_sample_stat_matches_scipy_and_sign():
    x = np.random.default_rng(7).normal(3.4, 1.2, 80)
    e = S.one_sample(x, 4.0, -1.0)           # claim: below 4
    t, p = st.ttest_1samp(x, 4.0)
    assert e.test == "one_sample_t"
    assert abs(e.p - p) < 1e-12 and abs(e.stat + t) < 1e-9
    assert abs(e.d - (4.0 - x.mean()) / x.std(ddof=1)) < 1e-12
    assert e.d > 0                            # in the claimed direction
    assert S.one_sample(x, 4.0, +1.0).d < 0   # opposite claim flips the sign
    assert e.mean_a == float(x.mean()) and e.mean_b == 4.0


def test_one_sample_cell_effect_and_prompt():
    t = _target()
    assert n_participants.__name__  # imported
    persona = sample_persona(1, t.id, 0, t.population)
    msgs, _ = build_messages("minimal_no_persona", t, persona, ["only"])
    text = " ".join(m["content"] for m in msgs)
    assert "Two people did something together." in text and "Who is more responsible?" in text
    assert scan_target(t, ["minimal_no_persona"], 1) == []
    recs = [{"valid": True, "answers": {"only": v}, "conditions_shown": ["only"]} for v in [2, 3, 3, 4, 2, 3, 5, 3]]
    recs.append({"valid": False, "answers": {}, "conditions_shown": ["only"]})
    out = cell_effect(t, recs)
    assert out["ok"] and out["test"] == "one_sample_t" and out["n_valid"] == 8
    assert out["d"] > 0 and out["mean_b"] == 4.0


# --- one-sample designs with a choice outcome (added in 1.5.0) -------------------------
RAW_CHOICE = copy.deepcopy(RAW)
RAW_CHOICE["id"] = "TEST_ONE_SAMPLE_CHOICE"
RAW_CHOICE["design"]["dv"] = {"type": "choice", "question": "Which?", "options": ["More", "Less"],
                              "target_option": "More"}
RAW_CHOICE["design"]["hypothesis"] = {"reference": 0.5, "side": "above", "direction": "most choose More"}


def test_one_sample_choice_spec_valid_and_reference_checked():
    assert _check(copy.deepcopy(RAW_CHOICE), Path("x.yaml")) == []
    bad = copy.deepcopy(RAW_CHOICE)
    bad["design"]["hypothesis"]["reference"] = 4
    assert any("strictly between 0 and 1" in e for e in _check(bad, Path("x.yaml")))


def test_one_sample_binary_stat():
    x = np.array([1.0] * 43 + [0.0] * 6)
    e = S.one_sample_binary(x, 0.5, +1.0)
    assert e.test == "one_sample_binomial"
    assert abs(e.p - st.binomtest(43, 49, 0.5).pvalue) < 1e-12
    expect = np.log(43.5 / 6.5) * np.sqrt(3) / np.pi
    assert abs(e.d - expect) < 1e-12 and e.d > 0
    assert S.one_sample_binary(x, 0.5, -1.0).d < 0
    assert e.mean_a == 43 / 49 and e.mean_b == 0.5


def test_one_sample_choice_cell_effect():
    t = Target(raw=copy.deepcopy(RAW_CHOICE), path=Path("x.yaml"))
    recs = [{"valid": True, "answers": {"only": v}, "conditions_shown": ["only"]}
            for v in ["More"] * 30 + ["Less"] * 10]
    out = cell_effect(t, recs)
    assert out["ok"] and out["test"] == "one_sample_binomial" and out["mean_a"] == 0.75
    assert out["d"] > 0


# --- per-condition answer options (v1.6.0) --------------------------------
def test_condition_options_prompt_and_parse():
    import yaml
    from oracle.prompts import dv_for, parse_answer
    root = Path(__file__).resolve().parents[1]
    path = root / "targets/specs/PC_CORE_Arkes1996_S3_tent.yaml"
    spec = yaml.safe_load(path.read_text())
    assert _check(copy.deepcopy(spec), path) == []
    t = Target(raw=copy.deepcopy(spec), path=path)
    persona = sample_persona(1, t.id, 0, t.population)
    msgs, keys = build_messages("minimal_no_persona", t, persona, ["roofer_utility"])
    assert "sell the tent material to the roofer" in msgs[1]["content"]
    assert "sell for its scrap value" not in msgs[1]["content"]
    dv = dv_for(t, ["scrap_waste"])
    assert parse_answer('{"answer": "Abandon the project and sell for its scrap value of $10,000"}', dv, keys) is not None
    assert parse_answer('{"answer": "Abandon the project and sell the tent material to the roofer for $10,000"}', dv, keys) is None
    bad = copy.deepcopy(spec)
    bad["design"]["conditions"][0]["options"] = bad["design"]["conditions"][0]["options"][1:]
    assert any("as long as dv.options" in e for e in _check(bad, path))


# --- composite (multi-item) ratings (v1.6.0) --------------------------------
def test_composite_rating_prompt_parse_and_value():
    from oracle.prompts import composite_value, parse_answer
    raw = copy.deepcopy(RAW)
    raw["design"]["type"] = "between"
    raw["design"]["conditions"] = [{"id": "a", "text": "Story A."}, {"id": "b", "text": "Story B."}]
    raw["design"]["hypothesis"] = {"contrast": ["a", "b"], "direction": "a higher"}
    raw["design"]["dv"] = {"type": "likert", "scale_min": 1, "scale_max": 7, "labels": ["not at all", "very much"],
                           "question": "How do you feel?", "items": ["grateful", "thankful", "resentful"],
                           "reverse_items": [3]}
    assert _check(copy.deepcopy(raw), Path("x.yaml")) == []
    t = Target(raw=copy.deepcopy(raw), path=Path("X.yaml"))
    persona = sample_persona(1, t.id, 0, t.population)
    msgs, keys = build_messages("minimal_no_persona", t, persona, ["a"])
    assert keys == ["i1", "i2", "i3"]
    assert "1. grateful" in msgs[1]["content"] and "3. resentful" in msgs[1]["content"]
    parsed = parse_answer('{"i1": 7, "i2": 6, "i3": 2}', t.dv, keys)
    assert composite_value(t.dv, parsed) == (7 + 6 + 6) / 3
    sub = copy.deepcopy(t.dv); sub["composite_items"] = [1, 2]
    assert composite_value(sub, parsed) == 6.5
    bad = copy.deepcopy(raw)
    bad["design"]["dv"]["reverse_items"] = [4]
    assert any("reverse_items" in e for e in _check(bad, Path("x.yaml")))
    bad = copy.deepcopy(raw)
    bad["design"]["dv"]["type"] = "numeric"
    assert any("composite" in e for e in _check(bad, Path("x.yaml")))
