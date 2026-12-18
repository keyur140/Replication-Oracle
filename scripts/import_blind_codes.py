# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Copy coder 2's judgement-feature codes from a blind-check answers file into the specs.

    python scripts/import_blind_codes.py screening/blind_check_answers_YYYY-MM-DD.json [--dry-run]

Writes a `features_coder2:` block (judgement features only) into each approved target spec
that the answers cover, replacing any earlier block. Coder 1's codes are never changed.
Run `oracle.py validate` afterwards: it prints coder-2 completeness, and scoring reports
Cohen's kappa per feature (features_reliability.csv).
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
MAP = {"yes": 1, "no": 0, "0 obscure": 0, "1 known in the subfield": 1, "2 textbook-famous": 2}


def main(argv: list[str]) -> int:
    if not argv:
        print(__doc__)
        return 2
    data = json.loads(Path(argv[0]).read_text(encoding="utf-8"))
    dry = "--dry-run" in argv
    answers = data.get("answers", {})
    n = 0
    for p in sorted((ROOT / "targets/specs").glob("*.yaml")):
        txt = p.read_text(encoding="utf-8")
        tid = yaml.safe_load(txt)["id"]
        codes = {q.split(".", 1)[1]: MAP[v] for q, v in (answers.get(tid) or {}).items()
                 if q.startswith("code.") and v in MAP}
        if not codes:
            continue
        block = "features_coder2:   # PI via the blind-check page (Q15), imported from " + Path(argv[0]).name + "\n" + \
                "".join(f"  {k}: {v}\n" for k, v in sorted(codes.items()))
        txt = re.sub(r"features_coder2:.*?\n(?:  .*\n)*", "", txt)          # replace an earlier block
        i = txt.index("\nfeatures_note:") + 1 if "\nfeatures_note:" in txt else txt.index("\nevidence:") + 1
        j = txt.index("\n", i) + 1
        txt = txt[:j] + block + txt[j:]
        yaml.safe_load(txt)
        if not dry:
            p.write_text(txt, encoding="utf-8")
        n += 1
        print(f"{'would write' if dry else 'wrote'} {len(codes)} codes for {tid}")
    print(f"{n} specs {'checked' if dry else 'updated'}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
