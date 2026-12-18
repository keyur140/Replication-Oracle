# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Import the PI's answers from screening/disguise_review.html.

Every disguise marked "approve" becomes status APPROVED with the reviewer's
name and the date the answers were saved. Every "change" request is written to
screening/disguise_change_requests_<date>.md, and its disguise stays DRAFT.
Only the three status lines of each disguise file change; nothing else.

    python scripts/import_disguise_review.py disguise_review_answers.json [--dry-run]
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from oracle import AUTHOR  # noqa: E402

DDIR = ROOT / "targets" / "disguises"


def approve(path: Path, who: str, day: str) -> str:
    s = path.read_text(encoding="utf-8")
    new = re.sub(r"^status: \w+$", "status: APPROVED", s, count=1, flags=re.M)
    new = re.sub(r"^approved_by: .*$", f"approved_by: {json.dumps(who)}", new, count=1, flags=re.M)
    new = re.sub(r"^approved_on: .*$", f"approved_on: '{day}'", new, count=1, flags=re.M)
    return new


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("answers")
    ap.add_argument("--reviewer", default=AUTHOR["name"], help="name recorded as approved_by (default: the PI)")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args(argv)
    data = json.loads(Path(a.answers).read_text(encoding="utf-8"))
    if data.get("page") != "disguise_review":
        raise SystemExit("not an answers file from screening/disguise_review.html")
    day = str(data.get("saved") or "")[:10]
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
        raise SystemExit("the answers file has no valid 'saved' date")
    approved, changes, unknown = [], [], []
    for tid, x in sorted((data.get("answers") or {}).items()):
        f = DDIR / f"{tid}.yaml"
        if not f.exists():
            unknown.append(tid)
            continue
        if x.get("decision") == "approve":
            approved.append(tid)
            if not a.dry_run:
                f.write_text(approve(f, a.reviewer, day), encoding="utf-8")
        elif x.get("decision") == "change":
            changes.append((tid, str(x.get("comment") or "").strip()))
    if changes and not a.dry_run:
        out = ROOT / "screening" / f"disguise_change_requests_{day}.md"
        lines = [f"# Disguise change requests ({day})", "", f"From the review by {a.reviewer}.", ""]
        lines += [f"- **{tid}**: {c or '(no comment)'}" for tid, c in changes]
        out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"approved: {len(approved)}; change requested: {len(changes)}; unknown ids: {unknown or 'none'}"
          + (" (dry run, nothing written)" if a.dry_run else ""))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
