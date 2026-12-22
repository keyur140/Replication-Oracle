# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Run records: every command writes what it did, when, with what.

runs/<run_id>/
  run.json           environment, config hashes, model list (first command)
  commands.jsonl     one line per command executed in this run, up to its freeze (then it is a frozen file)
  after_freeze/      commands and verification results from after the freeze
  scores/<freeze>/   results of `score`, with its own command log
  logs/oracle.log    full log
  responses/...      raw model replies (simulate)
  probe/...          contamination probe replies
  analysis/...       cell effects, predictions, baselines
  report/...         human-readable reports
"""

from __future__ import annotations

import importlib.metadata as md
import logging
import platform
import subprocess
import sys
import uuid
from pathlib import Path

from . import AUTHOR
from .config import StudyConfig, config_summary
from .util import RUNS_DIR, ROOT, append_jsonl, read_json, sha256_file, utc_now, write_json

PACKAGES = ["numpy", "scipy", "pandas", "PyYAML", "requests", "matplotlib"]


def _git_commit() -> str | None:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=ROOT, capture_output=True,
                             text=True, timeout=5)
        return out.stdout.strip() or None
    except Exception:
        return None


def environment_info() -> dict:
    pk = {}
    for p in PACKAGES:
        try:
            pk[p] = md.version(p)
        except md.PackageNotFoundError:
            pk[p] = None
    return {
        "python": sys.version,
        "platform": platform.platform(),
        "machine": platform.machine(),
        "packages": pk,
        "git_commit": _git_commit(),
    }


def new_run_id(prefix: str = "run") -> str:
    from datetime import datetime, timezone
    return f"{prefix}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}"


def is_frozen(rdir: Path) -> bool:
    """True once a real `freeze` has fingerprinted this run. From then on its files must stay as they are: whatever a
    later command records goes into after_freeze/, or the freeze would no longer verify and `score` would refuse it."""
    return any(read_json(p).get("run_id") == rdir.name for p in (ROOT / "registry").glob("freeze-*/freeze.json"))


def open_run(run_id: str | None, cfg: StudyConfig, command: str, args: dict) -> Path:
    run_id = run_id or new_run_id()
    rdir = RUNS_DIR / run_id
    rdir.mkdir(parents=True, exist_ok=True)
    (rdir / "logs").mkdir(exist_ok=True)
    meta_path = rdir / "run.json"
    commands = rdir / "after_freeze" / "commands.jsonl" if is_frozen(rdir) else rdir / "commands.jsonl"
    if not meta_path.exists():
        write_json(meta_path, {
            "run_id": run_id,
            "author": AUTHOR,
            "created_utc": utc_now(),
            "environment": environment_info(),
            "config": config_summary(cfg),
            "config_sha256": {
                "study.yaml": sha256_file(cfg.path_study),
                "models.yaml": sha256_file(cfg.path_models),
            },
        })
    else:
        meta = read_json(meta_path)
        now = {"study.yaml": sha256_file(cfg.path_study), "models.yaml": sha256_file(cfg.path_models)}
        if meta.get("config_sha256") != now:
            logging.getLogger("oracle").warning(
                "CONFIG CHANGED since this run started. Original hashes: %s, now: %s. "
                "Mixing configs inside one run breaks the pre-registration.",
                meta.get("config_sha256"), now)
            append_jsonl(commands, {"utc": utc_now(), "event": "config_changed",
                                    "before": meta.get("config_sha256"), "after": now})
    append_jsonl(commands, {"utc": utc_now(), "command": command, "args": args})
    setup_logging(rdir / "logs" / "oracle.log")
    return rdir


def setup_logging(path: Path | None = None, level=logging.INFO) -> logging.Logger:
    log = logging.getLogger("oracle")
    log.setLevel(level)
    for h in list(log.handlers):
        log.removeHandler(h)
    fmt = logging.Formatter("%(asctime)s %(levelname)s %(message)s", "%Y-%m-%dT%H:%M:%S")
    sh = logging.StreamHandler(sys.stderr)
    sh.setFormatter(fmt)
    log.addHandler(sh)
    if path:
        fh = logging.FileHandler(path, encoding="utf-8")
        fh.setFormatter(fmt)
        log.addHandler(fh)
    return log
