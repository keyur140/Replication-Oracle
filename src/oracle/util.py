# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Small shared helpers: paths, seeds, hashing, JSON I/O."""

from __future__ import annotations

import hashlib
import json
import os
import random
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable, Iterator

import yaml

ROOT = Path(__file__).resolve().parents[2]
CONFIG_DIR = ROOT / "config"
TARGETS_DIR = ROOT / "targets"
RUNS_DIR = ROOT / "runs"
REGISTRY_DIR = ROOT / "registry"
OUTCOMES_DIR = ROOT / "outcomes"


def author_lines(label: str = "Author") -> list[str]:
    """Author attribution, from the single source in oracle/__init__.py."""
    from . import AUTHOR
    return [f"{label}: {AUTHOR['name']} · ORCID {AUTHOR['orcid']}",
            "; ".join(AUTHOR["affiliations"]),
            AUTHOR["note"]]


def utc_now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_yaml(path: Path) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f)


def derive_seed(master_seed: int, *parts: Any) -> int:
    """Deterministic 31-bit seed from the master seed plus any labels.

    The same (master_seed, parts) always gives the same seed on every
    machine and Python version, because it goes through SHA-256 rather
    than Python's salted hash().
    """
    key = "|".join([str(master_seed)] + [str(p) for p in parts])
    return int(hashlib.sha256(key.encode("utf-8")).hexdigest()[:8], 16) & 0x7FFFFFFF


def rng_for(master_seed: int, *parts: Any) -> random.Random:
    return random.Random(derive_seed(master_seed, *parts))


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_json(path: Path, obj: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(obj, f, indent=2, sort_keys=True, default=str)
        f.write("\n")


def read_json(path: Path) -> Any:
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def append_jsonl(path: Path, record: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a", encoding="utf-8") as f:
        f.write(json.dumps(record, sort_keys=True, default=str) + "\n")


def read_jsonl(path: Path) -> Iterator[dict]:
    if not path.exists():
        return iter(())
    def _gen():
        with open(path, "r", encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if line:
                    yield json.loads(line)
    return _gen()


def iter_files(base: Path, patterns: Iterable[str]) -> list[Path]:
    out: set[Path] = set()
    for pat in patterns:
        out.update(p for p in base.glob(pat) if p.is_file())
    return sorted(out)


def env_api_key(name: str | None) -> str:
    if not name:
        return "none"
    return os.environ.get(name, "")
