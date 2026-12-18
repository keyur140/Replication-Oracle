# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Readable reports (Markdown + HTML, with figures when matplotlib is installed)."""

from __future__ import annotations

import html
import json
import logging
from pathlib import Path

import numpy as np
import pandas as pd

from .util import author_lines, read_json, utc_now

log = logging.getLogger("oracle")

CSS = """body{font-family:system-ui,-apple-system,Segoe UI,sans-serif;max-width:1100px;margin:24px auto;padding:0 16px;color:#1c1c1c;background:#fff}
h1{font-size:1.6em}h2{margin-top:1.6em;border-bottom:1px solid #ddd;padding-bottom:4px}
table{border-collapse:collapse;font-size:.85em;margin:8px 0;display:block;overflow-x:auto}
th,td{border:1px solid #ddd;padding:4px 8px;text-align:right}th{background:#f4f4f4}
td:first-child,th:first-child{text-align:left}.warn{background:#fff4e5;border-left:4px solid #e8a33d;padding:8px 12px}
code{background:#f4f4f4;padding:1px 4px}img{max-width:100%}"""


def _fmt(df: pd.DataFrame) -> pd.DataFrame:
    return df.round(3)


def _fig(path: Path, kind: str, df: pd.DataFrame, **kw) -> str | None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError:
        return None
    fig, ax = plt.subplots(figsize=(6, 4), dpi=120)
    if kind == "hist":
        ax.hist(df["p_replicate"].dropna(), bins=np.linspace(0, 1, 21), color="#3b6ea5", edgecolor="white")
        ax.set_xlabel("Forecast P(replicate), silicon primary")
        ax.set_ylabel("Number of targets")
    elif kind == "scatter":
        s = df.dropna(subset=["silicon_d", "original_effect_d"])
        ax.scatter(s["original_effect_d"], s["silicon_d"], color="#3b6ea5")
        lim = [min(0, s[["original_effect_d", "silicon_d"]].min().min()) - .1,
               s[["original_effect_d", "silicon_d"]].max().max() + .1] if len(s) else [0, 1]
        ax.plot(lim, lim, ls="--", color="#999")
        ax.set_xlabel("Original reported effect (d)")
        ax.set_ylabel("Silicon pooled effect (d)")
    elif kind == "calibration":
        y, p = kw["y"], kw["p"]
        bins = np.linspace(0, 1, 6)
        idx = np.clip(np.digitize(p, bins) - 1, 0, 4)
        xs = [p[idx == i].mean() for i in range(5) if (idx == i).any()]
        ys = [y[idx == i].mean() for i in range(5) if (idx == i).any()]
        ax.plot([0, 1], [0, 1], ls="--", color="#999")
        ax.plot(xs, ys, marker="o", color="#3b6ea5")
        ax.set_xlabel("Forecast probability")
        ax.set_ylabel("Observed replication rate")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)
    return path.name


def _write(out: Path, title: str, sections: list[tuple[str, str, str]]) -> None:
    """sections: (heading, markdown_body, html_body)"""
    al = author_lines()
    md = [f"# {title}\n", "  \n".join(al) + "\n", f"_Generated {utc_now()}_\n"]
    hb = [f"<h1>{html.escape(title)}</h1><p>{'<br>'.join(html.escape(x) for x in al)}</p>"
          f"<p><em>Generated {utc_now()}</em></p>"]
    for h, mdb, hbody in sections:
        md.append(f"\n## {h}\n\n{mdb}\n")
        hb.append(f"<h2>{html.escape(h)}</h2>{hbody}")
    (out / "report.md").write_text("\n".join(md), encoding="utf-8")
    (out / "report.html").write_text(
        f"<!doctype html><html><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>"
        f"<title>{html.escape(title)}</title><style>{CSS}</style></head><body>{''.join(hb)}</body></html>",
        encoding="utf-8")


def _table(df: pd.DataFrame) -> tuple[str, str]:
    d = _fmt(df)
    try:
        mdt = d.to_markdown(index=False)
    except ImportError:
        mdt = "```\n" + d.to_string(index=False) + "\n```"
    return mdt, d.to_html(index=False, na_rep="")


