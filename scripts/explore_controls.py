# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Exploratory REAL-MODEL run on the known-answer controls only.

What it is
    Real language models answer the known-answer controls (Many Labs 1 and 2
    effects with known human results, plus the placebo). Their effects are
    compared with the human effects, and the known-answer gate is applied.

Why only controls
    The controls' human results are already public and they are never
    targets, so running them before registration cannot leak anything about
    the targets. The protocol allows a controls-only pilot (PROTOCOL section
    12). No target is touched. Everything this script writes is labelled
    EXPLORATORY and is never part of a freeze.

What it answers
    Do real models parse cleanly, give varied answers (no collapse), get the
    direction of each human effect right, and rank the effects like
    humans do (the gate)? This is the first real-data test of the gate.

Usage
    python scripts/explore_controls.py --models gemma_open                # one model
    python scripts/explore_controls.py --models llama31_8b_local,gemma_open --n 60
    python scripts/explore_controls.py --models mock                      # dry rehearsal, no API

Writes runs/<run>/explore/: EXPLORATORY_REAL_CONTROLS.md, results.json,
controls_vs_human.png, and the usual raw replies and analysis tables.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from oracle.analyze import analyze  # noqa: E402
from oracle.config import load_config  # noqa: E402
from oracle.runlog import open_run, setup_logging  # noqa: E402
from oracle.simulate import simulate  # noqa: E402
from oracle.targets import load_targets  # noqa: E402
from oracle.util import TARGETS_DIR, author_lines, utc_now, write_json  # noqa: E402


def control_set(include_proposed: bool = True):
    dirs = [TARGETS_DIR / "controls"] + ([TARGETS_DIR / "controls" / "proposed"] if include_proposed else [])
    return [t for t in load_targets(dirs) if t.role != "target"]


def summarise(cfg, ctrls, rdir: Path) -> dict:
    a = rdir / "analysis" / "primary"
    cells = pd.read_csv(a / "cells.csv")
    known = {t.id: float(t.raw["known_human_effect_d"]) for t in ctrls if t.raw.get("known_human_effect_d") is not None}
    draft = {t.id: "DRAFT" in str(t.raw.get("materials_status", "")) for t in ctrls}
    gate = pd.read_csv(a / "known_answer_check.csv") if (a / "known_answer_check.csv").exists() else pd.DataFrame()
    ctab = pd.read_csv(a / "controls.csv") if (a / "controls.csv").exists() else pd.DataFrame()
    per_model = []
    for m, g in cells[cells.target_id.isin(known)].groupby("model_id"):
        n_rec, n_val = int(g.n_records.sum()), int(g.n_valid.sum())
        collapsed = int((g.excluded.fillna("") == "answer_collapse").sum()) if "excluded" in g else 0
        cg = ctab[ctab.model_id == m] if len(ctab) else pd.DataFrame()
        rows = cg[cg.control_id.isin(known)].dropna(subset=["d_pooled"]) if len(cg) else pd.DataFrame()
        hd = np.array([known[c] for c in rows.control_id]) if len(rows) else np.array([])
        sd = rows.d_pooled.to_numpy(float) if len(rows) else np.array([])
        pos = hd > 0.2
        gr = gate[gate.model_id == m].iloc[0].to_dict() if len(gate) and (gate.model_id == m).any() else {}
        per_model.append({
            "model_id": m, "calls": n_rec, "parse_rate": n_val / n_rec if n_rec else None,
            "cells_collapsed": collapsed, "cells": int(len(g)), "controls_with_effect": int(len(rows)),
            "direction_right_on_held_effects": f"{int(np.sum(sd[pos] > 0))}/{int(pos.sum())}" if len(rows) else None,
            "spearman_vs_human": gr.get("spearman_rho"), "gate_p_one_sided": gr.get("p_one_sided"),
            "gate_passed": gr.get("passed"), "gate_note": gr.get("note", ""),
            "mae_vs_human_d": float(np.mean(np.abs(sd - hd))) if len(rows) else None,
            "pearson_vs_human": float(st.pearsonr(sd, hd)[0]) if len(rows) >= 3 else None,
        })
    per_control = []
    if len(ctab):
        for r in ctab[ctab.control_id.isin(known)].itertuples():
            per_control.append({"model_id": r.model_id, "control_id": r.control_id, "human_d": known[r.control_id],
                                "silicon_d": None if pd.isna(r.d_pooled) else float(r.d_pooled),
                                "materials": "DRAFT" if draft.get(r.control_id) else "final"})
    return {"per_model": per_model, "per_control": per_control}


