# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Plan lock (D29): plan, code, targets and documents are fingerprinted before any target is run."""
import shutil
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from oracle import registry as R  # noqa: E402
from oracle.config import load_config  # noqa: E402
from oracle.util import ROOT  # noqa: E402


@pytest.fixture()
def lock(monkeypatch, tmp_path):
    monkeypatch.setattr(R, "REGISTRY_DIR", tmp_path / "registry")
    out = R.lock_plan(load_config(model_set="all"), note="test", dry_run=True)
    yield out
    shutil.rmtree(out, ignore_errors=True)


def test_lock_covers_plan_code_targets_and_docs(lock):
    names = {ln.split("  ", 1)[1] for ln in (lock / "MANIFEST.sha256").read_text().splitlines()}
    for must in ["docs/PROTOCOL.md", "docs/PREREGISTRATION_OSF.md", "config/study.yaml", "config/models.yaml",
                 "src/oracle/score.py", "oracle.py", "REPRODUCE.md", "LICENSE"]:
        assert must in names, must
    assert any(n.startswith("targets/specs/") for n in names) and any(n.startswith("targets/disguises/") for n in names)
    assert not any("__pycache__" in n for n in names)
    meta = (lock / "plan.json").read_text()
    assert "robustness" in meta and "primary" in meta          # both model sets are locked
    assert R.plan_changes(lock) == []


def test_a_changed_plan_file_is_reported_and_blocks_the_forecast_freeze(lock, monkeypatch):
    m = lock / "MANIFEST.sha256"
    lines = m.read_text().splitlines()
    i = next(k for k, ln in enumerate(lines) if ln.endswith("  docs/PROTOCOL.md"))
    lines[i] = "0" * 64 + "  docs/PROTOCOL.md"                  # as if PROTOCOL.md had changed since the lock
    m.write_text("\n".join(lines) + "\n")
    (lock / "ROOT_HASH.txt").write_text(R.sha256_text(m.read_text()) + "\n")
    assert R.plan_changes(lock) == ["changed: docs/PROTOCOL.md"]
    (lock.parent / "PLAN-99999999T000000Z").mkdir()                # make it the latest non-dry lock
    for f in lock.iterdir():
        shutil.copy2(f, lock.parent / "PLAN-99999999T000000Z" / f.name)
    cfg = load_config(only_models=["mock"])
    with pytest.raises(SystemExit) as e:
        R.freeze(cfg, ROOT / "runs" / "does-not-matter", [""], dry_run=False)
    assert "changed since it was locked" in str(e.value)
