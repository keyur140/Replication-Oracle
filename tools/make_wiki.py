# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Copy the documents that the GitHub wiki shows from docs/ into wiki/.

The repository copy is the reference. The wiki copy differs in two ways only: pictures point to their
raw GitHub address (a wiki page cannot use a relative path), and a footer names the source file.

    python tools/make_wiki.py            write the pages
    python tools/make_wiki.py --check    change nothing, exit 1 if a page is out of date
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/keyur140/Replication-Oracle/blob/main"
RAW = "https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs"
PAGES = {
    "INTRODUCTION": "Introduction",
    "PROJECT_BRIEF": "Project-brief",
    "MODEL_CARD": "Model-card",
    "DATA_CARD": "Data-card",
    "IMPACT": "Impact",
    "DEVIATIONS": "Deviations",
    "AMENDMENT_1": "Amendment-1",
}
FOOTER = (
    "\n---\n*This page is copied from [docs/{doc}.md]({repo}/docs/{doc}.md) in the repository; "
    "the repository copy is the reference.*\n\n"
    "KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · "
    "ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)\n"
)


def page(doc: str) -> str:
    text = (ROOT / "docs" / f"{doc}.md").read_text(encoding="utf-8")
    text = re.sub(r"\]\(img/", f"]({RAW}/img/", text)
    return text.rstrip("\n") + "\n" + FOOTER.format(doc=doc, repo=REPO)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--check", action="store_true")
    check = ap.parse_args().check
    old = 0
    for doc, name in PAGES.items():
        path, text = ROOT / "wiki" / f"{name}.md", page(doc)
        if path.exists() and path.read_text(encoding="utf-8") == text:
            continue
        old += 1
        print(("out of date: " if check else "written: ") + str(path.relative_to(ROOT)))
        if not check:
            path.write_text(text, encoding="utf-8")
    if not old:
        print("all wiki copies match docs/")
    return 1 if check and old else 0


if __name__ == "__main__":
    sys.exit(main())
