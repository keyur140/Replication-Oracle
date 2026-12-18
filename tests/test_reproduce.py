# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Keeps REPRODUCE.md and NOTICE.md in step with the code: version, seeds and every model."""
from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[1]
REPRO = (ROOT / "REPRODUCE.md").read_text(encoding="utf-8")


def _version():
    for line in (ROOT / "src/oracle/__init__.py").read_text().splitlines():
        if line.startswith("__version__"):
            return line.split('"')[1]


def test_reproduce_version_matches_code():
    v = _version()
    assert f"version {v}" in REPRO and f"replication-oracle-v{v}.zip" in REPRO


def test_reproduce_lists_master_seed():
    seed = yaml.safe_load((ROOT / "config/study.yaml").read_text())["master_seed"]
    assert f"`{seed}`" in REPRO


def test_reproduce_lists_every_enabled_model_and_revision():
    models = yaml.safe_load((ROOT / "config/models.yaml").read_text())["models"]
    for m in models:
        if m.get("enabled") and m["id"] != "mock":
            row = next((l for l in REPRO.splitlines() if l.startswith(f"| {m['id']} |")), None)
            assert row, f"{m['id']} missing from REPRODUCE.md"
            assert m["model_name"] in row and str(m.get("revision")) in row, row


def test_notice_and_citation_present():
    for f in ["NOTICE.md", "CITATION.cff", "LICENSE", "COMMERCIAL.md"]:
        assert (ROOT / f).stat().st_size > 0, f
