# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Build the public website (GitHub Pages, gh-pages branch) into <out>:

    python pages/build_site.py _site

index.html is the live ledger from scripts/build_pages.py with the registration facts filled in from
OSF_REGISTRATION.md and the latest plan lock; img/ and pdf/ are copies of docs/img and docs/pdf.
Nothing in the package is changed. Kept outside the plan lock on purpose (the site changes as the study moves on).
"""
from __future__ import annotations

import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import build_pages as bp  # noqa: E402

REPO = "https://github.com/keyur140/Replication-Oracle"
E = html.escape


def registration() -> dict:
    """Facts from OSF_REGISTRATION.md and the plan lock; empty if the plan is not registered yet."""
    p = ROOT / "OSF_REGISTRATION.md"
    t = p.read_text(encoding="utf-8") if p.exists() else ""
    url = re.search(r"\| Registration \| (https://osf\.io/\w+/) \|", t)
    doi = re.search(r"\| DOI \| \[([^\]]+)\]", t)
    when = re.search(r"\| Registered \| ([^|]+) \|", t)
    plans = sorted((ROOT / "registry").glob("PLAN-*/plan.json"))
    plan = json.loads(plans[-1].read_text(encoding="utf-8")) if plans else {}
    return {"url": url.group(1) if url else "", "doi": doi.group(1) if doi else "",
            "when": when.group(1).strip() if when else "", "plan_id": plan.get("plan_id", ""),
            "root": plan.get("root_hash_sha256", ""), "n_files": plan.get("n_files_hashed", "")}


PICS = [("how_it_works.png", "How it works, in eight steps"), ("two_locks.png", "Two locks, both before any outcome"),
        ("key_numbers.png", "Key numbers"), ("silicon_sample.png", "What a silicon sample is"),
        ("timeline.png", "Why the models cannot have seen the answers"),
        ("models_and_cutoffs.png", "Training cutoff of each model"), ("date_rule_matrix.png", "Who may forecast what"),
        ("targets_original_effects.png", "The 19 targets (original effects only)"),
        ("power_by_targets.png", "Planned power of the main test")]
DOCS = [("Introduction", "Easy words first, then details"), ("Project_Brief", "One-page overview"),
        ("Impact", "Why it could matter"), ("Model_Card", "The nine models"), ("Data_Card", "The data the study makes"),
        ("Protocol", "The full rules"), ("Decisions", "Every decision and who made it"), ("Reproduce", "How to re-run it")]


def build(out: Path) -> None:
    reg = registration()
    targets = bp.load_targets()
    per_screen, _, screen_file = bp.load_screen()
    page = bp.build_ledger(targets, per_screen, screen_file, bp.load_pilot(), bp.load_waves())
    if reg["url"]:
        page = page.replace('<span class="badge">pre-freeze preview</span><span class="badge">not yet public</span>',
                            '<span class="badge">plan registered on OSF</span>'
                            f'<span class="badge">DOI {E(reg["doi"])}</span>')
        page = page.replace("planned, not locked yet", "plan locked and registered; forecasts not yet run")
        page = page.replace("SHA-256 of each target file today (pre-freeze; a fingerprint changes if the file changes before\nthe freeze). "
                            "At the freeze the bundle hash and the OSF registration link are added here.",
                            f"SHA-256 of each target file as registered in plan lock {E(reg['plan_id'])} "
                            f"(root hash below). Anyone can recompute them from the files on OSF or GitHub.")
        top = f"""<div class="card"><h2>Registered before any forecast</h2>
<p class="sub">The plan, code, settings, the 19 targets, their disguised versions and every document were fingerprinted and
registered on OSF on {E(reg['when'])}, <b>before any model was run on any target and before any outcome was entered</b>.
The forecasts will be locked and registered the same way (step 2) before the human results are compared.</p>
<table><tr><th>OSF registration</th><td class="num"><a href="{E(reg['url'])}">{E(reg['url'])}</a></td></tr>
<tr><th>DOI</th><td class="num"><a href="https://doi.org/{E(reg['doi'])}">{E(reg['doi'])}</a></td></tr>
<tr><th>Plan lock</th><td class="num mono">{E(reg['plan_id'])} · {E(str(reg['n_files']))} files</td></tr>
<tr><th>Root hash</th><td class="num mono" style="word-break:break-all">{E(reg['root'])}</td></tr>
<tr><th>Code and files</th><td class="num"><a href="{REPO}">GitHub</a> · <a href="{REPO}/wiki">wiki</a> ·
<a href="{REPO}/blob/main/OSF_REGISTRATION.md">registration record</a></td></tr></table></div>"""
    else:
        top = ""
    fig = lambda f, c: (f'<figure style="margin:0 0 14px"><img src="img/{f}" alt="{E(c)}" loading="lazy" '
                   f'style="width:100%;height:auto;border-radius:10px;border:1px solid var(--axis)">'
                   f'<figcaption class="sub">{E(c)}</figcaption></figure>')
    pics = "".join(fig(f, c) for f, c in PICS[:3]) + ('<details><summary><b>More pictures: silicon sample, timeline, '
            'models, date rule, targets, power</b></summary>' + "".join(fig(f, c) for f, c in PICS[3:]) + "</details>")
    docs = "".join(f'<tr><th><a href="pdf/{d}.pdf">{d.replace("_", " ")}</a></th><td class="num">{E(w)}</td></tr>'
                   for d, w in DOCS if (ROOT / "docs" / "pdf" / f"{d}.pdf").exists())
    extra = f"""{top}
<div class="card"><h2>The study in pictures</h2><p class="sub">Drawn from the package's own files by tools/make_visuals.py.
No replication outcome appears in any picture: none has been entered.</p>{pics}</div>
<div class="card"><h2>Read more (PDF)</h2><table>{docs}</table></div>"""
    page = page.replace('<div class="card"><h2>How to read this ledger</h2>', extra + '<div class="card"><h2>How to read this ledger</h2>', 1)
    page = page.replace("<title>The Replication Oracle · live ledger</title>",
                        '<title>The Replication Oracle · live ledger</title><meta name="description" content="Prospective, '
                        'pre-registered forecasts of which psychology findings will replicate, made by open-weight language '
                        'models as simulated participants. Every forecast is locked before the answer is known.">')
    out.mkdir(parents=True, exist_ok=True)
    (out / "index.html").write_text(page, encoding="utf-8")
    for sub, src in (("img", ROOT / "docs" / "img"), ("pdf", ROOT / "docs" / "pdf")):
        if src.exists():
            shutil.copytree(src, out / sub, dirs_exist_ok=True)
    (out / ".nojekyll").write_text("", encoding="utf-8")
    print(f"site written to {out} ({len(targets)} targets; registered: {bool(reg['url'])})")


if __name__ == "__main__":
    build(Path(sys.argv[1] if len(sys.argv) > 1 else "_site"))
