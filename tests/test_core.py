# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
import math
import sys
from pathlib import Path

import numpy as np
import pytest
from scipy import stats as st

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from oracle import stats as S  # noqa: E402
from oracle.personas import assign_condition, sample_persona  # noqa: E402
from oracle.prompts import parse_answer  # noqa: E402
from oracle.util import derive_seed, sha256_text  # noqa: E402


def test_seed_is_deterministic_and_label_sensitive():
    assert derive_seed(1, "a", 2) == derive_seed(1, "a", 2)
    assert derive_seed(1, "a", 2) != derive_seed(1, "a", 3)
    assert derive_seed(1, "a", 2) != derive_seed(2, "a", 2)


def test_persona_reproducible():
    pop = {"age": {"mean": 30, "sd": 5, "min": 18, "max": 60}, "female_share": 0.5}
    assert sample_persona(7, "T", 3, pop) == sample_persona(7, "T", 3, pop)
    ages = [sample_persona(7, "T", i, pop).age for i in range(500)]
    assert 18 <= min(ages) and max(ages) <= 60
    assert abs(np.mean(ages) - 30) < 1.5


def test_balanced_assignment():
    conds = ["a", "b"]
    got = [assign_condition(1, "T", i, conds) for i in range(200)]
    assert got.count("a") == 100


CHOICE = {"type": "choice", "options": ["A", "B"], "target_option": "A"}
LIKERT = {"type": "likert", "scale_min": 1, "scale_max": 7}


@pytest.mark.parametrize("text,expected", [
    ('{"answer": "A"}', {"answer": "A"}),
    ('Sure! {"answer": "b"}', {"answer": "B"}),
    ('{"answer": "Program A"}', {"answer": "A"}),
    ('{"answer": "C"}', None),
    ("no json here", None),
    ('{"other": "A"}', None),
])
def test_parse_choice(text, expected):
    assert parse_answer(text, CHOICE, ["answer"]) == expected


def test_parse_likert_strict():
    assert parse_answer('{"answer": 5}', LIKERT, ["answer"]) == {"answer": 5}
    assert parse_answer('{"answer": 8}', LIKERT, ["answer"]) is None
    assert parse_answer('{"answer": 4.5}', LIKERT, ["answer"]) is None
    assert parse_answer('{"q1": 2, "q2": 6}', LIKERT, ["q1", "q2"]) == {"q1": 2, "q2": 6}


def test_between_continuous_matches_scipy():
    rng = np.random.default_rng(0)
    a, b = rng.normal(0.5, 1, 200), rng.normal(0, 1, 200)
    e = S.between_continuous(a, b)
    assert math.isclose(e.p, st.ttest_ind(a, b, equal_var=False).pvalue, rel_tol=1e-9)
    assert 0.3 < e.d < 0.7


def test_assurance_equals_power_without_uncertainty():
    n = 64
    se = S.se_d_design(n, "between")
    power = st.norm.cdf(0.5 / se - st.norm.isf(0.025))
    assert math.isclose(S.assurance(0.5, 0.0, se), power, rel_tol=1e-9)
    # more uncertainty pulls a high-power forecast toward 0.5
    assert S.assurance(0.5, 0.1, se) < power


def test_brier_auc():
    p, y = np.array([0.9, 0.8, 0.2, 0.1]), np.array([1, 1, 0, 0])
    assert S.auc(p, y) == 1.0
    assert math.isclose(S.brier(p, y), (0.01 + 0.04 + 0.04 + 0.01) / 4)


def test_freeze_detects_tampering(tmp_path):
    from oracle.registry import verify
    f = tmp_path / "data.csv"
    f.write_text("x,1\n")
    import hashlib
    h = hashlib.sha256(f.read_bytes()).hexdigest()
    fz = tmp_path / "fz"
    fz.mkdir()
    manifest = f"{h}  data.csv\n"
    (fz / "MANIFEST.sha256").write_text(manifest)
    (fz / "ROOT_HASH.txt").write_text(sha256_text(manifest))
    assert verify(fz, tmp_path)["verified"]
    f.write_text("x,2\n")
    r = verify(fz, tmp_path)
    assert not r["verified"] and r["files_changed"] == ["data.csv"]
