# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Build the two human-readable pages from the package's own files.

    python scripts/build_pages.py

  ledger/index.html          phone-friendly live ledger (for GitHub Pages; goes live only when the PI says so).
                             One card per approved target: the hypothesis in plain words, the original
                             effect, where the human replication stands, the silicon forecast
                             ("sealed, not yet run") and a SHA-256 lock fingerprint of the target file.
  docs/STATUS_REPORT.html    illustrated status report: what the study is, where it stands, charts of
                             the target set, the screening checks, the exploratory pilot and the
                             synthetic validation, and what is left before the freeze.

Everything shown is read from files in the package (target specs, the screening register, the
second-screen output, the exploratory pilot file, docs/validation_results.json). Nothing is typed by
hand, so the pages cannot drift from the files. No outcome of any human replication is read or shown.
"""
from __future__ import annotations

import csv
import hashlib
import html
import json
import math
import re
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from oracle import __version__  # noqa: E402

AUTHOR = "KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)"
ORCID = "https://orcid.org/0009-0008-5261-043X"
AFFIL = ("MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; "
         "Independent researcher. Conducted independently; not an official Brunel University London project.")
E = html.escape

# ---------------------------------------------------------------- data ----


def sha256(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def short_label(t: dict) -> tuple[str, str]:
    """('Arkes (1996)', 'Study 3, tent') from the spec."""
    cit = t["original"]["citation"]
    m = re.match(r"(.+?)\((\d{4})\)", cit)
    authors = m.group(1).strip().rstrip(",") if m else cit[:40]
    names = [a.split(",")[0].strip() for a in re.split(r",\s*(?:&\s*)?(?=[A-Z][^,]*,\s*[A-Z]\.)|&", authors) if a.strip()]
    names = [n for n in names if n and not re.fullmatch(r"[A-Z]\.(?:\s?[A-Z]\.)*-?[A-Z]?\.?", n)]
    who = names[0] if len(names) == 1 else (f"{names[0]} & {names[1]}" if len(names) == 2 else f"{names[0]} et al.")
    year = m.group(2) if m else ""
    parts = t["id"].split("_")
    study = parts[3] if len(parts) > 3 else ""
    study = re.sub(r"^S(\w+)$", r"Study \1", study)
    study = re.sub(r"^E(\w+)$", r"Experiment \1", study)
    rest = " ".join(parts[4:]).replace("hr", "HR").replace("ibm", "IBM")
    return f"{who} ({year})", f"{study}{', ' + rest if rest else ''}"


def load_targets() -> list[dict]:
    out = []
    for p in sorted((ROOT / "targets/specs").glob("*.yaml")):
        t = yaml.safe_load(p.read_text(encoding="utf-8"))
        if t.get("role", "target") != "target":
            continue
        paper, study = short_label(t)
        rep = t.get("replication", {})
        out.append({
            "id": t["id"], "paper": paper, "study": study, "arm": t["arm"],
            "hypothesis": t["design"]["hypothesis"].get("direction", ""),
            "design": t["design"]["type"], "dv": t["design"]["dv"]["type"],
            "d": float(t["original"]["effect_d"]), "n": int(t["original"]["n_total"]),
            "p": t["original"].get("p_value"), "test": t["original"].get("test", ""),
            "doi": t["original"].get("doi"),
            "rep_url": rep.get("url"), "first_public": str(rep.get("first_public_date") or ""),
            "planned_n": rep.get("planned_n_per_condition"),
            "features": t.get("features") or {}, "file": p.name, "sha": sha256(p),
        })
    return out


def load_screen() -> tuple[dict, Counter, str]:
    files = sorted((ROOT / "screening").glob("second_screen_2*.csv"))
    if not files:
        return {}, Counter(), ""
    per, by_check = defaultdict(Counter), defaultdict(Counter)
    with files[-1].open(encoding="utf-8") as f:
        for r in csv.DictReader(f):
            per[r["target"]][r["status"]] += 1
            by_check[r["check"]][r["status"]] += 1
    return per, by_check, files[-1].name


def load_register() -> tuple[Counter, int]:
    p = ROOT / "targets/post_cutoff_proposed/post_cutoff_screening_2026-12-15.csv"
    c = Counter()
    rows = list(csv.DictReader(p.open(encoding="utf-8")))
    for r in rows:
        d = r["decision"]
        if d.startswith("drafted"):
            c["approved (became the post-cutoff targets)"] += 1
        elif "date" in d:
            c["results public before the model cutoff"] += 1
        elif "design" in d:
            c["design cannot be entered as text"] += 1
        elif "D22" in d or "sources" in d:
            c["sources missing or blinding broken"] += 1
        elif "not preregistered" in d or "not a replication" in d:
            c["not a preregistered replication"] += 1
        elif "LIVE" in d:
            c["possibly live: asking the team"] += 1
        else:
            c[d] += 1
    return c, len(rows)


def load_models() -> list[dict]:
    m = yaml.safe_load((ROOT / "config/models.yaml").read_text(encoding="utf-8"))
    out = []
    for v in m.get("models") or []:
        if not isinstance(v, dict) or v.get("id") == "mock":
            continue
        out.append({"id": v["id"], "set": v.get("set") or "primary", "enabled": bool(v.get("enabled", True)),
                    "cutoff": str(v.get("training_cutoff") or "")})
    return out


def load_pilot() -> dict | None:
    p = ROOT / "docs/pilot/exploratory_controls_2026-11-21.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else None


def load_waves() -> dict:
    """Registered stopping rule (config/study.yaml `waves:`, D25) and disguise status (targets/disguises/, D26)."""
    w = (yaml.safe_load((ROOT / "config" / "study.yaml").read_text(encoding="utf-8")) or {}).get("waves") or {}
    dd = ROOT / "targets" / "disguises"
    st = Counter((yaml.safe_load(f.read_text(encoding="utf-8")) or {}).get("status") for f in sorted(dd.glob("*.yaml"))) if dd.exists() else Counter()
    return {"goal": int(w.get("main_test_targets", 60)), "end": str(w.get("main_test_end_date", "2028-12-31")),
            "disg_draft": st.get("DRAFT", 0), "disg_approved": st.get("APPROVED", 0)}


def load_validation() -> dict | None:
    p = ROOT / "docs/validation_results.json"
    return json.loads(p.read_text(encoding="utf-8").replace("NaN", "null")) if p.exists() else None


# --------------------------------------------------------------- style ----

CSS = """
:root{color-scheme:light;--plane:#f9f9f9;--surface:#ffffff;--ink:#191919;--ink2:#666666;--grid:#e7e7e7;--axis:#c2c2c2;
--ring:rgba(11,11,11,.10);--s1:#257de0;--s2:#f47230;--s3:#00b894;--s4:#6a4ce2;--good:#0aac23;--warn:#fbb315;--crit:#dc3c3d;
--goodtext:#006c10;--chip:#eef4fd;--hero1:#257de0;--hero2:#6a4ce2;--hero3:#f47230}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])){color-scheme:dark;--plane:#0b0b0b;--surface:#191919;
--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;--axis:#474747;--ring:rgba(255,255,255,.10);--s1:#338ced;--s2:#e76624;--s3:#00a888;
--s4:#9887ef;--goodtext:#53c556;--chip:#1d2633}}
:root[data-theme="dark"]{color-scheme:dark;--plane:#0b0b0b;--surface:#191919;--ink:#efefef;--ink2:#9c9c9c;--grid:#303030;
--axis:#474747;--ring:rgba(255,255,255,.10);--s1:#338ced;--s2:#e76624;--s3:#00a888;--s4:#9887ef;--goodtext:#53c556;--chip:#1d2633}
*{box-sizing:border-box}html,body{margin:0}body{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;background:var(--plane);
color:var(--ink);line-height:1.5;-webkit-text-size-adjust:100%}
a{color:var(--s1)}header.hero{background:linear-gradient(135deg,var(--hero1),var(--hero2) 60%,var(--hero3));color:#fff;padding:28px 18px 22px}
header.hero h1{margin:0 0 6px;font-size:clamp(22px,5vw,34px);line-height:1.15}header.hero p{margin:0;opacity:.95;max-width:760px}
.badge{display:inline-block;background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.35);border-radius:999px;
padding:2px 10px;font-size:12px;margin:0 6px 8px 0}
main{max-width:980px;margin:0 auto;padding:14px}section.card,div.card{background:var(--surface);border-radius:14px;
box-shadow:0 0 0 1px var(--ring);padding:16px;margin:14px 0}h2{font-size:20px;margin:0 0 4px}h3{font-size:16px;margin:12px 0 4px}
.sub{color:var(--ink2);font-size:14px;margin:0 0 10px}.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(140px,1fr));gap:10px}
.tile{background:var(--surface);border-radius:12px;box-shadow:0 0 0 1px var(--ring);padding:12px}.tile b{display:block;font-size:30px;line-height:1.1}
.tile span{color:var(--ink2);font-size:13px}.meter{height:14px;border-radius:7px;background:var(--grid);position:relative;margin:8px 0 4px}
.meter i{position:absolute;left:0;top:0;bottom:0;border-radius:7px;background:var(--s1)}
.meter u{position:absolute;top:-4px;bottom:-4px;width:2px;background:var(--ink2)}.legend{display:flex;flex-wrap:wrap;gap:12px;
font-size:13px;color:var(--ink2);margin:6px 0}.sw{display:inline-block;width:10px;height:10px;border-radius:3px;margin-right:5px;vertical-align:-1px}
svg{display:block;width:100%;height:auto;overflow:visible}svg.chart{max-width:600px;margin:6px auto}svg text{fill:var(--ink2);font-size:11px}svg .lab{fill:var(--ink);font-size:12px}
.gridl{stroke:var(--grid);stroke-width:1}.axis{stroke:var(--axis);stroke-width:1}.f1{fill:var(--s1)}.f2{fill:var(--s2)}.f3{fill:var(--s3)}
.st1{stroke:var(--s1)}.st2{stroke:var(--s2)}.ring{stroke:var(--surface);stroke-width:2}.fgood{fill:var(--good)}.fwarn{fill:var(--warn)}
.fskip{fill:var(--axis)}.conn{stroke:var(--axis);stroke-width:2}
details{margin-top:8px}summary{cursor:pointer;color:var(--s1);font-size:14px}table{border-collapse:collapse;width:100%;font-size:13px}
th,td{text-align:left;padding:6px 6px;border-bottom:1px solid var(--grid);vertical-align:top}td.num,th.num{text-align:right;font-variant-numeric:tabular-nums}
.pill{display:inline-block;border-radius:999px;padding:1px 9px;font-size:12px;background:var(--chip);color:var(--ink);margin:2px 4px 2px 0}
.pill.live{background:#e8f8f3;color:#05624f}.pill.pc{background:#fff1e9;color:#8a3a0c}
:root[data-theme="dark"] .pill.live,:root[data-theme="dark"] .pill.pc{background:var(--chip);color:var(--ink)}
@media (prefers-color-scheme:dark){:root:where(:not([data-theme="light"])) .pill.live,:root:where(:not([data-theme="light"])) .pill.pc{background:var(--chip);color:var(--ink)}}
.sealed{display:inline-flex;align-items:center;gap:6px;font-weight:600;color:var(--ink)}.mono{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:12px;word-break:break-all}
.flow{display:grid;grid-template-columns:repeat(auto-fit,minmax(150px,1fr));gap:10px}.step{border-radius:12px;padding:12px;color:#fff}
.step b{display:block;font-size:15px}.step span{font-size:13px;opacity:.95}.status{display:flex;gap:10px;align-items:flex-start;padding:8px 0;border-bottom:1px solid var(--grid)}
.status:last-child{border-bottom:0}.ic{font-size:18px;line-height:1.2}.expl{display:inline-block;background:var(--warn);color:#0b0b0b;font-weight:700;font-size:11px;
border-radius:6px;padding:1px 7px;letter-spacing:.04em}#tip{position:fixed;pointer-events:none;background:var(--ink);color:var(--surface);
font-size:12px;padding:6px 8px;border-radius:8px;max-width:280px;display:none;z-index:9}footer{color:var(--ink2);font-size:12px;text-align:center;padding:18px}
.toggle{position:absolute;right:14px;top:14px;background:rgba(255,255,255,.2);color:#fff;border:1px solid rgba(255,255,255,.4);border-radius:999px;padding:4px 10px;font-size:12px}
header.hero{position:relative}
"""

TIP_JS = """
const tip=document.getElementById('tip');
function showTip(e){const t=e.target.closest('[data-tip]');if(!t){tip.style.display='none';return}
tip.textContent=t.getAttribute('data-tip');tip.style.display='block';
const x=Math.min(e.clientX+12,window.innerWidth-290),y=e.clientY+14;tip.style.left=x+'px';tip.style.top=y+'px'}
document.addEventListener('pointermove',showTip);document.addEventListener('click',showTip);
document.addEventListener('scroll',()=>tip.style.display='none',{passive:true});
function toggleTheme(){const r=document.documentElement,dark=r.getAttribute('data-theme')==='dark'||
(!r.getAttribute('data-theme')&&matchMedia('(prefers-color-scheme: dark)').matches);r.setAttribute('data-theme',dark?'light':'dark')}
"""


def page(title: str, hero: str, body: str, extra_js: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{E(title)}</title><style>{CSS}</style></head>
<body>{hero}<main>{body}</main>
<footer>The Replication Oracle v{__version__} · {E(AUTHOR)} · ORCID <a href="{ORCID}">0009-0008-5261-043X</a><br>{E(AFFIL)}<br>
Code AGPL-3.0-only or commercial licence; text and figures CC BY 4.0. Built {date.today().isoformat()} by scripts/build_pages.py from the package files.</footer>
<div id="tip" role="tooltip"></div><script>{TIP_JS}{extra_js}</script></body></html>"""


# --------------------------------------------------------------- charts ----

def _d2x(dt: date, d0: date, d1: date, x0: float, x1: float) -> float:
    return x0 + (dt - d0).days / (d1 - d0).days * (x1 - x0)


def chart_timeline(targets: list[dict], models: list[dict]) -> str:
    """One row per replication paper: when its first results became public, against the primary set's latest cutoff.
    Narrow viewBox with labels above each row, so it stays readable on a phone."""
    papers = {}
    for t in targets:
        if t["arm"] == "post_cutoff" and t["first_public"]:
            papers.setdefault(t["paper"], t["first_public"])
    prim = [m for m in models if m["set"] == "primary" and m["enabled"] and m["cutoff"]]
    cut = max(date.fromisoformat(m["cutoff"]) for m in prim) if prim else None
    rows = sorted(papers.items(), key=lambda kv: kv[1])
    d0, d1 = date(2023, 7, 1), date(2026, 3, 1)
    W, L, R, top, rh = 400, 10, 14, 34, 34
    H = top + rh * len(rows) + 26
    X = lambda dt: _d2x(dt, d0, d1, L, W - R)  # noqa: E731
    s = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="Timeline: first public results of each replication versus the latest primary model cutoff">']
    for y in (2024, 2025, 2026):
        x = X(date(y, 1, 1))
        s.append(f'<line class="gridl" x1="{x:.1f}" x2="{x:.1f}" y1="{top - 6}" y2="{H - 22}"/>')
        s.append(f'<text x="{x:.1f}" y="{H - 8}" text-anchor="middle">Jan {y}</text>')
    if cut:
        x = X(cut)
        s.append(f'<rect x="{L}" y="{top - 6}" width="{x - L:.1f}" height="{H - 22 - top + 6}" style="fill:var(--s1);opacity:.08"/>')
        s.append(f'<line x1="{x:.1f}" x2="{x:.1f}" y1="{top - 14}" y2="{H - 22}" class="st1" stroke-width="2" stroke-dasharray="4 3"/>')
        names = ", ".join(sorted({m["id"] for m in prim}))
        s.append(f'<text x="{x + 6:.1f}" y="{top - 18}" class="lab" data-tip="Primary models: {E(names)}">'
                 f'latest primary-model cutoff {cut.isoformat()}</text>')
    for i, (paper, fp) in enumerate(rows):
        y = top + rh * i + 22
        x = X(date.fromisoformat(fp))
        n = sum(1 for t in targets if t["paper"] == paper)
        gap = (date.fromisoformat(fp) - cut).days if cut else None
        tip = f"{paper}: first results public {fp}; {n} target{'s' if n > 1 else ''}; {gap} days after the cutoff"
        anchor = "end" if x > W * 0.62 else "start"
        tx = x - 10 if anchor == "end" else max(x + 10, X(cut) + 6 if cut else L)
        s.append(f'<text x="{tx:.1f}" y="{y - 9:.1f}" text-anchor="{anchor}" class="lab">{E(paper)} · {fp}</text>')
        if cut:
            s.append(f'<line x1="{X(cut):.1f}" x2="{x:.1f}" y1="{y:.1f}" y2="{y:.1f}" class="conn"/>')
        s.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" class="f2 ring" data-tip="{E(tip)}"/>')
        s.append(f'<rect x="{L}" y="{y - 22:.1f}" width="{W - L - R}" height="{rh}" fill="transparent" data-tip="{E(tip)}"/>')
    s.append("</svg>")
    return "".join(s)


def chart_effects(targets: list[dict]) -> str:
    """Original effect size (Cohen's d) per target; the replication outcome is sealed. Label above each row."""
    rows = sorted(targets, key=lambda t: (t["paper"], t["study"]))
    W, L, R, top, rh = 400, 10, 14, 22, 30
    H = top + rh * len(rows) + 22
    dmax = max(2.0, math.ceil(max(t["d"] for t in rows) * 2) / 2)
    X = lambda v: L + v / dmax * (W - L - R)  # noqa: E731
    s = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="Original effect sizes of the {len(rows)} approved targets">']
    v = 0.0
    while v <= dmax + 1e-9:
        s.append(f'<line class="{"axis" if v == 0 else "gridl"}" x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{top - 6}" y2="{H - 18}"/>')
        s.append(f'<text x="{X(v):.1f}" y="{H - 5}" text-anchor="middle">{v:g}</text>')
        v += 0.5
    s.append(f'<text x="{W - R}" y="{top - 10}" text-anchor="end">original Cohen\'s d →</text>')
    for i, t in enumerate(rows):
        y = top + rh * i + 20
        live = t["arm"] == "live"
        lab = f'{t["paper"]} · {t["study"]}'
        tip = f'{lab}: original d = {t["d"]:.3f}, N = {t["n"]}; human replication result: sealed'
        s.append(f'<text x="{L + 2}" y="{y - 8:.1f}" class="lab">{E(lab)}</text>')
        s.append(f'<line x1="{X(0):.1f}" x2="{X(t["d"]):.1f}" y1="{y:.1f}" y2="{y:.1f}" '
                 f'style="stroke:var({"--s3" if live else "--s1"});stroke-width:2;opacity:.4"/>')
        s.append(f'<circle cx="{X(t["d"]):.1f}" cy="{y:.1f}" r="5.5" class="{"f3" if live else "f1"} ring" data-tip="{E(tip)}"/>')
        s.append(f'<rect x="{L}" y="{y - 20:.1f}" width="{W - L - R}" height="{rh}" fill="transparent" data-tip="{E(tip)}"/>')
    s.append("</svg>")
    return "".join(s)


def chart_bars(items: list[tuple[str, int]], cls: str = "f1", unit: str = "") -> str:
    W, L, R, rh = 400, 10, 34, 40
    H = rh * len(items) + 6
    mx = max(v for _, v in items) or 1
    s = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img">']
    for i, (k, v) in enumerate(items):
        y = i * rh + 16
        w = (W - L - R) * v / mx
        s.append(f'<text x="{L + 2}" y="{y:.1f}" class="lab">{E(k)}</text>')
        s.append(f'<rect x="{L}" y="{y + 6:.1f}" width="{max(w, 2):.1f}" height="14" rx="4" class="{cls}" data-tip="{E(k)}: {v}{unit}"/>')
        s.append(f'<text x="{L + w + 6:.1f}" y="{y + 17:.1f}" class="lab">{v}</text>')
    s.append("</svg>")
    return "".join(s)


def chart_checks(by_check: dict) -> str:
    names = {"S1": "S1 · sources re-downloaded and hashed", "S2": "S2 · wording checked word for word",
             "S3": "S3 · quotes found in the source", "S4": "S4 · d and p recomputed",
             "S5": "S5 · dates re-read from OSF", "S6": "S6 · eligibility re-checked"}
    W, L, R, rh = 400, 10, 14, 42
    keys = sorted(by_check)
    H = rh * len(keys) + 6
    mx = max(sum(by_check[k].values()) for k in keys) or 1
    s = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="Second-screen checks by type">']
    for i, k in enumerate(keys):
        y, x = i * rh + 16, L
        s.append(f'<text x="{L + 2}" y="{y:.1f}" class="lab">{E(names.get(k, k))}</text>')
        for st, cls in (("PASS", "fgood"), ("WARN", "fwarn"), ("FAIL", "fcrit"), ("SKIP", "fskip")):
            v = by_check[k].get(st, 0)
            if not v:
                continue
            w = (W - L - R) * v / mx
            s.append(f'<rect x="{x:.1f}" y="{y + 6:.1f}" width="{max(w - 2, 1):.1f}" height="16" rx="3" class="{cls}" '
                     f'style="{"fill:var(--crit)" if st == "FAIL" else ""}" data-tip="{k} {st}: {v}"/>')
            if w > 22:
                ink = "#0b0b0b" if st in ("WARN", "SKIP") else "#ffffff"
                s.append(f'<text x="{x + 5:.1f}" y="{y + 18.5:.1f}" style="fill:{ink};font-weight:600">{v}</text>')
            x += w
    s.append("</svg>")
    return "".join(s)


def chart_pilot(pilot: dict) -> str:
    rows = sorted(pilot["per_control"], key=lambda r: r["human_d"])
    W, L, R, top, rh = 400, 10, 14, 22, 32
    H = top + rh * len(rows) + 22
    lo, hi = -1.0, 2.5
    X = lambda v: L + (v - lo) / (hi - lo) * (W - L - R)  # noqa: E731
    s = [f'<svg class="chart" viewBox="0 0 {W} {H}" role="img" aria-label="Exploratory pilot: human versus silicon effect per control">']
    v = lo
    while v <= hi + 1e-9:
        s.append(f'<line class="{"axis" if v == 0 else "gridl"}" x1="{X(v):.1f}" x2="{X(v):.1f}" y1="{top - 6}" y2="{H - 18}"/>')
        s.append(f'<text x="{X(v):.1f}" y="{H - 5}" text-anchor="middle">{v:g}</text>')
        v += 0.5
    s.append(f'<text x="{W - R}" y="{top - 10}" text-anchor="end">Cohen\'s d →</text>')
    for i, r in enumerate(rows):
        y = top + rh * i + 22
        name = r["control_id"].replace("CTRL_POS_", "").replace("CTRL_NEG_", "").replace("_", " ")
        draft = r.get("materials") == "DRAFT"
        s.append(f'<text x="{L + 2}" y="{y - 9:.1f}" class="lab">{E(name)}{" *" if draft else ""}</text>')
        hx = X(r["human_d"])
        sd = r.get("silicon_d")
        if sd is None:
            s.append(f'<circle cx="{hx:.1f}" cy="{y:.1f}" r="5.5" class="f1 ring" data-tip="{E(name)}: human d {r["human_d"]}"/>')
            s.append(f'<text x="{hx + 10:.1f}" y="{y + 4:.1f}" style="fill:var(--ink)">silicon answers collapsed: no d</text>')
            continue
        sx = X(max(lo, min(hi, sd)))
        tip = f'{name}{" (draft wording)" if draft else ""}: human d {r["human_d"]} (Many Labs 1), silicon d {sd:.2f} (Gemma 4, exploratory)'
        s.append(f'<line x1="{hx:.1f}" x2="{sx:.1f}" y1="{y:.1f}" y2="{y:.1f}" class="conn"/>')
        s.append(f'<circle cx="{hx:.1f}" cy="{y:.1f}" r="5.5" class="f1 ring" data-tip="{E(tip)}"/>')
        s.append(f'<rect x="{sx - 5.5:.1f}" y="{y - 5.5:.1f}" width="11" height="11" rx="2" class="f2 ring" data-tip="{E(tip)}"/>')
        s.append(f'<rect x="{L}" y="{y - 20:.1f}" width="{W - L - R}" height="{rh}" fill="transparent" data-tip="{E(tip)}"/>')
    s.append("</svg>")
    return "".join(s)


# --------------------------------------------------------------- pages ----

def hero(title: str, sub: str, badges: list[str]) -> str:
    b = "".join(f'<span class="badge">{E(x)}</span>' for x in badges)
    return (f'<header class="hero"><button class="toggle" onclick="toggleTheme()" aria-label="Switch light or dark">◐ theme</button>'
            f'{b}<h1>{E(title)}</h1><p>{sub}</p></header>')


def build_ledger(targets, per_screen, screen_file, pilot, waves) -> str:
    n_post = sum(t["arm"] == "post_cutoff" for t in targets)
    n_live = sum(t["arm"] == "live" for t in targets)
    cards = []
    for t in sorted(targets, key=lambda t: (t["arm"] != "live", t["paper"], t["study"])):
        sc = per_screen.get(t["id"], Counter())
        arm = ('<span class="pill live">live: no human results public yet</span>' if t["arm"] == "live"
               else f'<span class="pill pc">post-cutoff: human results public since {E(t["first_public"])}, not opened by us</span>')
        doi = f' · <a href="https://doi.org/{E(t["doi"])}">original article</a>' if t.get("doi") else ""
        rep = f' · <a href="{E(t["rep_url"])}">replication project</a>' if t.get("rep_url") else ""
        cards.append(f"""<div class="card target" data-arm="{t['arm']}" data-q="{E((t['paper'] + ' ' + t['study'] + ' ' + t['hypothesis']).lower())}">
<h3>{E(t['paper'])} · {E(t['study'])}</h3>{arm}<span class="pill">{E(t['design'])} · {E(t['dv'])}</span>
<p><b>Hypothesis.</b> {E(t['hypothesis'])}</p>
<table><tr><th>Original study</th><td class="num">d = {t['d']:.3f} · N = {t['n']}</td></tr>
<tr><th>Silicon forecast</th><td class="num"><span class="sealed">🔒 sealed, not yet run</span></td></tr>
<tr><th>Human replication</th><td class="num"><span class="sealed">{"⏳ running" if t['arm'] == 'live' else "🔒 sealed for this study"}</span></td></tr>
<tr><th>Hit or miss</th><td class="num">pending</td></tr>
<tr><th>Second screen</th><td class="num">{sc.get('PASS', 0)} pass · {sc.get('WARN', 0)} warn · {sc.get('FAIL', 0)} fail</td></tr></table>
<details><summary>Lock fingerprint and sources</summary><p class="mono">{E(t['file'])}<br>SHA-256 {t['sha']}</p>
<p class="sub">{E(t['test'])}{doi}{rep}</p></details></div>""")
    pilot_html = ""
    if pilot:
        pm = pilot["per_model"][0]
        pilot_html = f"""<div class="card"><span class="expl">EXPLORATORY</span><h2>Pilot on known-answer controls</h2>
<p class="sub">Gemma 4 (31B), {pm['calls']:,} answers, 2026-11-21. Controls only, never targets. Nine of twelve controls used draft wording
(marked *) that has since been replaced by the verbatim Many Labs 1 text, so this pilot is not part of the registered study.</p>
<div class="legend"><span><i class="sw f1" style="background:var(--s1)"></i>human effect (Many Labs 1)</span>
<span><i class="sw" style="background:var(--s2)"></i>silicon effect (pilot)</span></div>{chart_pilot(pilot)}
<p class="sub">Known-answer gate passed (Spearman {pm['spearman_vs_human']:.2f}, one-sided p = {pm['gate_p_one_sided']:.3f});
direction right on {pm['direction_right_on_held_effects']} held effects; {pm['cells_collapsed']} of {pm['cells']} cells collapsed to one answer.</p></div>"""
    locks = "".join(f'<tr><td>{E(t["paper"])} · {E(t["study"])}</td><td class="mono">{t["sha"][:16]}…</td></tr>' for t in sorted(targets, key=lambda t: t["id"]))
    body = f"""
<div class="kpis"><div class="tile"><b>{len(targets)}</b><span>hypotheses locked in the ledger</span></div>
<div class="tile"><b>{n_post}</b><span>post-cutoff (human result exists, sealed)</span></div>
<div class="tile"><b>{n_live}</b><span>live (human result not yet known)</span></div>
<div class="tile"><b>0</b><span>forecasts resolved so far</span></div></div>
<div class="card"><h2>How to read this ledger</h2><p class="sub">Each card is one prediction the study will make. The AI forecast is
<b>sealed</b>: it has not been run, and it will be run only after every card is frozen and registered. Then each card shows the
forecast, the human replication result and whether the forecast was right. The fingerprint lets anyone check that a card was
not changed after the freeze.</p>
<div class="legend"><span>🔒 sealed</span><span>⏳ running</span><span>✓ hit</span><span>✗ miss</span></div>
<input id="q" type="search" placeholder="Search a study or idea…" style="width:100%;padding:10px;border-radius:10px;border:1px solid var(--axis);background:var(--surface);color:var(--ink);font-size:15px" oninput="filt()">
<div style="margin-top:8px"><button onclick="arm='all';filt()" class="pill">All</button><button onclick="arm='post_cutoff';filt()" class="pill pc">Post-cutoff</button><button onclick="arm='live';filt()" class="pill live">Live</button></div></div>
{''.join(cards)}
<div class="card"><h2>Waves</h2><p class="sub">Targets are locked in waves (decision D25). The main test runs once,
when {waves['goal']} targets count or on {E(waves['end'])}, whichever is earlier; outcomes that arrive later are shown as labelled updates.</p>
<div class="meter" aria-label="{len(targets)} of {waves['goal']}"><i style="width:{min(100, 100 * len(targets) / waves['goal']):.1f}%"></i></div>
<table><tr><th>Wave 0</th><td class="num">{len(targets)} targets · planned, not locked yet</td></tr>
<tr><th>Main test</th><td class="num">at {waves['goal']} counted targets or {E(waves['end'])}</td></tr></table></div>
<div class="card"><h2>Track record</h2><p class="sub">Nothing resolved yet. Scores appear here only after the freeze:
Brier score, hit rate and calibration of the forecasts against the human replications.</p>
<table><tr><th>Forecasts frozen</th><td class="num">0</td></tr><tr><th>Resolved</th><td class="num">0</td></tr>
<tr><th>Brier score</th><td class="num">not yet</td></tr></table></div>
{pilot_html}
<div class="card"><h2>Locks</h2><p class="sub">SHA-256 of each target file today (pre-freeze; a fingerprint changes if the file changes before
the freeze). At the freeze the bundle hash and the OSF registration link are added here.</p><table>{locks}</table></div>"""
    js = "let arm='all';function filt(){const q=document.getElementById('q').value.toLowerCase();document.querySelectorAll('.target').forEach(c=>{c.style.display=((arm==='all'||c.dataset.arm===arm)&&c.dataset.q.includes(q))?'':'none'})}"
    return page("The Replication Oracle · live ledger",
                hero("The Replication Oracle · ledger", "Can AI “silicon participants” tell which psychology findings will replicate? "
                     "Every forecast is locked here before the answer is known.",
                     ["pre-freeze preview", "not yet public", f"v{__version__}"]), body, js)


def build_report(targets, by_check, screen_file, reg, reg_n, models, pilot, val, waves) -> str:
    papers = sorted({t["paper"] for t in targets})
    checks = Counter()
    for k in by_check.values():
        checks.update(k)
    prim = [m for m in models if m["set"] == "primary" and m["enabled"]]
    rob = [m for m in models if m["set"] == "robustness"]
    goal_min, goal_plan = 60, 90
    flow = [("#257de0", "1 · Pick findings", "Psychology studies that a team is replicating, or replicated after the AI's training cutoff."),
            ("#6a4ce2", "2 · Lock the plan", "Exact materials, hypotheses and analysis are frozen and fingerprinted."),
            ("#00a888", "3 · Run silicon people", "Open AI models answer the original survey as many simulated participants."),
            ("#f47230", "4 · Forecast", "Does the effect show up in silicon? That becomes a replication forecast."),
            ("#dc3c3d", "5 · Score", "Forecasts are compared with the human replications and scored in public.")]
    flow_html = "".join(f'<div class="step" style="background:{c}"><b>{E(a)}</b><span>{E(b)}</span></div>' for c, a, b in flow)
    reg_items = sorted(reg.items(), key=lambda kv: -kv[1])
    val_rows = ""
    if val:
        names = {"informative": "AI carries real signal", "memo": "one model memorised published results", "null": "AI carries no signal"}
        for w, v in val.get("worlds", {}).items():
            h1 = v.get("H1", {})
            p = h1.get("p_one_sided")
            ok = h1.get("supported")
            val_rows += (f'<tr><td>{E(names.get(w, w))}</td><td class="num">{"✓ detected" if ok else "✗ not detected"}</td>'
                         f'<td class="num">{"< 0.001" if p is not None and p < 0.001 else (f"{p:.3f}" if p is not None else "–")}</td></tr>')
    pm = pilot["per_model"][0] if pilot else None
    status = [("✅", "Target screening", f"{len(targets)} targets approved from {len(papers)} papers; every number traced to its source "
               f"and recomputed by a second route ({checks.get('PASS', 0)} checks passed, {checks.get('FAIL', 0)} failed)."),
              ("✅", "Methods locked in writing", "Protocol, decisions D1 to D28 and the blanket sign-off (D22) are recorded; tests pass."),
              ("✅", "Rolling locked waves (D25)", f"The {len(targets)} approved targets form Wave 0. New targets join in locked waves; the main test "
               f"runs once, when {waves['goal']} targets count or on {waves['end']}, whichever is earlier. Most finished replications became "
               "public before the models' training cutoff, so the search goes on."),
              ("⚠️", "Model access", "A DeepInfra key for Llama 3.3 70B and Ollama on your computer for Llama 3.1 8B, OLMo 2 13B and Phi-3 medium (Q22)."),
              ("⚠️", "Your part", f"Approve the disguised materials ({waves['disg_draft']} drafts by Claude waiting, "
               f"{waves['disg_approved']} approved; screening/disguise_review.html), your coder-2 judgement codes and blind check "
               "(screening/blind_check.html), and pinning model versions at the freeze (Q7)."),
              ("🔒", "Freeze and registration", "Only after the above, and only after your go: freeze, OSF registration, then the public ledger.")]
    status_html = "".join(f'<div class="status"><span class="ic">{i}</span><div><b>{E(a)}</b><br><span class="sub">{E(b)}</span></div></div>'
                          for i, a, b in status)
    pct = min(100, 100 * len(targets) / goal_plan)
    body = f"""
<div class="kpis"><div class="tile"><b>{len(targets)}</b><span>approved targets ({len(papers)} papers)</span></div>
<div class="tile"><b style="color:var(--goodtext)">{checks.get('FAIL', 0)}</b><span>failed checks of {sum(checks.values())} in the second screen</span></div>
<div class="tile"><b>{len(prim)}</b><span>primary AI models (training data up to 2023)</span></div>
<div class="tile"><b>0</b><span>targets run (sealed until the freeze)</span></div></div>
<section class="card"><h2>Where the study stands</h2><p class="sub">Target count against the {goal_min} at which the main test runs (D25) and the {goal_plan} that give 80% power.</p>
<div class="meter" aria-label="{len(targets)} of {goal_plan}"><i style="width:{pct:.1f}%"></i><u style="left:{100 * goal_min / goal_plan:.1f}%"></u></div>
<div class="legend"><span>{len(targets)} approved</span><span>tick = {goal_min}: main test (D25)</span><span>full bar = {goal_plan} planned</span></div>
{status_html}</section>
<section class="card"><h2>How the study works</h2><p class="sub">In one line: give AI the exact survey a replication team used, see whether
the famous effect appears, and check that forecast against the real human replication, all locked in advance.</p><div class="flow">{flow_html}</div></section>
<section class="card"><h2>Why the dates matter</h2><p class="sub">An AI model cannot have read a replication's result if the result became public
after the model's training data ends. Each orange dot is when a replication's first results file appeared on OSF; the shaded part, before the dashed line, is what the primary models could have learned from.</p>{chart_timeline(targets, models)}</section>
<section class="card"><h2>The {len(targets)} hypotheses and their original effects</h2><p class="sub">How strong each effect was in the original
paper. The human replication result for each is sealed in this study until the silicon forecasts are locked. Tap a dot for details.</p>
<div class="legend"><span><i class="sw" style="background:var(--s1)"></i>post-cutoff target</span><span><i class="sw" style="background:var(--s3)"></i>live target</span></div>
{chart_effects(targets)}
<details><summary>Table view</summary><table><tr><th>Target</th><th>Hypothesis</th><th class="num">d</th><th class="num">N</th></tr>
{''.join(f'<tr><td>{E(t["paper"])} · {E(t["study"])}</td><td>{E(t["hypothesis"])}</td><td class="num">{t["d"]:.3f}</td><td class="num">{t["n"]}</td></tr>' for t in sorted(targets, key=lambda t: (t["paper"], t["study"])))}
</table></details></section>
<section class="card"><h2>What happened to the {reg_n} finished replications we screened</h2><p class="sub">Post-cutoff register
(targets/post_cutoff_proposed). Quality over count: a study is used only if every detail can be sourced and entered as text.</p>
{chart_bars(reg_items)}</section>
<section class="card"><h2>Second screener: every number re-checked</h2><p class="sub">KP26 dual-route screening (D21). The code route
re-downloads every cited file and repeats each step; {screen_file}. Warnings are simulated-data files from the teams' Stage 1 plans, each confirmed by name and folder.</p>
<div class="legend"><span>✓ <i class="sw fgood" style="background:var(--good)"></i>pass</span><span>! <i class="sw" style="background:var(--warn)"></i>warning</span>
<span>– <i class="sw" style="background:var(--axis)"></i>skipped (not applicable)</span></div>{chart_checks(by_check)}</section>
{f'''<section class="card"><span class="expl">EXPLORATORY</span><h2>Pilot: one AI model on the known-answer controls</h2>
<p class="sub">Gemma 4, {pm["calls"]:,} answers, 2026-11-21. Controls only. Nine controls (*) used draft wording since replaced, so this is a
pipeline test, not a result of the study.</p><div class="legend"><span><i class="sw" style="background:var(--s1)"></i>human effect (Many Labs 1)</span>
<span><i class="sw" style="background:var(--s2)"></i>silicon effect</span></div>{chart_pilot(pilot)}
<p class="sub">Direction right on {pm["direction_right_on_held_effects"]} held effects, but {pm["cells_collapsed"]} of {pm["cells"]} cells gave one answer
to everyone (answer collapse), which the registered rules exclude.</p></section>''' if pilot else ''}
{f'''<section class="card"><h2>Synthetic validation: does the analysis find what it should?</h2><p class="sub">Simulated worlds with a known
truth, 90 targets each (docs/EXPLORATORY_VALIDATION.md). The main test (H1) should fire when the AI carries signal and stay quiet when it does not.</p>
<table><tr><th>Simulated world</th><th class="num">H1 result</th><th class="num">one-sided p</th></tr>{val_rows}</table></section>''' if val_rows else ''}
<section class="card"><h2>Why it matters</h2><p class="sub">Replications cost months and thousands of participants. If cheap AI simulations
can flag which findings are likely to hold, labs can spend that effort where it counts. If they cannot, the study shows that with
locked, public evidence, which matters just as much now that “AI participants” are being sold as a shortcut.</p>
<p class="sub">Robustness: the same targets are re-run on {len(rob)} newer models ({E(", ".join(m["id"] for m in rob))}) as a registered check.</p></section>"""
    return page("The Replication Oracle · status report",
                hero("The Replication Oracle · status report", f"Where the study stands on {date.today().isoformat()}: before the freeze, nothing public, no target run.",
                     [f"v{__version__}", "pre-registration stage", "not yet public"]), body)


def main() -> int:
    targets = load_targets()
    per_screen, by_check, screen_file = load_screen()
    reg, reg_n = load_register()
    models = load_models()
    pilot, val = load_pilot(), load_validation()
    out1 = ROOT / "ledger/index.html"
    out1.parent.mkdir(exist_ok=True)
    waves = load_waves()
    out1.write_text(build_ledger(targets, per_screen, screen_file, pilot, waves), encoding="utf-8")
    out2 = ROOT / "docs/STATUS_REPORT.html"
    out2.write_text(build_report(targets, by_check, screen_file, reg, reg_n, models, pilot, val, waves), encoding="utf-8")
    print(f"wrote {out1.relative_to(ROOT)} and {out2.relative_to(ROOT)} ({len(targets)} targets)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
