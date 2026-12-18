# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Open benchmark: anyone can forecast the same targets before outcomes arrive.

Three steps:
  export  Build a public target pack (materials + original statistics, no
          outcomes) with its own SHA-256, plus rules and a submission template.
  check   A forecaster validates their file and gets its SHA-256. They post
          ONLY the hash publicly before the deadline (commit), so nobody can
          copy their forecasts, and reveal the file later.
  score   Verify each revealed file against its committed hash and time,
          then score everyone (including the silicon forecasts and the
          baselines) on the same targets. Writes a leaderboard.

A forecast for a target is scored only if it was committed BEFORE that
target's outcome became public.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from . import stats as S
from .targets import Target
from . import AUTHOR
from .util import author_lines, read_json, sha256_file, sha256_text, utc_now, write_json

log = logging.getLogger("oracle")

PUBLIC_FIELDS = ["id", "arm", "original", "replication", "population", "design"]
HIDDEN_REPLICATION_FIELDS = {"human_forecast_prob", "human_forecast_source", "notes"}
SUBMISSION_COLUMNS = ["target_id", "p_replicate", "pred_effect_d"]


def export_pack(targets: list[Target], out_dir: Path, deadline_utc: str, freeze_meta: dict | None,
                study_cfg: dict) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    items = []
    for t in sorted(targets, key=lambda x: x.id):
        if t.role != "target":
            continue
        d = {k: t.raw.get(k) for k in PUBLIC_FIELDS}
        d["replication"] = {k: v for k, v in (d["replication"] or {}).items() if k not in HIDDEN_REPLICATION_FIELDS}
        items.append(d)
    (out_dir / "targets.json").write_text(json.dumps(items, indent=2, sort_keys=True, default=str), encoding="utf-8")
    flat = pd.DataFrame([{
        "target_id": i["id"], "arm": i["arm"], "citation": i["original"].get("citation"),
        "finding": i["original"].get("finding_summary"), "original_d": i["original"].get("effect_d"),
        "original_n": i["original"].get("n_total"), "original_p": i["original"].get("p_value"),
        "replication_project": i["replication"].get("project"),
        "replication_planned_n_per_condition": i["replication"].get("planned_n_per_condition"),
        "expected_report_date": i["replication"].get("expected_report_date"),
        "replication_url": i["replication"].get("url"),
    } for i in items])
    flat.to_csv(out_dir / "targets.csv", index=False)
    tmpl = pd.DataFrame({"target_id": flat.target_id, "p_replicate": "", "pred_effect_d": ""})
    tmpl.to_csv(out_dir / "submission_TEMPLATE.csv", index=False)
    crit = study_cfg["replication_criterion"]
    rules = f"""# Replication Forecasting Benchmark: rules

{(chr(32) * 2 + chr(10)).join(author_lines("Organiser"))}

Pack created {utc_now()}. **Submission (commit) deadline: {deadline_utc}**
Pack hash (SHA-256 of targets.json): `{sha256_file(out_dir / 'targets.json')}`
{f"Linked silicon-forecast freeze: `{freeze_meta['freeze_id']}` (root hash `{freeze_meta['root_hash_sha256']}`)" if freeze_meta else ""}

## Task
For each target in `targets.csv` (full materials in `targets.json`), forecast:
- `p_replicate`: probability, in [0, 1], that the replication succeeds. **Success = effect in the original direction and p < {crit.get('alpha', 0.05)}** (two-sided).
- `pred_effect_d` (optional): the replication effect as Cohen's d, positive = original direction.

You may use any method: language models, prediction markets, expert judgement, statistics. Describe it in one paragraph (`method.md`).

## How to submit (commit, then reveal)
1. Fill in `submission_TEMPLATE.csv` (leave a row's p_replicate empty to skip that target).
2. Run `python oracle.py benchmark-check your_file.csv --pack <this folder>`. It validates the file and prints its SHA-256.
3. **Commit:** before the deadline, publish ONLY that hash with a trusted timestamp. Use any of: an OSF registration, a public GitHub commit or issue, a Zenodo record, or `ots stamp`. Send the hash and the link to the organiser.
4. **Reveal:** after the deadline, send the CSV and method.md. The organiser checks that the file's hash matches your commitment.

## Scoring
- Brier score (primary), log loss, AUC, calibration; Spearman ρ for effect sizes.
- A forecast for a target counts only if it was committed before that target's outcome became public.
- The leaderboard compares forecasters on the targets they **all** forecast, and also reports each one on all of its own targets.
- Reference entries: silicon-sample forecasts (open-weight LLMs), the p-value + N baseline, and a constant base rate.

## Licence
Pack: CC BY 4.0. Submissions are published with the results, under the name you give.
"""
    (out_dir / "RULES.md").write_text(rules, encoding="utf-8")
    pd.DataFrame(columns=["forecaster", "sha256", "commit_utc", "commit_url", "file"]).to_csv(
        out_dir / "commitments_TEMPLATE.csv", index=False)
    manifest = {f.name: sha256_file(f) for f in sorted(out_dir.glob("*")) if f.is_file() and f.name != "pack.json"}
    write_json(out_dir / "pack.json", {"author": AUTHOR, "created_utc": utc_now(), "deadline_utc": deadline_utc,
                                       "n_targets": len(items), "files_sha256": manifest,
                                       "pack_hash": sha256_text(json.dumps(manifest, sort_keys=True)),
                                       "freeze": freeze_meta["freeze_id"] if freeze_meta else None})
    return out_dir


