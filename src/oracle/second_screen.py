# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""KP26 dual-route screening: the code route of the second screener.

The first screener (a person or an AI assistant) writes a target spec by
reading the replication's public files. This module checks that spec by a
second, independent route, from the public sources themselves, with no
input from the first screener except the pointers in the spec's
`evidence:` block:

  S1 sources     every cited OSF file exists; it is downloaded fresh and its
                 SHA-256 is recorded.
  S2 wording     every sentence of every condition text, question and answer
                 option is found word for word in the materials file.
  S3 quotes      every quoted statistic is found word for word in its source
                 file, and every number in the stat appears in its quote.
  S4 numbers     effect_d and p_value are recomputed from the quoted stats
                 and must match the spec to the precision the spec gives.
  S5 dates       post_cutoff: the named first-results file exists and its
                 date matches first_public_date; any EARLIER file that looks
                 like results (real data, Stage 2, thesis) fails the check.
                 live: no results-like file may exist at all.
  S6 eligibility the earliest results date found must be after the latest
                 training cutoff of the primary model set.

Files are listed by name and date only. Results files are never opened:
only the materials and the Stage 1 files named in `evidence` are
downloaded. The blind route (a person typing the key facts without seeing
the spec) is `screening/blind_check.html`.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import json
import math
import re
import subprocess
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path

from scipy import stats as st

API = "https://api.osf.io/v2"
FILES = "https://files.osf.io/v1/resources/{node}/providers/osfstorage/{fid}?direct"
LOGIT_TO_D = math.sqrt(3) / math.pi

# Results-like files. A NAME that says real data, thesis or Stage 2 always counts,
# even inside a "simulated" folder. A FOLDER that says Stage 2 counts unless the
# path also says simulated/pilot. Other data files only raise a warning.
NAME_RE = re.compile(r"real[-_ ]?data|thesis|dissertation|stage[-_ ]?2|pcirr[-_ ]?s2", re.I)
PATH_RE = re.compile(r"stage[-_ ]?2|pcirr[-_ ]?s2", re.I)
SIM_RE = re.compile(r"simulat|pilot|pretest|mock|fake|dummy", re.I)
MATERIALS_RE = re.compile(r"material|questionnaire|qualtrics|survey|\.qsf$", re.I)


def is_resultish(path: str, name: str) -> bool:
    if NAME_RE.search(name):
        return True
    return bool(PATH_RE.search(path)) and not SIM_RE.search(path) and not MATERIALS_RE.search(path)


DATA_RE = re.compile(r"\.(sav|csv|xlsx?|omv|rds|rdata|dta|tsv)$", re.I)


# ----------------------------------------------------------------- statistics
def recompute(item: dict) -> dict:
    """Return {"d": ..., "p": ...} for one evidence stat. Every formula is
    the one written in the spec's effect_conversion_note."""
    k = item["kind"]
    if k == "two_proportions":
        (a1, n1), (b1, n2) = item["a"], item["b"]
        a0, b0 = n1 - a1, n2 - b1
        d = math.log((a1 * b0) / (a0 * b1)) * LOGIT_TO_D if min(a1, a0, b1, b0) > 0 else float("nan")
        N, A = n1 + n2, a1 + b1
        chi2 = N * (a1 * b0 - b1 * a0) ** 2 / (n1 * n2 * A * (N - A))
        return {"d": d, "p": float(st.chi2.sf(chi2, 1)), "chi2": chi2}
    if k == "chi2":
        p = float(st.chi2.sf(item["value"], item["df"]))
        out = {"p": p}
        if item["df"] == 1 and item.get("n"):
            phi = math.sqrt(item["value"] / item["n"])
            out["d"] = 2 * phi / math.sqrt(1 - phi ** 2)
        return out
    if k == "t_independent":
        t, df = item["value"], item["df"]
        p = float(2 * st.t.sf(abs(t), df))
        if item.get("n1") and item.get("n2"):      # group sizes known (e.g. Welch's t): d = t * sqrt(1/n1 + 1/n2)
            return {"d": t * math.sqrt(1 / item["n1"] + 1 / item["n2"]), "p": p}
        return {"d": 2 * t / math.sqrt(df), "p": p}
    if k == "z":
        z, n = item["value"], item["n"]
        if "n_parts" in item and sum(item["n_parts"]) != n:
            raise ValueError(f"z stat: n_parts {item['n_parts']} do not add up to n = {n}")
        phi = abs(z) / math.sqrt(n)
        return {"d": math.copysign(2 * phi / math.sqrt(1 - phi ** 2), z), "p": float(2 * st.norm.sf(abs(z)))}
    if k == "f_1":
        t, df = math.sqrt(item["value"]), item["df2"]
        return {"d": 2 * t / math.sqrt(df), "p": float(st.f.sf(item["value"], 1, df))}
    if k == "t_one_sample":
        t, df = item["value"], item["df"]
        return {"d": t / math.sqrt(df + 1), "p": float(2 * st.t.sf(abs(t), df))}
    if k == "one_proportion":
        x, n, ref = item["k"], item["n"], item["reference"]
        d = (math.log(x / (n - x)) - math.log(ref / (1 - ref))) * LOGIT_TO_D
        chi2 = (x - n * ref) ** 2 / (n * ref) + ((n - x) - n * (1 - ref)) ** 2 / (n * (1 - ref))
        return {"d": d, "p": float(st.chi2.sf(chi2, 1)), "chi2": chi2}
    raise ValueError(f"unknown evidence kind {k!r}")


