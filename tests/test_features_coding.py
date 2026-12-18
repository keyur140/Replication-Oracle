# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Tests for the guards added after the music-study and MEWS reviews."""
"""KP26 dual-route screening, code route: the offline parts (no network)."""
"""Study-feature coding (D24): every approved target is coded by coder 1, the codes are valid,
the blind page asks coder 2 for the judgement features only, and the importer round-trips."""
import importlib.util
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from oracle.features import load_scheme, validate_features  # noqa: E402
from oracle.targets import load_targets  # noqa: E402


def _load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_all_approved_targets_fully_coded_by_coder1():
    scheme = load_scheme()
    targets = [t for t in load_targets([ROOT / "targets/specs"], include_controls=False) if t.role == "target"]
    assert targets
    assert validate_features(targets, scheme) == []
    for t in targets:
        missing = [k for k in scheme["features"] if (t.raw.get("features") or {}).get(k) is None]
        assert not missing, f"{t.id} lacks {missing}"


def test_blind_page_asks_only_judgement_features():
    bc = _load_script("build_blind_check")
    qs = bc.coding_questions()
    scheme = load_scheme()["features"]
    assert sorted(q["qid"].split(".", 1)[1] for q in qs) == sorted(k for k, f in scheme.items() if f["kind"] == "judgement")
    assert all(q["code"] for q in qs)


def test_import_codes_roundtrip(tmp_path):
    imp = _load_script("import_blind_codes")
    root = tmp_path / "pkg"
    (root / "targets/specs").mkdir(parents=True)
    src = ROOT / "targets/specs/PC_CORE_Tsang2006_S3_gratitude.yaml"
    shutil.copy(src, root / "targets/specs" / src.name)
    ans = tmp_path / "a.json"
    ans.write_text(json.dumps({"answers": {"PC_CORE_Tsang2006_S3_gratitude": {
        "code.finding_famous": "2 textbook-famous", "code.normative_answer_salient": "no"}}}))
    imp.ROOT = root
    assert imp.main([str(ans)]) == 0
    assert imp.main([str(ans)]) == 0                      # idempotent: one block, replaced
    import yaml
    txt = (root / "targets/specs" / src.name).read_text()
    assert txt.count("features_coder2:") == 1
    t = yaml.safe_load(txt)
    assert t["features_coder2"] == {"finding_famous": 2, "normative_answer_salient": 0}
    assert t["features"]["finding_famous"] == 0          # coder 1 untouched
