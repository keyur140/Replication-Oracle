# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Register the locked plan (step 1, D29) on OSF with the "OSF Preregistration" template.

usage: python tools/osf_register_plan.py registry/PLAN-<utc> --files <folder> [--pdfs <folder>] [--submit]

Steps (modelled on the author's EARLY-ACT KP26 tools/osf_register_issue.py):
  1. refuse if the plan changed since the lock (`plan_changes`) or the filled form still has a placeholder;
  2. make a draft registration (no project; OSF no longer creates projects through the API);
  3. fill every form field from PREREGISTRATION_FILLED.md, with < > & removed (OSF rejects them);
  4. set title, description, tags, CC BY 4.0 and subjects;
  5. upload every file of the package (`--files`, the project's real files, not only a zip), the plan lock folder
     and the PDFs, each checked by SHA-256 against what OSF reports;
  6. check that every answer is stored word for word;
  7. with --submit only: submit as public at once. OSF emails the author an approval link; without a click it
     approves itself after 48 hours.
Writes <plan>/osf_registration.json (outside the plan's manifest). The token is read from OSF_TOKEN, never printed.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import osf_upload  # noqa: E402
from oracle.registry import plan_changes  # noqa: E402

API = "https://api.osf.io/v2"
SCHEMA = "697b72f611a8e98484c6139b"          # OSF Preregistration (version 4)
CC_BY = "563c1cf88c5e4a3877f9e96a"           # CC-By Attribution 4.0 International
SUBJECTS = ["584240da54be81056cecac48",      # Social and Behavioral Sciences
            "584240da54be81056cecac68",      # > Psychology
            "584240da54be81056cecaab6",      # > > Social Psychology
            "584240da54be81056cecab7e",      # > > Cognitive Psychology
            "584240da54be81056cecab4e"]      # > > Quantitative Psychology
TITLE = ("The Replication Oracle: Prospective silicon-sample forecasts of replication outcomes in psychology "
         "(Wave 0, step 1: plan)")
TAGS = ["Replication Oracle", "KP26", "replication", "silicon samples", "large language models", "forecasting",
        "metascience", "open science", "preregistration"]

# form field -> heading(s) in docs/PREREGISTRATION_OSF.md (in order)
FIELDS = {
    "344-2": ["Hypotheses"], "344-14": ["Existing data", "Explanation of existing data"],
    "344-38": ["Blinding"], "344-40": ["Study design"], "344-44": ["Randomization"],
    "344-47": ["Data collection procedures"], "344-51": ["Sample size"], "344-53": ["Sample size rationale"],
    "344-55": ["Stopping rule"], "344-58": ["Manipulated variables"], "344-62": ["Measured variables"],
    "344-66": ["Indices"], "344-71": ["Statistical models"], "344-75": ["Transformations"],
    "344-77": ["Inference criteria"], "344-79": ["Data exclusion"], "344-81": ["Missing data"],
    "344-83": ["Exploratory analysis"], "344-86": ["Description", "Authors", "Study type", "Other"],
}
SELECT = {
    "344-4": "Data exists but the authors have not observed it yet",
    "344-17": ["Simulation study", "Other"],
    "344-27": ["No causal relationship inferred"],
    "344-32": ["No blinding is involved"],
}


def call(method: str, url: str, body: dict | None = None) -> dict:
    tok = os.environ.get("OSF_TOKEN") or sys.exit("OSF_TOKEN is not set.")
    rq = urllib.request.Request(url, data=json.dumps(body).encode() if body else None, method=method,
                                headers={"Authorization": f"Bearer {tok}", "Content-Type": "application/vnd.api+json"})
    try:
        with urllib.request.urlopen(rq, timeout=300) as r:
            b = r.read()
            return json.loads(b) if b else {}
    except urllib.error.HTTPError as e:
        sys.exit(f"OSF {method} {url.split('?')[0]} failed ({e.code}): {e.read().decode('utf-8', 'ignore')[:500]}")


def clean(t: str) -> str:
    """OSF form fields reject < > &: write them in words."""
    t = re.sub(r"\s<=\s", " at most ", t)
    t = re.sub(r"\s>=\s", " at least ", t)
    t = re.sub(r"\s<\s", " below ", t)
    t = re.sub(r"\s>\s", " above ", t)
    t = t.replace("&", "and").replace("<", "").replace(">", "")
    return t.replace("**", "").strip()


def sections(md: str) -> dict[str, str]:
    body = md.split("\n---\n", 1)[1]
    out, cur = {}, None
    for line in body.splitlines():
        m = re.fullmatch(r"\*\*(.+?)\*\*", line.strip())
        if m:
            cur = m.group(1)
            out[cur] = []
        elif line.startswith("## "):
            cur = line[3:].strip()
            out[cur] = []
        elif cur:
            out[cur].append(line)
    return {k: "\n".join(v).strip() for k, v in out.items()}


def option_texts() -> dict[str, list[str]]:
    d = call("GET", f"{API}/schemas/registrations/{SCHEMA}/schema_blocks/?page%5Bsize%5D=200")["data"]
    opts, key = {}, None
    for b in d:
        a = b["attributes"]
        if a["block_type"].endswith("select-input"):
            key = a["registration_response_key"]
            opts[key] = []
        elif a["block_type"] == "select-input-option" and key:
            opts[key].append(a["display_text"])
    return opts


def answers(filled: Path) -> dict:
    sec = sections(filled.read_text(encoding="utf-8"))
    out = {}
    for k, heads in FIELDS.items():
        parts = []
        for h in heads:
            if h not in sec:
                sys.exit(f"heading '{h}' not found in {filled}")
            parts.append((f"{h}: " if len(heads) > 1 else "") + sec[h])
        out[k] = clean("\n\n".join(parts))
    opts = option_texts()
    for k, want in SELECT.items():
        pick = [o for o in opts[k] if any(o.startswith(w) for w in ([want] if isinstance(want, str) else want))]
        if not pick:
            sys.exit(f"option for {k} not found")
        out[k] = pick[0] if isinstance(want, str) else pick
    for k, v in out.items():
        if isinstance(v, str) and any(c in v for c in "<>&"):
            sys.exit(f"field {k} still holds < > or &")
    return out


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--files", required=True, help="folder holding the package's files (unzipped release)")
    ap.add_argument("--pdfs", help="folder of PDFs to upload under pdf/")
    ap.add_argument("--submit", action="store_true")
    ap.add_argument("--draft", help="reuse an existing draft id instead of making a new one")
    a = ap.parse_args()
    plan = Path(a.plan).resolve()
    ch = plan_changes(plan)
    if ch:
        sys.exit("REFUSED: plan changed since it was locked: " + "; ".join(ch[:10]))
    filled = plan / "PREREGISTRATION_FILLED.md"
    meta = json.loads((plan / "plan.json").read_text(encoding="utf-8"))
    if meta.get("dry_run"):
        sys.exit("REFUSED: this is a practice (dry-run) plan lock")
    ans = answers(filled)
    desc = clean(sections(filled.read_text(encoding="utf-8"))["Description"])[:1000]
    if a.draft:
        draft = a.draft
        node = call("GET", f"{API}/draft_registrations/{draft}/")["data"]["relationships"]["branched_from"]["data"]["id"]
    else:
        d = call("POST", f"{API}/draft_registrations/", {"data": {"type": "draft_registrations", "relationships": {
            "registration_schema": {"data": {"type": "registration-schemas", "id": SCHEMA}}}}})["data"]
        draft, node = d["id"], d["relationships"]["branched_from"]["data"]["id"]
    print(f"draft {draft} (files in draft node {node})")
    call("PATCH", f"{API}/draft_registrations/{draft}/", {"data": {"id": draft, "type": "draft_registrations",
        "attributes": {"title": TITLE, "description": desc, "category": "project", "tags": TAGS,
                       "node_license": {"year": meta["utc"][:4], "copyright_holders": ["KEYUR SHAILESHKUMAR PATEL"]},
                       "registration_responses": ans},
        "relationships": {"license": {"data": {"type": "licenses", "id": CC_BY}}}}})
    call("PUT", f"{API}/draft_registrations/{draft}/relationships/subjects/",
         {"data": [{"type": "subjects", "id": i} for i in SUBJECTS]})
    got = {x["id"] for x in call("GET", f"{API}/draft_registrations/{draft}/subjects/?page%5Bsize%5D=50")["data"]}
    if got != set(SUBJECTS):
        sys.exit(f"subjects not stored: {sorted(set(SUBJECTS) - got)}")
    n = f"draft:{node}"
    done = osf_upload.upload(n, Path(a.files), "project_files")
    done += osf_upload.upload(n, plan, plan.name)
    if a.pdfs:
        done += osf_upload.upload(n, Path(a.pdfs), "pdf")
    stored = call("GET", f"{API}/draft_registrations/{draft}/")["data"]["attributes"]["registration_responses"]
    bad = [k for k, v in ans.items() if stored.get(k) != v]
    if bad:
        sys.exit(f"answers not stored word for word: {bad}")
    print(f"{len(done)} files uploaded and checked by SHA-256; {len(ans)} answers stored word for word")
    out = {"plan": plan.name, "plan_root_hash": meta["root_hash_sha256"], "draft": draft, "draft_node": node,
           "n_files": len(done), "files": done, "skipped_empty_placeholders": osf_upload.SKIPPED_EMPTY}
    if a.submit:
        r = call("POST", f"{API}/registrations/", {"data": {"type": "registrations", "attributes": {
            "draft_registration": draft, "registration_choice": "immediate"}}})["data"]
        out.update(registration=r["id"], url=f"https://osf.io/{r['id']}/",
                   submitted_utc=r["attributes"].get("date_registered") or r["attributes"].get("date_created"))
        print(f"submitted: https://osf.io/{r['id']}/ (public after approval; self-approves within 48 hours)")
    (plan.parent / f"{plan.name}_osf_registration.json").write_text(json.dumps(out, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
