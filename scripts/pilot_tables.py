# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Rebuild the pilot numbers of docs/AMENDMENT_1.md from the stored raw replies. Asks no model anything.

    python scripts/pilot_tables.py

Reads docs/pilot/2026-12-21/: one .jsonl.gz per host with every raw reply of Llama 3.3 70B to the ten controls
registered on 18 December 2026 (60 simulated people per control and prompt style, the same seeds on every host), and
again_<host>.json, the result of `oracle.py drift-check` (the same 120 questions asked twice on the same host).
Writes docs/pilot/pilot_hosts_2026-12-21.json. EXPLORATORY: controls only, no target study appears in these files.
"""
from __future__ import annotations

import gzip
import itertools
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from oracle.analyze import analyze  # noqa: E402
from oracle.config import load_config  # noqa: E402
from oracle.simulate import responses_path  # noqa: E402
from oracle.targets import load_targets  # noqa: E402
from oracle.util import TARGETS_DIR, write_json  # noqa: E402

RAW = ROOT / "docs" / "pilot" / "2026-12-21"
MODEL = "llama33_70b"


def read(path: Path) -> list[dict]:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def analysed(records: list[dict], models: list[str], controls: list, collapse_rule: bool = True) -> dict[str, pd.DataFrame]:
    """Run the study's own analysis on these replies in a throwaway folder. collapse_rule=False keeps the cells in
    which nearly everyone gave the same answer: only to show what that quality rule changes."""
    cfg = load_config(only_models=models)
    if not collapse_rule:
        cfg.quality["max_modal_share_all_conditions"] = None
    with tempfile.TemporaryDirectory() as td:
        rdir = Path(td)
        for (t, m, s), rows in itertools.groupby(sorted(records, key=lambda r: (r["target_id"], r["model_id"], r["style"])),
                                                 key=lambda r: (r["target_id"], r["model_id"], r["style"])):
            p = responses_path(rdir, t, m, s)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf-8")
        analyze(cfg, controls, rdir)
        a = rdir / "analysis" / "primary"
        return {k: pd.read_csv(a / f"{k}.csv") for k in ("cells", "controls", "known_answer_check")}


def order(tab: dict[str, pd.DataFrame], model: str, known: dict[str, float]) -> tuple[pd.Series, float | None, float | None]:
    """Pooled effect of every usable control, and its rank correlation with the known human effects (one-sided p)."""
    d = tab["controls"][tab["controls"].model_id == model].set_index("control_id").d_pooled.dropna()
    if len(d) < 3:
        return d, None, None
    rho, p2 = st.spearmanr(d.to_numpy(float), [known[c] for c in d.index])
    return d, float(rho), float(p2 / 2 if rho > 0 else 1 - p2 / 2)


def row(tab: dict[str, pd.DataFrame], loose: dict[str, pd.DataFrame], records: list[dict], model: str,
        known: dict[str, float]) -> dict:
    cells = tab["cells"][tab["cells"].model_id == model]
    gate = tab["known_answer_check"].set_index("model_id").loc[model]
    d, rho, p = order(tab, model, known)
    d_all, rho_all, p_all = order(loose, model, known)
    held = np.array([known[c] for c in d.index]) > 0.2
    calls = sum(r["n_attempts"] for r in records)
    out = {
        "model": model, "people": len(records), "calls": calls,
        "readable_share": float(np.mean([bool(r["valid"]) for r in records])),
        "cells": int(len(cells)), "cells_dropped": {str(k): int(v) for k, v in cells.excluded_ungated.fillna("").value_counts().items() if k},
        "usable_controls": int(len(d)), "check_passed": bool(gate.passed) if pd.notna(gate.passed) else None,
        "check_note": "" if pd.isna(gate.note) else str(gate.note),
        "spearman_on_usable": rho, "p_one_sided_on_usable": p,
        "right_direction_on_effects_above_0.2": [int(np.sum(d.to_numpy(float)[held] > 0)), int(held.sum())],
        "without_collapse_rule": {"usable_controls": int(len(d_all)), "spearman": rho_all, "p_one_sided": p_all},
        "per_control": {c: {"human_d": known[c], "silicon_d": float(d[c]) if c in d.index else None} for c in sorted(known)},
    }
    cost = [(a.get("usage") or {}).get("cost") for r in records for a in r["attempts"]]
    if any(c is not None for c in cost):
        out["cost_usd"] = float(sum(c or 0 for c in cost))
        out["prompt_tokens"] = int(sum((a.get("usage") or {}).get("prompt_tokens") or 0 for r in records for a in r["attempts"]))
    return out


def main() -> int:
    hosts = {p.name.split("__")[1][: -len(".jsonl.gz")]: read(p) for p in sorted(RAW.glob(f"{MODEL}__*.jsonl.gz"))}
    ids = {r["target_id"] for rec in hosts.values() for r in rec}
    controls = [t for t in load_targets([TARGETS_DIR / "controls"]) if t.id in ids]
    if {t.id for t in controls} != ids or any(t.role == "target" for t in controls):
        sys.exit("these files must hold replies to controls only")
    known = {t.id: float(t.raw["known_human_effect_d"]) for t in controls}

    out = {}
    for h, v in hosts.items():
        out[h] = row(analysed(v, [MODEL], controls), analysed(v, [MODEL], controls, False), v, MODEL, known)
        again = RAW / f"again_{h}.json"
        if again.exists():
            m = json.loads(again.read_text(encoding="utf-8"))["models"][0]
            out[h]["asked_again_same_host"] = {"questions": m["n_reasked"], "same_answer": m["share_identical"]}
    key = {h: {(r["target_id"], r["style"], r["index"]): r for r in v} for h, v in hosts.items()}
    same = {}
    for a, b in itertools.combinations(sorted(key), 2):
        both = [k for k in key[a] if k in key[b] and key[a][k]["valid"] and key[b][k]["valid"]]
        same[f"{a} and {b}"] = {"questions": len(both),
                                "same_prompt": float(np.mean([key[a][k]["prompt_sha256"] == key[b][k]["prompt_sha256"] for k in both])),
                                "same_answer": float(np.mean([key[a][k]["answers"] == key[b][k]["answers"] for k in both]))}
    res = {"label": "EXPLORATORY: Llama 3.3 70B on three OpenRouter hosts, the ten registered controls, same questions and seeds; "
                    "no target study", "date": "2026-12-21", "n_per_cell": 60, "controls": sorted(known),
           "hosts": out, "same_answer_between_hosts": same}
    write_json(ROOT / "docs" / "pilot" / "pilot_hosts_2026-12-21.json", res)
    print(json.dumps(res, indent=1, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
