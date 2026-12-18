# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Tests for the guards added after the music-study and MEWS reviews."""
import copy
"""Two registered model sets: primary (older cutoffs) and robustness (newer models)."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from oracle.config import config_summary, load_config  # noqa: E402


def _ids(cfg):
    return {m.id for m in cfg.enabled_models()}


def test_default_is_primary_set_only():
    cfg = load_config()
    assert cfg.model_set == "primary"
    assert all(m.model_set == "primary" for m in cfg.enabled_models())
    assert len({m.family for m in cfg.enabled_models()}) >= 4


def test_robustness_set_is_disjoint_and_all_is_the_union():
    p, r, a = (_ids(load_config(model_set=s)) for s in ("primary", "robustness", "all"))
    assert r and not (p & r)
    assert a == p | r
    assert len({m.family for m in load_config(model_set="robustness").enabled_models()}) >= 3


def test_cutoff_rule_is_per_set():
    p, r = load_config(), load_config(model_set="robustness")
    assert p.latest_cutoff() == max(m.training_cutoff for m in p.enabled_models())
    assert r.latest_cutoff() >= p.latest_cutoff()      # the newer set can only be stricter
    assert config_summary(r)["model_set"] == "robustness"


def test_only_models_overrides_the_set_and_bad_set_is_rejected():
    assert _ids(load_config(only_models=["gemma_open"])) == {"gemma_open"}
    with pytest.raises(ValueError):
        load_config(model_set="secondary")
