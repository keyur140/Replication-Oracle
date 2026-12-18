# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Disguised materials (D13, Q20): disguise files beside the specs, options and
labels carried over by position, the automatic checks, the freeze guard, and
the PI review page and import."""
import copy
import importlib.util
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from oracle.config import load_config  # noqa: E402
from oracle.guards import disguise_checks  # noqa: E402
from oracle.targets import Target, _check, load_targets  # noqa: E402

CFG = load_config()


def _targets():
    return [t for t in load_targets() if t.role == "target"]


def _script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_every_approved_target_has_a_complete_disguise():
    for t in _targets():
        assert (ROOT / "targets" / "disguises" / f"{t.id}.yaml").exists(), t.id
        d = t.disguised()
        assert d is not None, t.id
        assert t.raw["disguise"]["status"] in ("DRAFT", "APPROVED")
        # same conditions, same number of options and labels, same scale
        assert d.condition_ids == t.condition_ids
        assert len(d.dv.get("options") or []) == len(t.dv.get("options") or [])
        assert len(d.dv.get("labels") or []) == len(t.dv.get("labels") or [])
        assert (d.dv.get("scale_min"), d.dv.get("scale_max")) == (t.dv.get("scale_min"), t.dv.get("scale_max"))
        assert d.dv.get("items") == t.dv.get("items")


def test_no_disguise_check_fails():
    for t in _targets():
        rows = disguise_checks(t, CFG.prompt_styles, CFG.master_seed)
        assert rows, t.id
        assert not [r for r in rows if r["status"] == "FAIL"], (t.id, rows)


def test_target_options_follow_their_position():
    t = next(x for x in _targets() if x.id.endswith("ibm_bet"))
    d = t.disguised()
    for c_o, c_d in zip(t.raw["design"]["conditions"], d.raw["design"]["conditions"]):
        i = c_o["options"].index(t.dv["target_option_by_condition"][c_o["id"]])
        assert d.dv["target_option_by_condition"][c_d["id"]] == c_d["options"][i]
    assert d.dv["options"].index(d.dv["target_option"]) == t.dv["options"].index(t.dv["target_option"])
    # the original is untouched
    assert "IBM" in t.dv["target_option"] and "IBM" not in d.dv["target_option"]


def test_mismatched_disguised_options_are_rejected():
    t = next(x for x in _targets() if x.id.endswith("S3_tent"))
    raw = copy.deepcopy(t.raw)
    raw["design"]["dv"]["options_disguised"] = ["only one"]
    raw["design"]["conditions"][0]["options_disguised"] = ["a", "a"]
    errs = _check(raw, Path("x.yaml"))
    assert any("dv.options_disguised must match" in e for e in errs)
    assert any("options_disguised has duplicates" in e for e in errs)
    raw2 = copy.deepcopy(t.raw)
    raw2["design"]["conditions"][1].pop("text_disguised")
    assert any("only 1 of 2 conditions" in e for e in _check(raw2, Path("x.yaml")))


def test_a_surface_term_of_the_original_fails_the_check():
    t = next(x for x in _targets() if x.id.endswith("S3_tent"))
    raw = copy.deepcopy(t.raw)
    raw["design"]["conditions"][0]["text_disguised"] += " The rubber was first meant for camping tents."
    rows = disguise_checks(Target(raw=raw, path=t.path), CFG.prompt_styles, CFG.master_seed)
    d2 = next(r for r in rows if r["check"].startswith("D2"))
    assert d2["status"] == "FAIL" and "tent" in d2["detail"]


def test_freeze_refuses_draft_disguises():
    from oracle.registry import preflight
    probs = preflight(CFG, dry_run=False)
    drafts = [t.id for t in _targets() if t.raw["disguise"]["status"] == "DRAFT"]
    if drafts:
        assert any(p.startswith(f"disguise of {drafts[0]}") for p in probs)


def test_review_import_changes_only_the_status_lines(tmp_path):
    imp = _script("import_disguise_review")
    src = ROOT / "targets" / "disguises" / "PC_CORE_Read1999_S5_joint_bets.yaml"
    before = src.read_text(encoding="utf-8")
    after = imp.approve(src, "KEYUR SHAILESHKUMAR PATEL", "2026-12-20")
    a, b = yaml.safe_load(before), yaml.safe_load(after)
    assert b["status"] == "APPROVED" and b["approved_by"] == "KEYUR SHAILESHKUMAR PATEL" and b["approved_on"] == "2026-12-20"
    for k in a:
        if k not in ("status", "approved_by", "approved_on"):
            assert a[k] == b[k], k
    assert before.splitlines()[:8] == after.splitlines()[:8]          # header comments kept
    assert src.read_text(encoding="utf-8") == before                    # approve() itself writes nothing


def test_review_page_lists_every_disguise(tmp_path):
    page = _script("build_disguise_review").build(tmp_path / "review.html").read_text(encoding="utf-8")
    assert page.count('class="card" data-id=') == len(_targets())
    assert "Download my answers" in page and "@" not in page.replace("@media", "")
    answers = {"page": "disguise_review", "saved": "2026-12-20T10:00:00Z",
               "answers": {"PC_CORE_Read1999_S5_joint_bets": {"decision": "change", "comment": "x"}}}
    f = tmp_path / "a.json"
    f.write_text(json.dumps(answers))
    assert _script("import_disguise_review").main([str(f), "--dry-run"]) == 0
