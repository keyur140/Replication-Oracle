#!/usr/bin/env python3
# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Check that a target spec's materials are word-for-word in a source text file.

  python scripts/check_verbatim.py targets/specs/<ID>.yaml path/to/source.txt [--allow "Your answer:" ...]

The source text is the plain-text export of the replication's own materials
(for example `pdftotext -layout survey.pdf source.txt`). Every sentence of
every condition text and of the DV question must appear in the source after
whitespace and curly-quote normalisation. Wording that the pipeline adds on
purpose is passed with --allow and must be listed in the spec under
`materials_adaptations`. Exit code 1 if anything is not verbatim.
"""
import argparse
import re
import sys

import yaml


def norm(s: str) -> str:
    s = s.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    s = re.sub(r"—\s+", "—", s)   # line wrap after an em dash
    s = re.sub(r"-\s+", "-", s)             # line wrap after a hyphen
    return re.sub(r"\s+", " ", s).strip()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("spec")
    ap.add_argument("source")
    ap.add_argument("--allow", nargs="*", default=[], help="pipeline-added wording to ignore")
    a = ap.parse_args()
    t = yaml.safe_load(open(a.spec, encoding="utf-8"))
    src = norm(open(a.source, encoding="utf-8", errors="replace").read())
    parts = [(c["id"], c["text"]) for c in t["design"]["conditions"]]
    parts += [(c["id"] + ".question", c["question"]) for c in t["design"]["conditions"] if c.get("question")]
    parts.append(("dv.question", t["design"]["dv"]["question"]))
    parts += [(f"dv.items[{i}]", str(x)) for i, x in enumerate(t["design"]["dv"].get("items") or [])]
    # answer options shown to the model: per-condition options when given, else dv.options
    dv = t["design"]["dv"]
    if dv.get("type") == "choice":
        conds = t["design"]["conditions"]
        if any(c.get("options") for c in conds):
            parts += [(f"{c['id']}.options[{i}]", str(o)) for c in conds for i, o in enumerate(c.get("options") or [])]
        else:
            parts += [(f"dv.options[{i}]", str(o)) for i, o in enumerate(dv.get("options", []))]
    bad = []
    for where, text in parts:
        for line in re.split(r"\n+", text):
            line = re.sub(r"^[A-Z]: ", "", line.strip())      # answer letters added by the pipeline
            for w in a.allow:
                line = line.replace(w, " ")
            for sent in re.split(r"(?<=[.?!])\s+", norm(line)):
                if sent and sent not in src:
                    bad.append((where, sent))
    for where, sent in bad:
        print(f"NOT VERBATIM [{where}]: {sent[:140]}")
    print(f"{t['id']}: {'OK, all materials found in the source' if not bad else str(len(bad)) + ' sentence(s) not found'}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