def forecast_report(rdir: Path, tag: str = "") -> Path:
    a = rdir / "analysis" / (tag or "primary")
    out = rdir / "report" / f"forecasts_{tag or 'primary'}"
    out.mkdir(parents=True, exist_ok=True)
    preds = pd.read_csv(a / "predictions.csv")
    cells = pd.read_csv(a / "cells.csv")
    controls = pd.read_csv(a / "controls.csv") if (a / "controls.csv").exists() else pd.DataFrame()
    mq = pd.read_csv(a / "model_quality.csv")
    shrink = read_json(a / "shrinkage.json")
    run = read_json(rdir / "run.json")
    secs = []
    dry = any(m["backend"] == "mock" for m in run["config"]["models"])
    if dry:
        w = "DRY RUN: these numbers come from the fake mock backend and mean nothing scientifically."
        secs.append(("Warning", f"> **{w}**", f"<p class='warn'><b>{w}</b></p>"))
    info = (f"Run `{run['run_id']}`, created {run['created_utc']}. Master seed {run['config']['master_seed']}. "
            f"Models: {', '.join(m['id'] for m in run['config']['models'])}. "
            f"Prompt styles: {', '.join(run['config']['prompt_styles'])}. "
            f"Cells analysed: {len(cells)} ({int((cells.excluded.fillna('') != '').sum())} excluded by pre-registered rules). "
            f"Calibrated shrinkage factor: {shrink['factor']:.3f} from {shrink['n_controls']} controls.")
    secs.append(("Run summary", info, f"<p>{html.escape(info)}</p>"))
    cols = [c for c in ["target_id", "arm", "role", "n_cells", "original_effect_d", "silicon_d", "silicon_tau2",
                        "p_replicate", "p_replicate_calibrated", "baseline_pN_p_replicate",
                        "baseline_human_forecast", "discrepancy_z", "probe_share_claims_outcome",
                        "expected_report_date"] if c in preds]
    m, h = _table(preds[cols].sort_values("p_replicate", na_position="last"))
    secs.append(("Forecasts", m, h))
    imgs = []
    for kind, fname in [("hist", "fig_forecast_hist.png"), ("scatter", "fig_silicon_vs_original.png")]:
        f = _fig(out / fname, kind, preds)
        if f:
            imgs.append(f)
    if imgs:
        secs.append(("Figures", "\n".join(f"![{i}]({i})" for i in imgs),
                     "".join(f"<img src='{i}' alt='{i}'>" for i in imgs)))
    if not controls.empty:
        m, h = _table(controls)
        secs.append(("Positive and negative controls (per model)", m, h))
    if (a / "known_answer_check.csv").exists() and (a / "known_answer_check.csv").stat().st_size > 1:
        try:
            m, h = _table(pd.read_csv(a / "known_answer_check.csv"))
            secs.append(("Known-answer gate: do control effects rank like the known human effects?", m, h))
        except pd.errors.EmptyDataError:
            pass
    ver = rdir / "verification" / f"verify_{tag or 'primary'}.json"
    if ver.exists():
        v = read_json(ver)
        vt = pd.DataFrame(v["checks"])
        m, h = _table(vt)
        secs.insert(1, (f"Triple verification: {'ALL PASSED' if v['all_passed'] else str(v['n_failed']) + ' FAILED'}", m, h))
    m, h = _table(mq)
    secs.append(("Model and prompt quality", m, h))
    m, h = _table(cells[[c for c in ["target_id", "model_id", "style", "n_valid", "parse_fail_rate", "d", "se", "p", "excluded"] if c in cells]])
    secs.append(("All cells (target x model x prompt)", m, h))
    _write(out, "Replication Oracle: forecast report", secs)
    log.info("report: %s", out / "report.html")
    return out