def numbers_in(item: dict) -> list[str]:
    """The numbers a quote must contain for this stat."""
    keys = {"two_proportions": [], "chi2": ["value"], "t_independent": ["value", "df", "n1", "n2"], "f_1": ["value", "df2"],
            "t_one_sample": ["value", "df"], "one_proportion": ["k", "n"], "z": ["value", "n_parts"]}[item["kind"]]
    nums = [item[k] for k in keys if k in item]
    if item["kind"] == "z" and "n_parts" in item:      # N given as the two group sizes printed in the source
        nums = [item["value"], *item["n_parts"]]
    if item["kind"] == "two_proportions":
        nums = [*item["a"], *item["b"]]
    return [_fmt(x) for x in nums]


def _fmt(x) -> str:
    return str(int(x)) if float(x) == int(x) else str(x)


def _decimals(x: float) -> int:
    s = repr(float(x))
    if "e" in s:
        return 99
    return len(s.split(".")[1].rstrip("0")) if "." in s else 0


def matches_to_precision(claimed: float, got: float, relative: bool = False) -> bool:
    """True if `got` rounds to `claimed` at the precision `claimed` is written to.
    p-values are compared on two significant digits instead (they are often
    written as 1.25e-07)."""
    if relative:
        if claimed == 0:
            return got == 0
        sig = 2
        return float(f"{claimed:.{sig - 1}e}") == float(f"{got:.{sig - 1}e}") or \
            abs(got - claimed) / abs(claimed) < 0.02
    return round(got, _decimals(claimed)) == round(claimed, _decimals(claimed)) or abs(got - claimed) < 1e-9


# ----------------------------------------------------------------- OSF access
@dataclass
class OsfFile:
    node: str
    path: str
    name: str
    fid: str
    size: int | None
    created: str
    modified: str