def check_submission(path: Path, pack_dir: Path) -> dict:
    ids = set(pd.read_csv(pack_dir / "targets.csv").target_id)
    df = pd.read_csv(path)
    errs = []
    for c in ["target_id", "p_replicate"]:
        if c not in df:
            errs.append(f"missing column {c}")
    if not errs:
        unknown = sorted(set(df.target_id) - ids)
        if unknown:
            errs.append(f"unknown target ids: {unknown[:10]}")
        if df.target_id.duplicated().any():
            errs.append("duplicate target ids")
        p = pd.to_numeric(df.p_replicate, errors="coerce")
        bad = df[p.notna() & ((p < 0) | (p > 1))]
        if len(bad):
            errs.append(f"p_replicate outside [0,1] for {list(bad.target_id)[:10]}")
    return {"file": str(path), "sha256": sha256_file(path), "n_rows": int(len(df)),
            "n_forecasts": int(pd.to_numeric(df.get("p_replicate"), errors="coerce").notna().sum()) if "p_replicate" in df else 0,
            "valid": not errs, "errors": errs}


def score_benchmark(pack_dir: Path, submissions_dir: Path, commitments_csv: Path, outcomes_csv: Path,
                    out_dir: Path, reference: pd.DataFrame | None, crit_fn, seed: int) -> pd.DataFrame:
    """crit_fn(row) -> 0/1 success under the primary rule, given an outcomes row."""
    out_dir.mkdir(parents=True, exist_ok=True)
    pack = read_json(pack_dir / "pack.json")
    deadline = pack["deadline_utc"]
    oc = pd.read_csv(outcomes_csv)
    oc["y"] = oc.apply(crit_fn, axis=1)
    oc = oc.set_index("target_id")
    commits = pd.read_csv(commitments_csv)
    entries, audit = {}, []
    for c in commits.itertuples():
        f = submissions_dir / c.file
        status = "ok"
        if not f.exists():
            status = "file missing"
        elif sha256_file(f) != c.sha256:
            status = "HASH MISMATCH: revealed file differs from commitment"
        elif str(c.commit_utc) > deadline:
            status = "committed after deadline"
        audit.append({"forecaster": c.forecaster, "status": status, "commit_utc": c.commit_utc,
                      "commit_url": c.commit_url})
        if status != "ok":
            continue
        df = pd.read_csv(f)
        df["commit_utc"] = c.commit_utc
        entries[c.forecaster] = df
    if reference is not None:
        for name, df in reference.groupby("forecaster"):
            entries[name] = df.drop(columns="forecaster")
    pd.DataFrame(audit).to_csv(out_dir / "commit_audit.csv", index=False)

    long = []
    for name, df in entries.items():
        for r in df.itertuples():
            if r.target_id not in oc.index or pd.isna(r.p_replicate):
                continue
            o = oc.loc[r.target_id]
            if str(getattr(r, "commit_utc", "")) and str(o.date_public) <= str(getattr(r, "commit_utc", ""))[:10]:
                continue  # outcome was already public when this forecast was committed
            long.append({"forecaster": name, "target_id": r.target_id, "p": float(r.p_replicate),
                         "y": int(o.y), "pred_d": getattr(r, "pred_effect_d", np.nan),
                         "rep_d": float(o.rep_effect_d)})
    L = pd.DataFrame(long)
    if L.empty:
        raise SystemExit("nothing to score yet")
    L.to_csv(out_dir / "all_forecasts_scored.csv", index=False)
    common = set.intersection(*[set(g.target_id) for _, g in L.groupby("forecaster")])
    rows = []
    for name, g in L.groupby("forecaster"):
        p, y = g.p.to_numpy(), g.y.to_numpy(float)
        gc = g[g.target_id.isin(common)]
        row = {"forecaster": name, "n_own": len(g), "brier_own": S.brier(p, y),
               "log_loss_own": S.log_loss(p, y), "auc_own": S.auc(p, y),
               "n_common": len(gc),
               "brier_common": S.brier(gc.p.to_numpy(), gc.y.to_numpy(float)) if len(gc) else np.nan}
        pdv = pd.to_numeric(g.pred_d, errors="coerce")
        if pdv.notna().sum() >= 3:
            from scipy.stats import spearmanr
            row["effect_spearman"] = float(spearmanr(pdv[pdv.notna()], g.rep_d[pdv.notna()])[0])
        rows.append(row)
    board = pd.DataFrame(rows).sort_values(["brier_common", "brier_own"])
    board.insert(0, "rank", range(1, len(board) + 1))
    board.to_csv(out_dir / "leaderboard.csv", index=False)
    try:
        md = board.round(3).to_markdown(index=False)
    except ImportError:
        md = board.round(3).to_string(index=False)
    (out_dir / "leaderboard.md").write_text(
        f"# Replication Forecasting Benchmark: leaderboard\n\n" + "  \n".join(author_lines("Organiser")) + f"\n\n_Scored {utc_now()} on {len(common)} common targets._\n\n{md}\n",
        encoding="utf-8")
    return board