def score_report(score_dir: Path) -> Path:
    res = read_json(score_dir / "scores.json")
    metrics = pd.read_csv(score_dir / "metrics.csv")
    boots = pd.read_csv(score_dir / "bootstrap_comparisons.csv") if (score_dir / "bootstrap_comparisons.csv").stat().st_size > 1 else pd.DataFrame()
    per = pd.read_csv(score_dir / "per_target.csv")
    secs = []
    v = res["verification"]
    ver = (f"Freeze `{res['freeze']}`; root hash `{res['root_hash']}`; verification: "
           f"{'PASSED' if v['verified'] else 'FAILED'} ({v['files_ok']} files checked). Targets scored: {res['n_scored']}.")
    secs.append(("Integrity", ver, f"<p>{html.escape(ver)}</p>"))
    if res.get("analysis_status"):
        sr = res.get("stopping_rule", {})
        st_txt = (f"Status: {res['analysis_status']}. Rule: {sr.get('rule', '')}. Targets counted so far: "
                  f"{sr.get('n_counted_so_far')}; stop date: {sr.get('stop_date') or 'not reached'}; "
                  f"in the main test: {sr.get('n_main_test')}; counted after the stop (labelled update): {sr.get('n_after_stop')}.")
        if sr.get("note"):
            st_txt += " " + sr["note"]
        secs.insert(0, ("Analysis status (rolling locked waves, PROTOCOL 5.5)", st_txt, f"<p><b>{html.escape(st_txt)}</b></p>"))
        if res.get("waves"):
            m, h = _table(pd.DataFrame(res["waves"]))
            secs.append(("Waves scored together", m, h))
        if res.get("between_wave_changes"):
            m, h = _table(pd.DataFrame(res["between_wave_changes"]))
            secs.append(("Files changed between waves (each must be a logged deviation)", m, h))
    if (score_dir / "verification_scores.json").exists():
        vs = read_json(score_dir / "verification_scores.json")
        m, h = _table(pd.DataFrame(vs["checks"]))
        secs.append((f"Independent recomputation of scores: {'ALL PASSED' if vs['all_passed'] else 'FAILED'}", m, h))
    m, h = _table(metrics)
    secs.append(("Forecast accuracy (lower Brier / log loss is better)", m, h))
    if not boots.empty:
        m, h = _table(boots)
        secs.append(("Silicon vs baselines (paired bootstrap; negative diff = silicon better)", m, h))
    j = json.dumps(res.get("H1_incremental_validity", {}), indent=2)
    secs.append(("Does silicon add information beyond p-value and N? (incremental validity)", f"```json\n{j}\n```", f"<pre>{html.escape(j)}</pre>"))
    j = json.dumps(res["effect_size_accuracy"], indent=2)
    secs.append(("Effect size accuracy (H2)", f"```json\n{j}\n```", f"<pre>{html.escape(j)}</pre>"))
    j = json.dumps(res["H3_disagreement"], indent=2)
    secs.append(("Silicon-original disagreement as a warning sign (H3)", f"```json\n{j}\n```", f"<pre>{html.escape(j)}</pre>"))
    if (score_dir / "spec_curve_cells.csv").exists():
        m, h = _table(pd.read_csv(score_dir / "spec_curve_cells.csv"))
        secs.append(("Robustness: every model x prompt scored alone", m, h))
    for fname, title in [("features_gap.csv", "Why silicon fails: features vs silicon-human gap (Holm-corrected)"),
                         ("features_error.csv", "Why silicon fails: features vs forecast error (Holm-corrected)"),
                         ("features_reliability.csv", "Coder reliability for judgement features")]:
        fp = score_dir / fname
        if fp.exists() and fp.stat().st_size > 1:
            try:
                m, h = _table(pd.read_csv(fp))
                secs.append((title, m, h))
            except pd.errors.EmptyDataError:
                pass
    if (score_dir / "secondary_forecast_sets.csv").exists():
        m, h = _table(pd.read_csv(score_dir / "secondary_forecast_sets.csv"))
        secs.append(("Secondary forecast sets (t07 = temperature 0.7; disg = disguised materials)", m, h))
    if (score_dir / "memorisation_signature.csv").exists():
        m, h = _table(pd.read_csv(score_dir / "memorisation_signature.csv"))
        secs.append(("Memorisation signature: error vs replication, original vs disguised materials, per model", m, h))
    if (score_dir / "leave_one_model_out.csv").exists():
        m, h = _table(pd.read_csv(score_dir / "leave_one_model_out.csv"))
        secs.append(("Robustness: leave one model out", m, h))
    if "p_replicate" in per and "direction_and_p05" in per:
        s = per.dropna(subset=["p_replicate"])
        f = _fig(score_dir / "fig_calibration.png", "calibration", s,
                 y=s["direction_and_p05"].to_numpy(float), p=s["p_replicate"].to_numpy(float))
        if f:
            secs.append(("Calibration", f"![calibration]({f})", f"<img src='{f}' alt='calibration'>"))
    m, h = _table(per)
    secs.append(("Per-target outcomes", m, h))
    _write(score_dir, "Replication Oracle: scored results", secs)
    return score_dir
