# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Build screening/disguise_review.html: a phone-friendly page on which the PI
approves, or asks to change, each target's disguised materials (D13, Q20).

For every target it shows the automatic checks (leak scan, the original's
surface terms, names, numbers, copied word runs), what differs between the
conditions in the original and in the disguise (the manipulation), and both
full versions. Answers stay in the browser until downloaded as JSON; import
them with scripts/import_disguise_review.py.

    python scripts/build_disguise_review.py [--out screening/disguise_review.html]
"""
from __future__ import annotations

import argparse
import html
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from oracle.config import load_config  # noqa: E402
from oracle.guards import disguise_checks  # noqa: E402
from oracle.targets import load_targets  # noqa: E402

E = html.escape


def _sentences(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?])\s+|\n+", text.strip())
    return [p.strip() for p in parts if p.strip()]


def _differs(t) -> list[tuple[str, list[str]]]:
    """Per condition, the sentences that no other condition has (the manipulation)."""
    conds = t.raw["design"]["conditions"]
    sents = {c["id"]: _sentences(str(c.get("text") or "") + "\n" + str(c.get("question") or "")) for c in conds}
    out = []
    for c in conds:
        others = set().union(*[set(v) for k, v in sents.items() if k != c["id"]]) if len(conds) > 1 else set()
        uniq = [s for s in sents[c["id"]] if s not in others]
        opts = c.get("options") or []
        out.append((c["id"], uniq + ([f"Options: {' / '.join(map(str, opts))}"] if opts else [])))
    return out


def _full(t) -> str:
    parts = []
    for c in t.raw["design"]["conditions"]:
        parts.append(f"<p class='cid'>Condition <b>{E(c['id'])}</b></p><pre>{E(str(c.get('text') or '').strip())}</pre>")
        if c.get("question"):
            parts.append(f"<p class='qq'>Question: {E(str(c['question']))}</p>")
        if c.get("options"):
            parts.append("<ol>" + "".join(f"<li>{E(str(o))}</li>" for o in c["options"]) + "</ol>")
    dv = t.raw["design"]["dv"]
    if dv.get("question"):
        parts.append(f"<p class='qq'>Answer question: {E(str(dv['question']))}</p>")
    if dv.get("options"):
        parts.append("<p class='qq'>Answer options, in order:</p><ol>" +
                     "".join(f"<li>{E(str(o))}</li>" for o in dv["options"]) + "</ol>")
    if dv.get("labels"):
        parts.append(f"<p class='qq'>Scale {dv.get('scale_min')}–{dv.get('scale_max')}: "
                     f"{E(str(dv['labels'][0]))} … {E(str(dv['labels'][-1]))}</p>")
    if dv.get("items"):
        parts.append(f"<p class='qq'>Items rated: {E(', '.join(map(str, dv['items'])))}</p>")
    return "".join(parts)


CSS = """
:root{--blue:#257de0;--orange:#f47230;--green:#00a888;--good:#0aac23;--warn:#fbb315;--bad:#d63031;--ink:#1f2933;
--muted:#5f6b7a;--bg:#f6f8fb;--card:#fff;--line:#e3e8ef;--soft:#eef4fd}
@media (prefers-color-scheme:dark){:root{--ink:#e8edf3;--muted:#9aa7b5;--bg:#0f1419;--card:#18202a;--line:#2a3542;--soft:#1c2733}}
*{box-sizing:border-box}body{margin:0;font:16px/1.5 system-ui,-apple-system,"Segoe UI",Roboto,sans-serif;color:var(--ink);background:var(--bg)}
header{background:linear-gradient(120deg,var(--blue),#6c5ce7 55%,var(--orange));color:#fff;padding:22px 18px 26px}
header h1{margin:0 0 6px;font-size:1.45rem}header p{margin:0;opacity:.95;max-width:760px}
main{max-width:860px;margin:0 auto;padding:14px}
.note{background:var(--card);border-left:5px solid var(--orange);border-radius:10px;padding:12px 14px;margin:12px 0}
.bar{position:sticky;top:0;z-index:5;background:var(--card);border-bottom:1px solid var(--line);padding:10px 14px;display:flex;gap:10px;align-items:center;flex-wrap:wrap}
.prog{flex:1;min-width:140px;height:10px;background:var(--line);border-radius:6px;overflow:hidden}
.prog>div{height:100%;width:0;background:linear-gradient(90deg,var(--green),var(--blue));transition:width .3s}
button{font:inherit;border:0;border-radius:9px;padding:9px 14px;cursor:pointer;background:var(--blue);color:#fff}
.card{background:var(--card);border:1px solid var(--line);border-radius:14px;padding:14px;margin:16px 0;box-shadow:0 1px 3px rgba(0,0,0,.05)}
.card h2{font-size:1.02rem;margin:0 0 4px;word-break:break-word}.cite{color:var(--muted);font-size:.88rem;margin:2px 0 8px}
.tag{display:inline-block;font-size:.75rem;padding:2px 8px;border-radius:20px;color:#fff;margin-right:6px;background:var(--blue)}
.tag.live{background:var(--green)}
.chips{display:flex;flex-wrap:wrap;gap:6px;margin:8px 0}
.chip{font-size:.78rem;padding:3px 8px;border-radius:8px;border:1px solid var(--line)}
.chip.PASS{border-color:var(--good)}.chip.PASS::before{content:"✓ ";color:var(--good);font-weight:700}
.chip.WARN{border-color:var(--warn)}.chip.WARN::before{content:"⚠ ";color:#b07800;font-weight:700}
.chip.FAIL{border-color:var(--bad)}.chip.FAIL::before{content:"✗ ";color:var(--bad);font-weight:700}
.chip.TODO{border-color:var(--muted)}.chip.TODO::before{content:"○ ";color:var(--muted)}
.why{font-size:.9rem;background:var(--soft);border-radius:10px;padding:8px 10px;margin:8px 0}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:10px}@media (max-width:640px){.grid{grid-template-columns:1fr}}
.col h3{font-size:.85rem;text-transform:uppercase;letter-spacing:.04em;color:var(--muted);margin:6px 0}
.diff{border:1px dashed var(--line);border-radius:10px;padding:8px 10px;margin:6px 0;font-size:.92rem}
.diff b{color:var(--orange)}.lab{display:block;font-size:.72rem;text-transform:uppercase;letter-spacing:.05em;color:var(--muted);margin:4px 0 2px}
.lab.d{color:var(--blue)}
details{margin:8px 0}summary{cursor:pointer;color:var(--blue);font-weight:600}
pre{white-space:pre-wrap;font:inherit;font-size:.92rem;background:var(--bg);border-radius:8px;padding:8px;margin:4px 0}
.cid{margin:8px 0 2px;font-size:.9rem}.qq{font-size:.9rem;margin:4px 0}ol{margin:4px 0 4px 20px;font-size:.9rem}
.decide{display:flex;gap:10px;flex-wrap:wrap;margin-top:10px}
.decide label{flex:1;min-width:150px;border:1px solid var(--line);border-radius:10px;padding:8px 10px;cursor:pointer}
textarea{width:100%;min-height:60px;font:inherit;padding:8px;border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink);margin-top:8px}
footer{color:var(--muted);font-size:.8rem;text-align:center;padding:20px 14px 40px}
"""

JS = """
const KEY='ro_disguise_review_v1';
let ans=JSON.parse(localStorage.getItem(KEY)||'{}');
function save(){localStorage.setItem(KEY,JSON.stringify(ans));prog();}
function prog(){const ids=[...document.querySelectorAll('.card[data-id]')].map(c=>c.dataset.id);
 const n=ids.filter(i=>ans[i]&&ans[i].decision).length;
 document.getElementById('prog').style.width=(100*n/ids.length)+'%';
 document.getElementById('count').textContent=n+' of '+ids.length+' reviewed';}
function pick(id,v){ans[id]=ans[id]||{};ans[id].decision=v;save();}
function note(id,v){ans[id]=ans[id]||{};ans[id].comment=v;save();}
function load(){for(const [id,a] of Object.entries(ans)){
 const r=document.querySelector(`input[name="d_${CSS.escape(id)}"][value="${a.decision}"]`);if(r)r.checked=true;
 const t=document.getElementById('c_'+id);if(t&&a.comment)t.value=a.comment;}prog();}
function download(){const blob=new Blob([JSON.stringify({page:'disguise_review',built:BUILT,
 saved:new Date().toISOString(),answers:ans},null,1)],{type:'application/json'});
 const a=document.createElement('a');a.href=URL.createObjectURL(blob);
 a.download='disguise_review_answers.json';a.click();}
window.addEventListener('load',load);
"""


def build(out: Path) -> Path:
    cfg = load_config()
    ts = [t for t in load_targets() if t.role == "target"]
    built = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    cards = []
    for t in ts:
        d = t.disguised()
        if d is None:
            continue
        rows = disguise_checks(t, cfg.prompt_styles, cfg.master_seed)
        chips = "".join(f"<span class='chip {r['status']}' title='{E(r['detail'])}'>{E(r['check'].split(' ', 1)[1])}"
                        + (f": {E(r['detail'])}" if r["status"] in ("WARN", "FAIL") and r["detail"] else "") + "</span>"
                        for r in rows)
        meta = t.raw.get("disguise") or {}
        diffs = []
        for (cid, uo), (_, ud) in zip(_differs(t), _differs(d)):
            diffs.append(f"<div class='diff'><b>{E(cid)}</b><div class='grid'>"
                         f"<div><span class='lab'>Original</span>{'<br>'.join(E(s) for s in uo) or '(same text as the other condition)'}</div>"
                         f"<div><span class='lab d'>Disguise</span>{'<br>'.join(E(s) for s in ud) or '(same text as the other condition)'}</div></div></div>")
        one = len(t.raw["design"]["conditions"]) == 1
        man_head = ("<b>The material</b> (one condition, so all of it is shown):" if one else
                    "<b>The manipulation</b> (sentences that differ between the conditions):")
        tid = E(t.id)
        cards.append(f"""
<section class="card" data-id="{tid}">
  <span class="tag {E(t.arm)}">{E(t.arm.replace('_', '-'))}</span><span class="tag">{E(t.design_type)}</span>
  <h2>{tid}</h2>
  <p class="cite">{E(str(t.original.get('citation', '')))}</p>
  <div class="chips">{chips}</div>
  <div class="why">✏️ {E(str(meta.get('notes') or ''))}</div>
  <p class="qq">{man_head}</p>
  {''.join(diffs)}
  <details><summary>Full original and full disguise</summary>
    <div class="grid"><div class="col"><h3>Original (verbatim)</h3>{_full(t)}</div>
    <div class="col"><h3>Disguise (draft)</h3>{_full(d)}</div></div>
  </details>
  <div class="decide">
    <label><input type="radio" name="d_{tid}" value="approve" onchange="pick('{tid}','approve')"> ✅ Approve as written</label>
    <label><input type="radio" name="d_{tid}" value="change" onchange="pick('{tid}','change')"> ✍️ Needs a change</label>
  </div>
  <textarea id="c_{tid}" placeholder="Optional: what to change (or your own wording)" oninput="note('{tid}',this.value)"></textarea>
</section>""")
    page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Replication Oracle · Disguised materials review</title>
<!-- The Replication Oracle, KP26 Research Lab. KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent),
     ORCID 0009-0008-5261-043X. Conducted independently; not an official Brunel University London project.
     Licence: AGPL-3.0-only or commercial (code); CC BY 4.0 (docs). Built by scripts/build_disguise_review.py on {built}. -->
<style>{CSS}</style></head><body>
<header><h1>🎭 Disguised materials review</h1>
<p>Each target is run a second time with disguised materials, to test whether a model simply remembers the published
study. Please approve each disguise, or say what to change. {len(cards)} targets; drafts written by Claude on 2026-12-15.</p></header>
<div class="bar"><div class="prog"><div id="prog"></div></div><span id="count"></span>
<button onclick="download()">Download my answers</button></div>
<main>
<div class="note"><b>What to check.</b> A good disguise changes names, places, products and wording, but keeps
(1) the same manipulation between the conditions, (2) the same numbers, (3) the same answer options in the same order,
and (4) reads naturally for an adult in the United States. Green ✓ chips are automatic checks that passed; ⚠ means
look closer. Your answers stay on this device until you press <b>Download my answers</b>; send that file back to be imported.</div>
{''.join(cards)}
</main>
<footer>The Replication Oracle · KP26 Research Lab · KEYUR SHAILESHKUMAR PATEL · ORCID 0009-0008-5261-043X ·
Conducted independently; not an official Brunel University London project.</footer>
<script>const BUILT='{built}';{JS}</script>
</body></html>"""
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page, encoding="utf-8")
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", default=str(ROOT / "screening" / "disguise_review.html"))
    a = ap.parse_args()
    print(f"wrote {build(Path(a.out))}")


if __name__ == "__main__":
    main()
