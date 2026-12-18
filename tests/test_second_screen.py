# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Tests for the guards added after the music-study and MEWS reviews."""
"""KP26 dual-route screening, code route: the offline parts (no network)."""
import math
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from oracle.second_screen import (is_resultish, matches_to_precision, missing_sentences,  # noqa: E402
                                  norm, numbers_in, recompute)


def test_two_proportions_matches_hand_calculation():
    r = recompute({"kind": "two_proportions", "a": [11, 29], "b": [3, 26]})
    assert r["d"] == pytest.approx(math.log(11 * 23 / (18 * 3)) * math.sqrt(3) / math.pi)
    assert r["chi2"] == pytest.approx(5.0325, abs=1e-3)
    assert r["p"] == pytest.approx(0.02488, abs=1e-4)


def test_other_kinds():
    assert recompute({"kind": "t_independent", "value": 2.97, "df": 91})["d"] == pytest.approx(0.6227, abs=1e-4)
    assert recompute({"kind": "f_1", "value": 4.92, "df2": 101})["d"] == pytest.approx(0.4414, abs=1e-4)
    assert recompute({"kind": "t_one_sample", "value": 3.83, "df": 77})["d"] == pytest.approx(0.4337, abs=1e-4)
    r = recompute({"kind": "one_proportion", "k": 43, "n": 49, "reference": 0.5})
    assert r["chi2"] == pytest.approx(27.94, abs=0.01)
    assert recompute({"kind": "chi2", "value": 4.15, "df": 1, "n": 55})["d"] == pytest.approx(0.5714, abs=1e-4)
    with pytest.raises(ValueError):
        recompute({"kind": "made_up"})


def test_precision_rule():
    assert matches_to_precision(0.43, 0.4337)
    assert not matches_to_precision(0.851, 0.8525)
    assert matches_to_precision(1.25e-07, 1.2521e-07, relative=True)
    assert not matches_to_precision(0.025, 0.0416, relative=True)


def test_quote_numbers():
    assert numbers_in({"kind": "two_proportions", "a": [11, 29], "b": [3, 26]}) == ["11", "29", "3", "26"]
    assert numbers_in({"kind": "chi2", "value": 5.0, "df": 1}) == ["5"]


def test_results_file_rule():
    assert is_resultish("PCIRR Stage 2/Data/x.sav", "x.sav")
    assert is_resultish("Stage 1/Simulated data/Arkes-real-data-completed.sav", "Arkes-real-data-completed.sav")
    assert not is_resultish("Stage 1/Simulated data/Figures/s2-choice.jpg", "s2-choice.jpg")
    assert not is_resultish("Stage 2/Simulated data/x.sav", "x.sav")
    assert is_resultish("Theses/Smith-thesis.pdf", "Smith-thesis.pdf")


def test_wording_check_and_superscript():
    t = {"design": {"conditions": [{"id": "a", "text": "Hello there. Bye now."}],
                    "dv": {"type": "choice", "question": "Pick?", "options": ["Yes", "No"]}}}
    assert missing_sentences(t, "Hello  there.\nBye now. Pick? Yes No", []) == []
    assert missing_sentences(t, "Hello there. Pick? Yes No", []) == [("a", "Bye now.")]
    assert norm("χ²(1)") == "χ2(1)"
