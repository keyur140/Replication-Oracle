# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Write SHA256SUMS.txt: one SHA-256 line for every file in the repository except itself, git internals,
caches and practice runs. CI checks it with `sha256sum -c SHA256SUMS.txt`.

    python tools/make_sha256sums.py
"""
import hashlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKIP_DIRS = {".git", "__pycache__", ".pytest_cache"}
SKIP_PREFIX = ("runs/demo", "runs/validation", "registry/DRYRUN-", "screening/cache")
SKIP_FILES = {"SHA256SUMS.txt", ".env", "readiness.json", "readiness.md"}


def main() -> None:
    lines = []
    for p in sorted(ROOT.rglob("*")):
        rel = p.relative_to(ROOT).as_posix()
        if not p.is_file() or set(p.relative_to(ROOT).parts) & SKIP_DIRS or rel.startswith(SKIP_PREFIX) \
                or p.name in SKIP_FILES or p.suffix == ".pyc":
            continue
        lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {rel}")
    (ROOT / "SHA256SUMS.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"SHA256SUMS.txt: {len(lines)} files")


if __name__ == "__main__":
    main()
