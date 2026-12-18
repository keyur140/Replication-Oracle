# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Branding and licence checks: every code file carries the lab header, and no
email other than the lab contact appears anywhere in the package."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
LAB_EMAIL = "kp26.research.lab@gmail.com"
HEADER_LINE = "# The Replication Oracle — KP26 Research Lab"
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", "runs", "registry"}
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}")


def _files(suffixes):
    for p in ROOT.rglob("*"):
        if p.is_file() and p.suffix in suffixes and not (SKIP_DIRS & set(p.relative_to(ROOT).parts)):
            yield p


def test_every_code_file_has_lab_header():
    missing = [str(p.relative_to(ROOT)) for p in _files({".py", ".yaml"})
               if "targets" not in p.relative_to(ROOT).parts and HEADER_LINE not in p.read_text(encoding="utf-8")[:400]]
    assert not missing, missing


def test_no_mit_licence_left_in_code_headers():
    bad = [str(p.relative_to(ROOT)) for p in _files({".py", ".yaml"}) if ("License: " + "MIT") in p.read_text(encoding="utf-8")]
    assert not bad, bad


def test_only_lab_email_appears():
    found = {}
    for p in _files({".py", ".yaml", ".md", ".cff", ".txt", ".csv", ".json", ".toml", ".cfg"}) :
        if p.name.startswith("requirements"):
            continue
        for m in EMAIL_RE.findall(p.read_text(encoding="utf-8", errors="ignore")):
            if m != LAB_EMAIL:
                found.setdefault(str(p.relative_to(ROOT)), []).append(m)
    assert not found, found


def test_licence_files_agree():
    lic = (ROOT / "LICENSE").read_text(encoding="utf-8")
    assert "GNU AFFERO GENERAL PUBLIC LICENSE" in lic and "AGPL-3.0-only" in lic
    assert "license: AGPL-3.0-only" in (ROOT / "CITATION.cff").read_text(encoding="utf-8")
    assert LAB_EMAIL in (ROOT / "COMMERCIAL.md").read_text(encoding="utf-8")
