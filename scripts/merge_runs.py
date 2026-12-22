# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Put the replies that several computers collected for one run into one run folder.

    python scripts/merge_runs.py --run wave0-primary kaggle_8b/runs_out/wave0-primary kaggle_13b/runs_out/wave0-primary ...

The three local models run on Kaggle and the hosted ones elsewhere, each with its own copy of the run folder. This
copies the raw replies together. It refuses to mix folders with another run id, other settings or another version of
the code, and it refuses two different files with the same name, except that a longer file of the same replies (a
later session of the same model) replaces the shorter one. It never changes, analyses or prints an answer. Each
computer's own record (environment, commands, queue state) is kept in runs/<run>/machines/.
"""
from __future__ import annotations

import argparse
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from oracle.util import RUNS_DIR, read_json, sha256_file, write_json  # noqa: E402

DATA = ("responses/**/*.jsonl", "probe/*.jsonl", "drift/*.json")


def merge(run: str, sources: list[Path], runs_dir: Path = RUNS_DIR) -> dict:
    out = runs_dir / run
    metas = [read_json(s / "run.json") for s in sources] + ([read_json(out / "run.json")] if (out / "run.json").exists() else [])
    for key, of in (("run id", lambda m: m["run_id"]), ("settings", lambda m: m["config_sha256"]),
                    ("code version", lambda m: m["environment"].get("git_commit"))):
        if len({json.dumps(of(m), sort_keys=True) for m in metas}) > 1:
            raise SystemExit(f"these folders do not belong together: different {key}")
    if metas[0]["run_id"] != run:
        raise SystemExit(f"these folders belong to run {metas[0]['run_id']}, not {run}")
    n = {"copied": 0, "already there": 0, "longer file kept": 0}
    for s in sources:
        for f in sorted(p for pat in DATA for p in s.glob(pat)):
            to = out / f.relative_to(s)
            if to.exists():
                a, b = to.read_bytes(), f.read_bytes()
                if a.startswith(b):
                    n["already there"] += 1
                    continue
                if not b.startswith(a):
                    raise SystemExit(f"two different files for {f.relative_to(s)}: nothing more was copied")
                n["longer file kept"] += 1
            else:
                n["copied"] += 1
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(f, to)
        name = "+".join(sorted({p.parent.name for p in s.glob("responses/*/*/*.jsonl")})) or s.name
        keep = out / "machines" / f"{name}__{sha256_file(s / 'run.json')[:8]}"
        keep.mkdir(parents=True, exist_ok=True)
        for f in [s / "run.json", s / "commands.jsonl", *s.glob("queue_*.json")]:
            if f.exists():
                shutil.copyfile(f, keep / f.name)
        if not (out / "run.json").exists():
            shutil.copyfile(s / "run.json", out / "run.json")
    write_json(out / "machines" / "merged_from.json", {"folders": sorted(p.name for p in (out / "machines").iterdir() if p.is_dir())})
    return n


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("folders", nargs="+", type=Path)
    a = ap.parse_args()
    print(json.dumps(merge(a.run, a.folders), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