@dataclass
class Osf:
    cache: Path
    offline: bool = False
    _listing: dict = field(default_factory=dict)

    def _get(self, url: str) -> dict:
        url = url.replace("[", "%5B").replace("]", "%5D")
        err = None
        for i in range(4):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "replication-oracle-second-screen"})
                with urllib.request.urlopen(req, timeout=90) as r:
                    return json.load(r)
            except Exception as e:  # noqa: BLE001 - network errors are reported, not hidden
                err = e
                time.sleep(2 * (i + 1))
        raise RuntimeError(f"OSF request failed: {url}: {err}")

    def files(self, node: str) -> list[OsfFile]:
        """All osfstorage files of a node or registration and its children."""
        if node in self._listing:
            return self._listing[node]
        cp = self.cache / f"osf_listing_{node}.json"
        if self.offline and cp.exists():
            out = [OsfFile(**x) for x in json.loads(cp.read_text())["files"]]
            self._listing[node] = out
            return out
        out: list[OsfFile] = []
        kind = None
        for k in ("nodes", "registrations"):
            try:
                self._get(f"{API}/{k}/{node}/")
                kind = k
                break
            except RuntimeError:
                continue
        if kind is None:
            raise RuntimeError(f"OSF id {node} is neither a public node nor a registration")
        self._walk(f"{API}/{kind}/{node}/files/osfstorage/", node, "", out)
        url = f"{API}/{kind}/{node}/children/"
        while url:
            j = self._get(url)
            for c in j.get("data", []):
                self._walk(f"{API}/{kind}/{c['id']}/files/osfstorage/", c["id"], c["attributes"]["title"] + "/", out)
            url = (j.get("links") or {}).get("next")
        self.cache.mkdir(parents=True, exist_ok=True)
        cp.write_text(json.dumps({"node": node, "listed_at": _now(), "files": [f.__dict__ for f in out]}, indent=1))
        self._listing[node] = out
        return out

    def _walk(self, url: str, node: str, prefix: str, out: list) -> None:
        while url:
            j = self._get(url)
            for d in j.get("data", []):
                a = d["attributes"]
                if a["kind"] == "folder":
                    self._walk(d["relationships"]["files"]["links"]["related"]["href"], node,
                               prefix + a["name"] + "/", out)
                else:
                    out.append(OsfFile(node, prefix + a["name"], a["name"], d["id"], a.get("size"),
                                       (a.get("date_created") or "")[:10], (a.get("date_modified") or "")[:10]))
            url = (j.get("links") or {}).get("next")

    def find(self, node: str, name: str, folder: str | None = None) -> list[OsfFile]:
        hits = [f for f in self.files(node) if f.name == name]
        if folder:
            hits = [f for f in hits if f.path.startswith(folder)]
        return hits

    def text(self, f: OsfFile) -> tuple[str, str]:
        """Download a materials or Stage 1 file and return (plain text, sha256)."""
        self.cache.mkdir(parents=True, exist_ok=True)
        raw = self.cache / f"{f.fid}_{f.name}"
        if not raw.exists():
            if self.offline:
                raise RuntimeError(f"offline and not cached: {f.path}")
            req = urllib.request.Request(FILES.format(node=f.node, fid=f.fid),
                                         headers={"User-Agent": "replication-oracle-second-screen"})
            with urllib.request.urlopen(req, timeout=300) as r:
                raw.write_bytes(r.read())
        sha = hashlib.sha256(raw.read_bytes()).hexdigest()
        suf = raw.suffix.lower()
        if suf == ".pdf":
            # both layouts: -layout keeps lines whole, the raw order keeps side-by-side
            # answer options (two columns) whole
            txt = "\n".join(subprocess.run(["pdftotext", *mode, str(raw), "-"], capture_output=True,
                                           text=True, check=True).stdout for mode in (["-layout"], ["-raw"]))
        elif suf == ".docx":
            import docx  # python-docx
            doc = docx.Document(str(raw))
            parts = [p.text for p in doc.paragraphs]
            for tb in doc.tables:
                for row in tb.rows:
                    parts.extend(c.text for c in row.cells)
            txt = "\n".join(parts)
        else:
            txt = raw.read_text(encoding="utf-8", errors="replace")
        return txt, sha


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ----------------------------------------------------------------- wording
def norm(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"').replace("\u00a0", " ").replace("\u00b2", "2")
    s = re.sub(r"—\s+", "—", s)
    s = re.sub(r"-\s+", "-", s)
    return re.sub(r"\s+", " ", s).strip()


def material_parts(t: dict) -> list[tuple[str, str]]:
    d = t["design"]
    parts = [(c["id"], c["text"]) for c in d["conditions"]]
    parts += [(c["id"] + ".question", c["question"]) for c in d["conditions"] if c.get("question")]
    parts.append(("dv.question", d["dv"]["question"]))
    parts += [(f"dv.items[{i}]", str(x)) for i, x in enumerate(d["dv"].get("items") or [])]
    dv = d["dv"]
    if dv.get("type") == "choice":
        if any(c.get("options") for c in d["conditions"]):
            parts += [(f"{c['id']}.options[{i}]", str(o)) for c in d["conditions"]
                      for i, o in enumerate(c.get("options") or [])]
        else:
            parts += [(f"dv.options[{i}]", str(o)) for i, o in enumerate(dv.get("options", []))]
    elif dv.get("type") == "likert" and dv.get("labels"):
        parts += [(f"dv.labels[{i}]", str(o)) for i, o in enumerate(dv["labels"])]
    return parts


def missing_sentences(t: dict, source: str, allow: list[str]) -> list[tuple[str, str]]:
    src = norm(source)
    bad = []
    for where, text in material_parts(t):
        for line in re.split(r"\n+", text):
            line = re.sub(r"^[A-Z]: ", "", line.strip())
            for w in allow:
                line = line.replace(w, " ")
            for sent in re.split(r"(?<=[.?!])\s+", norm(line)):
                if sent and sent not in src:
                    bad.append((where, sent))
    return bad


# ----------------------------------------------------------------- the screen
@dataclass
class Check:
    target: str
    code: str
    status: str   # PASS | FAIL | WARN | SKIP
    detail: str


def screen_target(t: dict, osf: Osf, primary_cutoff: str) -> tuple[list[Check], list[dict]]:
    tid = t["id"]
    ev = t.get("evidence")
    checks: list[Check] = []
    sources: list[dict] = []

    def add(code, status, detail):
        checks.append(Check(tid, code, status, detail))

    if not ev:
        add("S0", "FAIL", "no evidence block: the spec cannot be checked by the code route")
        return checks, sources
    node = ev["osf_project"]

    # S1 + S2: materials
    try:
        hits = osf.find(ev.get("materials_node", node), ev["materials_file"], ev.get("materials_folder"))
    except RuntimeError as e:
        add("S1", "FAIL", str(e))
        return checks, sources
    if len(hits) != 1:
        add("S1", "FAIL", f"materials file {ev['materials_file']!r} found {len(hits)} times in {node}")
    else:
        f = hits[0]
        txt, sha = osf.text(f)
        sources.append({"target": tid, "role": "materials", "osf_node": f.node, "file_id": f.fid,
                        "path": f.path, "date_created": f.created, "sha256": sha})
        add("S1", "PASS", f"materials {f.path} ({f.fid}, created {f.created}) sha256 {sha[:16]}")
        bad = missing_sentences(t, txt, ev.get("verbatim_allow", []))
        if bad:
            add("S2", "FAIL", f"{len(bad)} sentence(s) not in the materials, first: [{bad[0][0]}] {bad[0][1][:100]}")
        else:
            add("S2", "PASS", f"all {len(material_parts(t))} material parts found word for word")

    # S3 + S4: statistics
    stat_texts: dict[str, str] = {}
    results: dict[str, dict] = {}
    for item in ev.get("stats", []):
        src_name = item.get("source_file", ev.get("stats_file"))
        src_node = item.get("source_node", ev.get("stats_node", node))
        key = f"{src_node}/{src_name}"
        if key not in stat_texts:
            sh = osf.find(src_node, src_name, item.get("source_folder", ev.get("stats_folder")))
            if len(sh) != 1:
                add("S3", "FAIL", f"{item['id']}: source {src_name!r} found {len(sh)} times in {src_node}")
                continue
            stxt, ssha = osf.text(sh[0])
            stat_texts[key] = norm(stxt)
            sources.append({"target": tid, "role": "statistics", "osf_node": sh[0].node, "file_id": sh[0].fid,
                            "path": sh[0].path, "date_created": sh[0].created, "sha256": ssha})
        quotes = [norm(q) for q in (item["quote"] if isinstance(item["quote"], list) else [item["quote"]])]
        lost = [q for q in quotes if q not in stat_texts[key]]
        quote = " | ".join(quotes)
        if lost:
            add("S3", "FAIL", f"{item['id']}: quote not found in {src_name}: {lost[0][:100]}")
        else:
            missing = [n for n in numbers_in(item) if not re.search(rf"(?<![\d.]){re.escape(n)}(?![\d])", quote)]
            if missing:
                add("S3", "FAIL", f"{item['id']}: numbers {missing} are not in the quote")
            else:
                add("S3", "PASS", f"{item['id']}: quote found in {src_name}; numbers {numbers_in(item)} present")
        results[item["id"]] = recompute(item)

    o = t["original"]
    for field_, src_key, rel in (("effect_d", "effect_d_from", False), ("p_value", "p_value_from", True)):
        sid = ev.get(src_key)
        claimed = o.get(field_)
        if sid is None or claimed is None:
            add("S4", "SKIP", f"{field_}: no {src_key} in evidence or no value in the spec")
            continue
        if sid not in results:
            add("S4", "FAIL", f"{field_}: evidence stat {sid!r} missing or unreadable")
            continue
        key = "d" if field_ == "effect_d" else "p"
        got = results[sid].get(key)
        if got is None:
            add("S4", "FAIL", f"{field_}: stat {sid!r} ({ev['stats'][0]['kind']}) cannot give {key}")
        elif matches_to_precision(float(claimed), got, relative=rel):
            add("S4", "PASS", f"{field_} = {claimed} recomputed from {sid} as {got:.6g}")
        else:
            add("S4", "FAIL", f"{field_} = {claimed} but {sid} gives {got:.6g}")

    # S5 + S6: dates and eligibility
    try:
        allf = osf.files(node)
    except RuntimeError as e:
        add("S5", "FAIL", str(e))
        return checks, sources
    resultish = [f for f in allf if is_resultish(f.path, f.name)]
    dataish = [f for f in allf if DATA_RE.search(f.name) and f not in resultish]
    earliest = min((f.created for f in resultish), default=None)
    arm = t.get("arm")
    if arm == "live":
        if resultish:
            first = min(resultish, key=lambda f: f.created)
            add("S5", "FAIL", f"live target but results-like files exist, earliest {first.path} ({first.created})")
        else:
            reg = (t["replication"].get("ipa_date") or "")
            late = [f for f in dataish if f.created > reg] if reg else dataish
            add("S5", "WARN" if late else "PASS",
                f"no results-like file among {len(allf)}" + (f"; {len(late)} data file(s) dated after "
                                                              f"registration, e.g. {late[0].path} ({late[0].created})" if late else ""))
        add("S6", "SKIP", "live targets have no results date")
        return checks, sources

    claimed = str(t["replication"].get("first_public_date") or "")
    named = osf.find(node, ev["first_results_file"]) if ev.get("first_results_file") else []
    if len(named) != 1:
        add("S5", "FAIL", f"first_results_file {ev.get('first_results_file')!r} found {len(named)} times")
    else:
        f = named[0]
        if f.created == claimed:
            add("S5", "PASS", f"{f.path} created {f.created} = first_public_date")
        else:
            add("S5", "FAIL", f"{f.path} created {f.created}, spec says {claimed}")
    if earliest and claimed and earliest < claimed:
        first = min(resultish, key=lambda f: f.created)
        add("S5", "FAIL", f"an earlier results-like file exists: {first.path} created {first.created}; "
                          "first_public_date must be the earliest")
    early_data = [f for f in dataish if claimed and f.created < claimed]
    if early_data:
        e0 = min(early_data, key=lambda f: f.created)
        add("S5", "WARN", f"{len(early_data)} data file(s) dated before first_public_date, earliest "
                          f"{e0.path} ({e0.created}): confirm they are simulated")
    basis = min([x for x in (earliest, claimed) if x], default=None)
    if basis is None:
        add("S6", "FAIL", "no results date")
    elif basis > primary_cutoff:
        add("S6", "PASS", f"earliest results date {basis} > primary cutoff {primary_cutoff}")
    else:
        add("S6", "FAIL", f"earliest results date {basis} <= primary cutoff {primary_cutoff}")
    return checks, sources


def run(spec_paths: list[Path], out_dir: Path, primary_cutoff: str, offline: bool = False) -> dict:
    import yaml
    osf = Osf(cache=out_dir / "cache", offline=offline)
    all_checks: list[Check] = []
    all_sources: list[dict] = []
    for p in spec_paths:
        t = yaml.safe_load(p.read_text(encoding="utf-8"))
        c, s = screen_target(t, osf, primary_cutoff)
        all_checks += c
        all_sources += s
    out_dir.mkdir(parents=True, exist_ok=True)
    day = dt.date.today().isoformat()
    with open(out_dir / f"second_screen_{day}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["target", "check", "status", "detail"])
        for c in all_checks:
            w.writerow([c.target, c.code, c.status, c.detail])
    with open(out_dir / f"second_screen_sources_{day}.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=["target", "role", "osf_node", "file_id", "path", "date_created", "sha256"])
        w.writeheader()
        w.writerows(all_sources)
    by_target: dict[str, dict] = {}
    for c in all_checks:
        b = by_target.setdefault(c.target, {"PASS": 0, "FAIL": 0, "WARN": 0, "SKIP": 0})
        b[c.status] += 1
    summary = {"run_at": _now(), "primary_cutoff": primary_cutoff, "targets": len(by_target),
               "targets_clean": sum(1 for b in by_target.values() if b["FAIL"] == 0),
               "checks": {k: sum(b[k] for b in by_target.values()) for k in ("PASS", "FAIL", "WARN", "SKIP")},
               "by_target": by_target}
    (out_dir / f"second_screen_{day}.json").write_text(json.dumps(summary, indent=1))
    return {"summary": summary, "checks": all_checks}
