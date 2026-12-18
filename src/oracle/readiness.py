# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Pre-registration readiness check.

`python oracle.py readiness` lists, in one place, everything that must be
true before the real freeze and OSF registration: open PI decisions, model
pinning, controls, targets, disguises, leak scan, keys, and documents with
unfilled PI sections. Each item is BLOCKER (the freeze or the science
needs it), TODO (should be done before registration) or OK.
Writes readiness.md and readiness.json in the project root (or --out).
"""

from __future__ import annotations

import re
from pathlib import Path

from .config import StudyConfig
from .util import ROOT, TARGETS_DIR, env_api_key, utc_now, write_json

BLOCKER, TODO, OK = "BLOCKER", "TODO", "OK"


def _item(area: str, status: str, what: str, how: str = "") -> dict:
    return {"area": area, "status": status, "what": what, "how": how}


def check(cfg: StudyConfig, target_goal: int = 90) -> list[dict]:
    from .guards import scan_target
    from .targets import disguised_set, load_targets
    out: list[dict] = []

    # 1. PI decisions left open
    study = (ROOT / "config" / "study.yaml").read_text(encoding="utf-8")
    calls = [ln.strip() for ln in study.splitlines() if "YOUR CALL" in ln and not ln.strip().startswith("#")]
    out.append(_item("decisions", TODO if calls else OK,
                     f"{len(calls)} setting(s) in config/study.yaml still marked YOUR CALL",
                     "decide each, change the comment to DECIDED <date> (PI), log it in docs/DECISIONS.md"))
    dec = (ROOT / "docs" / "DECISIONS.md").read_text(encoding="utf-8")
    # only the "Still open" section counts; questions adopted under a decision (e.g. D22) sit in their own section
    m_open = re.search(r"^## Still open.*?(?=^## |\Z)", dec, re.M | re.S)
    open_part = m_open.group(0) if m_open else dec
    open_q = [m.group(1) for m in re.finditer(r"^\| (Q\d+) \| (?!~~)", open_part, re.M)]
    out.append(_item("decisions", TODO if open_q else OK, f"open questions in DECISIONS.md: {', '.join(open_q) or 'none'}",
                     "answer or confirm the suggested default"))

    # 2. models
    for m in cfg.enabled_models():
        if m.is_mock:
            out.append(_item("models", BLOCKER, f"{m.id} is the mock backend"))
            continue
        if not m.is_pinned:
            how = "ollama pull, then `check-models` prints the digest to pin" if m.needs_local_digest else \
                  "confirm the exact model revision with the provider and set `revision`"
            out.append(_item("models", BLOCKER, f"{m.id}: revision not pinned", how))
        else:
            out.append(_item("models", OK, f"{m.id}: pinned ({m.revision})"))
        if m.api_key_env and not env_api_key(m.api_key_env):
            out.append(_item("models", TODO, f"{m.id}: API key {m.api_key_env} not set", "add it to .env"))
    mtxt = (ROOT / "config" / "models.yaml").read_text(encoding="utf-8")
    unsourced = [ln.strip() for ln in mtxt.splitlines()
                 if "training_cutoff" in ln and re.search(r"PLACEHOLDER|UNVERIFIED", ln)]
    out.append(_item("models", TODO if unsourced else OK,
                     f"{len(unsourced)} training cutoff(s) in models.yaml without a checked source (Q7)" if unsourced
                     else "every training cutoff in models.yaml cites the model card, or the weights release date where the card states none (Q7, D23)",
                     "; ".join(unsourced[:4]) if unsourced else ""))

    # 3. controls
    try:
        ctrls = [t for t in load_targets([TARGETS_DIR / "controls"]) if t.role != "target"]
    except ValueError as ex:
        ctrls = []
        out.append(_item("controls", BLOCKER, f"control files do not load: {ex}"))
    known = [t for t in ctrls if t.raw.get("known_human_effect_d") is not None]
    gate = cfg.quality.get("known_answer_gate") or {}
    need = int(gate.get("min_controls", 10))
    planned = 12
    st_ = BLOCKER if len(known) < need else (TODO if len(known) < planned else OK)
    out.append(_item("controls", st_, f"{len(known)} active controls with a known human effect (gate needs {need}, plan {planned})",
                     "move verified files from targets/controls/proposed/ (see CANDIDATES.md)"))
    drafts = [t.id for t in ctrls if "DRAFT" in str(t.raw.get("materials_status", ""))]
    if drafts:
        out.append(_item("controls", BLOCKER, f"active controls with DRAFT materials: {', '.join(drafts)}",
                         "replace with verbatim Many Labs 1 materials"))
    proposed = sorted(p.stem for p in (TARGETS_DIR / "controls" / "proposed").glob("*.yaml"))
    if proposed:
        out.append(_item("controls", TODO, f"{len(proposed)} proposed controls waiting for PI review", ", ".join(proposed)))
    unverified = [t.id for t in known if "VERIFY" in (t.path.read_text(encoding="utf-8") if t.path else "")]
    if unverified:
        out.append(_item("controls", TODO, f"control values still marked VERIFY: {', '.join(unverified)}"))

    # 4. targets
    try:
        targets = [t for t in load_targets([TARGETS_DIR / "specs"]) if t.role == "target"]
    except ValueError as ex:
        targets = []
        out.append(_item("targets", BLOCKER, f"target files do not load: {ex}"))
    n = len(targets)
    # Rolling locked waves (D25): the approved targets form Wave 0; the count is no longer a blocker
    # for the first freeze, it decides when the main test runs (PROTOCOL 5.5).
    from .waves import rule as wave_rule
    wr = wave_rule(cfg.raw)
    goal = wr["main_test_targets"]
    out.append(_item("targets", BLOCKER if n == 0 else (TODO if n < goal else OK),
                     f"{n} approved targets in targets/specs/ form Wave 0; the main test runs when {goal} targets count "
                     f"or on {wr['main_test_end_date']}, whichever is earlier (rolling locked waves, D25). "
                     f"About {target_goal} give 80% power at AUC 0.68 (docs/power_by_target_count_2026-12-15.csv)",
                     "keep sourcing under docs/TARGET_SEARCH_PROTOCOL.md; freeze each new batch as a wave"))
    if targets:
        _, missing = disguised_set(targets)
        out.append(_item("targets", TODO if missing else OK, f"{len(missing)} target(s) without disguised materials",
                         ", ".join(missing[:10]) + (" ..." if len(missing) > 10 else "")))
        from .guards import disguise_checks
        dch = {t.id: disguise_checks(t, cfg.prompt_styles, cfg.master_seed) for t in targets}
        fails = [f"{tid}: {r['check']} {r['detail']}" for tid, rows in dch.items() for r in rows if r["status"] == "FAIL"]
        warns = [f"{tid}: {r['check']} {r['detail']}" for tid, rows in dch.items() for r in rows if r["status"] == "WARN"]
        drafts = [tid for tid, rows in dch.items() for r in rows if r["check"].startswith("D6") and r["status"] != "PASS"]
        out.append(_item("targets", BLOCKER if fails else OK, f"disguise checks: {len(fails)} failure(s)", "; ".join(fails[:5])))
        if warns:
            out.append(_item("targets", TODO, f"disguise checks: {len(warns)} warning(s) for the PI to look at", "; ".join(warns[:5])))
        out.append(_item("targets", TODO if drafts else OK,
                         f"{len(drafts)} disguise(s) not yet approved by the PI (Q20; the real freeze refuses them)",
                         "review screening/disguise_review.html, then import the answers with scripts/import_disguise_review.py"))
        leaks = {t.id: scan_target(t, cfg.prompt_styles, cfg.master_seed) for t in targets + ctrls}
        bad = {k: v for k, v in leaks.items() if v}
        out.append(_item("targets", BLOCKER if bad else OK, f"leak scan: {len(bad)} file(s) with study cues",
                         "; ".join(f"{k}: {v}" for k, v in list(bad.items())[:5])))
        live = [t for t in targets if t.arm == "live"]
        q5 = 20  # PROTOCOL section 3, open question Q5
        out.append(_item("targets", TODO if len(live) < q5 else OK, f"{len(live)} live targets (live arm stands alone at {q5}, Q5)"))

    # 5. documents with PI sections still open
    for doc in ["STAGE1_MANUSCRIPT.md", "PREREGISTRATION_OSF.md", "PROTOCOL.md"]:
        p = ROOT / "docs" / doc
        if p.exists():
            txt = p.read_text(encoding="utf-8")
            k = txt.count("✍️") + len(re.findall(r"\{[A-Za-z_≈N–0-9]+\}", txt)) + txt.count("[YOUR CALL")
            out.append(_item("documents", TODO if k else OK, f"{doc}: {k} PI section(s) or placeholder(s) to fill"))

    # 6. environment
    lock = ROOT / "requirements.lock"
    out.append(_item("environment", OK if lock.exists() else BLOCKER, "requirements.lock present" if lock.exists() else "requirements.lock missing"))
    out.append(_item("registration", TODO, "OSF project not yet created; Wave 0 freeze not yet run (Q13)",
                     "after the blockers are cleared: freeze -> verify -> upload bundle -> register"))
    return out


def write(items: list[dict], out_dir: Path) -> tuple[Path, int]:
    n_block = sum(i["status"] == BLOCKER for i in items)
    n_todo = sum(i["status"] == TODO for i in items)
    lines = ["# Pre-registration readiness", "", f"Checked {utc_now()} by `python oracle.py readiness`.", "",
             f"**{n_block} blocker(s), {n_todo} to-do item(s).** Blockers must be cleared before the real freeze.", "",
             "| Status | Area | What | How |", "|---|---|---|---|"]
    order = {BLOCKER: 0, TODO: 1, OK: 2}
    for i in sorted(items, key=lambda x: order[x["status"]]):
        lines.append(f"| {i['status']} | {i['area']} | {i['what']} | {i['how']} |")
    md = out_dir / "readiness.md"
    md.write_text("\n".join(lines) + "\n", encoding="utf-8")
    write_json(out_dir / "readiness.json", {"utc": utc_now(), "blockers": n_block, "todo": n_todo, "items": items})
    return md, n_block