def figure(per_control: list[dict], out: Path) -> str | None:
    if not per_control:
        return None
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    df = pd.DataFrame(per_control).dropna(subset=["silicon_d"])
    fig, ax = plt.subplots(figsize=(7.5, 5.5), dpi=150)
    lim = [min(-0.5, df.silicon_d.min() - 0.2), max(2.6, df.silicon_d.max() + 0.2)]
    ax.plot(lim, lim, color="#999", lw=1, ls="--", label="silicon = human")
    for m, g in df.groupby("model_id"):
        ax.scatter(g.human_d, g.silicon_d, s=36, label=m, alpha=0.85)
    for r in df.drop_duplicates("control_id").itertuples():
        ax.annotate(r.control_id.replace("CTRL_POS_", "").replace("CTRL_NEG_", ""), (r.human_d, lim[0] + 0.05),
                    rotation=90, fontsize=6, color="#666", ha="center", va="bottom")
    ax.set_xlabel("Human effect, Many Labs 1 and 2 (d)")
    ax.set_ylabel("Silicon effect (pooled d)")
    ax.set_title("EXPLORATORY: real models on the known-answer controls")
    ax.set_xlim(lim); ax.set_ylim(lim); ax.legend(fontsize=8, frameon=False)
    fig.tight_layout()
    fig.savefig(out)
    plt.close(fig)
    return out.name


def write_md(res: dict, out: Path, args) -> None:
    pm = pd.DataFrame(res["per_model"])
    pc = pd.DataFrame(res["per_control"])
    lines = ["# EXPLORATORY real-model run on the known-answer controls", "",
             *[f"{x}" for x in author_lines()], "",
             f"Run `{res['run_id']}` · {res['utc']} · {args.n} simulated participants per cell · models: {', '.join(res['models'])}", "",
             "> **Exploratory, not confirmatory.** Controls only (public human results, never targets). Nothing here is part",
             "> of a freeze or a registered test. Controls marked DRAFT use draft wording, not the verbatim Many Labs 1",
             "> materials, so their effects are indicative only.", "",
             "## Per model", "", pm.to_markdown(index=False, floatfmt=".3f") if len(pm) else "(no results)", "",
             "## Per control (silicon vs human d)", "",
             pc.pivot_table(index=["control_id", "human_d", "materials"], columns="model_id", values="silicon_d").reset_index()
               .sort_values("human_d", ascending=False).to_markdown(index=False, floatfmt=".2f") if len(pc) else "(no results)", ""]
    if res.get("figure"):
        lines += [f"![silicon vs human]({res['figure']})", ""]
    lines += ["## How to read this", "",
              "- **parse_rate** below about 0.8 means the prompt or the model's JSON output needs attention before the real run.",
              "- **gate_passed** applies the registered rule (Spearman > 0, one-sided p < .05, at least 10 controls).",
              "- **direction_right_on_held_effects** counts controls with a human d above 0.2 where the model's effect has the same sign.",
              "- A model that fails here is not excluded from anything: this run only tells us what to expect."]
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", required=True, help="comma-separated model ids from config/models.yaml")
    ap.add_argument("--n", type=int, default=60, help="simulated participants per cell (target x model x prompt style)")
    ap.add_argument("--run", default=None)
    ap.add_argument("--no-proposed", action="store_true", help="only the controls already in targets/controls/")
    args = ap.parse_args()
    setup_logging()
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    cfg = load_config(only_models=models)
    ctrls = control_set(not args.no_proposed)
    run_id = args.run or f"explore-controls-{utc_now()[:10]}"
    rdir = open_run(run_id, cfg, "explore-controls", {"models": models, "n": args.n, "exploratory": True})
    simulate(cfg, ctrls, rdir, limit_per_cell=args.n)
    analyze(cfg, ctrls, rdir)
    res = {"utc": utc_now(), "run_id": run_id, "models": models, "n_per_cell": args.n, "exploratory": True,
           "controls": [t.id for t in ctrls], **summarise(cfg, ctrls, rdir)}
    ex = rdir / "explore"
    ex.mkdir(exist_ok=True)
    res["figure"] = figure(res["per_control"], ex / "controls_vs_human.png")
    write_json(ex / "results.json", res)
    write_md(res, ex / "EXPLORATORY_REAL_CONTROLS.md", args)
    print(json.dumps(res["per_model"], indent=1, default=str))
    print(f"\nReport: {ex / 'EXPLORATORY_REAL_CONTROLS.md'}")


if __name__ == "__main__":
    main()
