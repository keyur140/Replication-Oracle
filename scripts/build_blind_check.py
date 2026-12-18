# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Build screening/blind_check.html: the BLIND route of KP26 dual-route screening.

A second person opens the page (it works offline and on a phone), follows the
links to the public OSF sources and types the key facts of each target:
the original counts or test statistic, which condition the original found
higher, and the date of the first results file. The first screener's values
are NOT shown. They are in the page only in encoded form, for scoring; the
check is blind as long as the person does not decode them, which the page
says plainly.

After the person presses "Score", the page shows the agreement per field,
the percent agreement and Cohen's kappa for the direction item, and offers a
JSON download of the answers to keep in screening/.

    python scripts/build_blind_check.py            # writes screening/blind_check.html
"""
from __future__ import annotations

import base64
import hashlib
import json
import random
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]

FIELDS = {
    "two_proportions": [("a_k", "{a}: number who chose the target answer"), ("a_n", "{a}: number of participants"),
                        ("b_k", "{b}: number who chose the target answer"), ("b_n", "{b}: number of participants")],
    "chi2": [("value", "chi-square value")],
    "t_independent": [("value", "t value"), ("df", "degrees of freedom")],
    "f_1": [("value", "F value"), ("df2", "error degrees of freedom")],
    "t_one_sample": [("value", "t value"), ("df", "degrees of freedom")],
    "one_proportion": [("k", "number who chose the target answer"), ("n", "number of participants")],
    "z": [("value", "z value")],
}

# Coder 2 for the four judgement features (Q15): asked on the same page, NOT scored against coder 1.
CODE_OPTIONS = {"binary": ["yes", "no"], "ordinal": ["0 obscure", "1 known in the subfield", "2 textbook-famous"]}


def coding_questions() -> list[dict]:
    scheme = yaml.safe_load((ROOT / "config/features.yaml").read_text(encoding="utf-8"))["features"]
    out = []
    for name, f in scheme.items():
        if f["kind"] != "judgement":
            continue
        out.append({"qid": f"code.{name}", "type": "choice", "code": True,
                    "options": CODE_OPTIONS[f["type"]], "label": f"Code: {f['question']}"})
    return out


def osf_file_url(node: str) -> str:
    return f"https://osf.io/{node}/files/osfstorage"


def items_for(t: dict) -> tuple[dict, dict]:
    ev = t["evidence"]
    d = t["design"]
    cids = [c["id"] for c in d["conditions"]]
    con = d["hypothesis"].get("contrast") or cids
    shown = {"id": t["id"], "arm": t["arm"], "citation": t["original"]["citation"],
             "finding_hint": "", "design": d["type"], "dv": d["dv"]["type"],
             "target_option": d["dv"].get("target_option"),
             "source": t["original"].get("source", ""),
             "materials_link": osf_file_url(ev.get("materials_node", ev["osf_project"])),
             "materials_file": ev["materials_file"],
             "stats_link": osf_file_url(ev.get("stats_node", ev["osf_project"])),
             "stats_file": ev.get("stats_file"),
             "project_link": f"https://osf.io/{ev['osf_project']}/files/osfstorage",
             "questions": []}
    key = {"id": t["id"], "answers": {}}
    for st in ev.get("stats", []):
        for f, label in FIELDS[st["kind"]]:
            qid = f"{st['id']}.{f}"
            lab = label.format(a=con[0], b=con[1] if len(con) > 1 else "")
            if st["kind"] == "two_proportions":
                val = {"a_k": st["a"][0], "a_n": st["a"][1], "b_k": st["b"][0], "b_n": st["b"][1]}[f]
            else:
                val = st[f]
            shown["questions"].append({"qid": qid, "label": f"[{st['id']}] {lab}", "type": "number"})
            key["answers"][qid] = val
    if d["type"] != "one_sample" and len(con) == 2:
        opts = list(con)
        random.Random(t["id"]).shuffle(opts)
        shown["questions"].append({"qid": "direction", "type": "choice", "options": opts + ["no difference"],
                                   "label": "In the ORIGINAL study, which condition had the higher value "
                                            "(or more people choosing the target answer)?"})
        key["answers"]["direction"] = con[0]
    else:
        side = d["hypothesis"].get("side")
        shown["questions"].append({"qid": "direction", "type": "choice", "options": ["above", "below"],
                                   "label": f"In the ORIGINAL study, was the result above or below "
                                            f"{d['hypothesis'].get('reference')}?"})
        key["answers"]["direction"] = side
    if t["arm"] == "post_cutoff":
        shown["questions"].append({"qid": "first_results", "type": "date",
                                   "label": "Earliest date a results file (real data, Stage 2, thesis) appears in "
                                            "the OSF project (yyyy-mm-dd)"})
        key["answers"]["first_results"] = str(t["replication"]["first_public_date"])
    else:
        shown["questions"].append({"qid": "first_results", "type": "choice", "options": ["no results file", "results file exists"],
                                   "label": "Does the OSF project hold any results file (real data, Stage 2, thesis)?"})
        key["answers"]["first_results"] = "no results file"
    if t.get("role", "target") == "target" and str(t.get("id", "")).startswith(("PC_", "LIVE_")):
        shown["questions"].extend(coding_questions())    # no key entry: coder 2's own codes
    return shown, key


def main() -> int:
    specs = sorted((ROOT / "targets").glob("*_proposed/*.yaml")) + sorted((ROOT / "targets/specs").glob("*.yaml"))
    shown, keys = [], []
    for p in specs:
        t = yaml.safe_load(p.read_text(encoding="utf-8"))
        if not t.get("evidence"):
            continue
        s, k = items_for(t)
        shown.append(s)
        keys.append(k)
    enc = base64.b64encode(json.dumps(keys).encode()).decode()
    tpl = (ROOT / "scripts/blind_check_template.html").read_text(encoding="utf-8")
    html = tpl.replace("__TARGETS__", json.dumps(shown, ensure_ascii=False)).replace("__KEY__", enc)
    html = html.replace("__KEYSHA__", hashlib.sha256(enc.encode()).hexdigest()[:16])
    out = ROOT / "screening/blind_check.html"
    out.parent.mkdir(exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"wrote {out} with {len(shown)} targets")
    return 0


if __name__ == "__main__":
    sys.exit(main())
