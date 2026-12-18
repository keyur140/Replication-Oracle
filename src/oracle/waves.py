# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Rolling locked waves (decision D25; PROTOCOL section 5.5).

Targets are frozen in waves. Each wave is an ordinary `freeze`
(registry/<freeze_id>/). A wave's lock date is the later of its freeze
date and its OSF registration date, when that date has been written into
registry/<freeze_id>/OSF_REGISTERED_DATE.txt (YYYY-MM-DD, from the OSF page).

The confirmatory tests run once, on the main-test set:

  count date  the later of the target's wave lock date and the date its
              outcome became public (`date_public` in outcomes.csv)
  stop date   the count date on which `main_test_targets` targets count,
              or `main_test_end_date`, whichever is earlier
  main test   every scorable target whose count date is on or before the
              stop date (ties on the stop date are all included)

The stop date depends on dates only, never on results, so looking at the
track record before it cannot move it. Targets that count after the stop
date are scored in labelled updates and never enter the main test.
A target belongs to the first wave that froze it; a later copy is ignored
and reported. Every pipeline file (code, config, lock file) and every
earlier wave's target spec is compared across waves; each difference is
reported as a possible deviation.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd

from .util import read_json

# a change to one of these after Wave 0 is a deviation (PROTOCOL 5.5, rule 3)
PIPELINE_RE = re.compile(r"^(src/oracle/[^/]+\.py|oracle\.py|config/[^/]+\.yaml|requirements\.lock|Dockerfile)$")
SPEC_PREFIX = ("targets/specs/", "targets/disguises/")   # a target's spec and its disguise file
DEFAULTS = {"main_test_targets": 60, "main_test_end_date": "2028-12-31"}
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def today_utc() -> str:
    return datetime.now(timezone.utc).date().isoformat()


def rule(cfg_raw: dict | None) -> dict:
    """The registered stopping rule from config/study.yaml `waves:`."""
    w = dict(DEFAULTS)
    w.update(((cfg_raw or {}).get("waves") or {}))
    w["main_test_targets"] = int(w["main_test_targets"])
    w["main_test_end_date"] = str(w["main_test_end_date"])[:10]
    if w["main_test_targets"] < 1 or not DATE_RE.fullmatch(w["main_test_end_date"]):
        raise ValueError(f"waves: bad stopping rule {w}")
    return w


def lock_date(fdir: Path) -> str:
    """Later of the freeze date and the OSF registration date (if recorded)."""
    d = read_json(Path(fdir) / "freeze.json")["utc"][:10]
    osf = Path(fdir) / "OSF_REGISTERED_DATE.txt"
    if osf.exists():
        txt = osf.read_text(encoding="utf-8").strip()[:10]
        if not DATE_RE.fullmatch(txt):
            raise ValueError(f"{osf}: expected YYYY-MM-DD, found {txt!r}")
        d = max(d, txt)
    return d


def order(fdirs) -> list[Path]:
    """Waves oldest first (by freeze time)."""
    return sorted((Path(f) for f in fdirs), key=lambda f: read_json(f / "freeze.json")["utc"])


def check_series(fdirs) -> list[str]:
    """Freezes scored together must be one series: same model set, and no
    practice (dry-run) freeze mixed with real ones."""
    metas = [read_json(Path(f) / "freeze.json") for f in fdirs]
    problems = []
    sets = {m.get("model_set", "primary") for m in metas}
    if len(sets) > 1:
        problems.append(f"freezes from different model sets cannot be pooled: {sorted(sets)}")
    dry = {bool(m.get("dry_run")) for m in metas}
    if len(dry) > 1:
        problems.append("a practice (dry-run) freeze is mixed with real freezes")
    ids = [m["freeze_id"] for m in metas]
    if len(set(ids)) != len(ids):
        problems.append("the same freeze is listed twice")
    return problems


def load_predictions(fdirs, tag: str = "primary") -> tuple[pd.DataFrame, list[dict]]:
    """One forecast set from every wave, targets only. The first wave that
    froze a target wins; later copies are dropped and listed."""
    frames, dups, seen = [], [], {}
    for i, f in enumerate(order(fdirs)):
        p = f / f"predictions_{tag}.csv"
        if not p.exists():
            continue
        meta = read_json(f / "freeze.json")
        df = pd.read_csv(p)
        if "role" in df:
            df = df[df.role == "target"].copy()
        if "freeze_id" not in df:
            df.insert(0, "freeze_id", meta["freeze_id"])
        df["wave"] = i
        df["wave_lock_date"] = lock_date(f)
        df["wave_run_id"] = meta["run_id"]
        keep = []
        for tid in df.target_id:
            if tid in seen:
                dups.append({"forecast_set": tag, "target_id": tid, "kept_wave": seen[tid], "ignored_wave": i})
                keep.append(False)
            else:
                seen[tid] = i
                keep.append(True)
        frames.append(df[keep])
    if not frames:
        return pd.DataFrame(), dups
    return pd.concat(frames, ignore_index=True), dups


def _manifest(fdir: Path) -> dict[str, str]:
    out = {}
    for ln in (Path(fdir) / "MANIFEST.sha256").read_text(encoding="utf-8").splitlines():
        if ln.strip():
            h, path = ln.split("  ", 1)
            out[path.strip()] = h.strip()
    return out


def between_wave_changes(fdirs) -> list[dict]:
    """Pipeline files that differ from Wave 0, and target specs that changed
    after the wave that first froze them."""
    waves = order(fdirs)
    if len(waves) < 2:
        return []
    first = _manifest(waves[0])
    base = {p: h for p, h in first.items() if PIPELINE_RE.match(p)}
    specs = {p: (0, h) for p, h in first.items() if p.startswith(SPEC_PREFIX)}
    rows = []
    for i, f in enumerate(waves[1:], start=1):
        m = _manifest(f)
        for p, h in base.items():
            if m.get(p) != h:
                rows.append({"wave": i, "kind": "pipeline", "file": p,
                             "change": "removed" if p not in m else "changed since Wave 0"})
        for p in m:
            if PIPELINE_RE.match(p) and p not in base:
                rows.append({"wave": i, "kind": "pipeline", "file": p, "change": "added after Wave 0"})
        for p, (w0, h0) in list(specs.items()):
            if p in m and m[p] != h0:
                rows.append({"wave": i, "kind": "target spec" if p.startswith("targets/specs/") else "target disguise", "file": p,
                             "change": f"changed after wave {w0} froze it"})
        for p, h in m.items():
            if p.startswith(SPEC_PREFIX) and p not in specs:
                specs[p] = (i, h)
    return rows


def stopping(df: pd.DataFrame, scorable: pd.Series, w: dict, today: str | None = None,
             fixed_stop: str | None = None) -> tuple[pd.Series, pd.Series, dict]:
    """Apply the stopping rule. `df` needs `wave_lock_date` and `date_public`;
    `scorable` marks rows that can enter the main test (outcome after the
    freeze, silicon and p+N forecasts present). Returns count_date,
    in_main_test and a summary.

    `fixed_stop` (ISO date) replaces the rule with a stop date set elsewhere:
    the robustness model set is reported on the primary series' stop date
    (PROTOCOL 3b, D27), not on a count of its own."""
    today = today or today_utc()
    pub = df["date_public"].astype(str).str[:10]
    count = pd.Series([max(a, b) for a, b in zip(df["wave_lock_date"].astype(str), pub)], index=df.index)
    goal, end = w["main_test_targets"], w["main_test_end_date"]
    dates = sorted(count[scorable])
    if fixed_stop:
        fixed_stop = str(fixed_stop)[:10]
        reached = None
        due = today >= fixed_stop
        stop = fixed_stop if due else None
        rule_text = (f"stop date {fixed_stop} taken from the primary series (robustness set, PROTOCOL 3b, D27); "
                     "a target counts from the later of its wave lock date and its outcome date")
    else:
        reached = dates[goal - 1] if len(dates) >= goal else None
        due = (reached is not None and reached <= end) or today > end
        stop = (min(reached, end) if reached is not None else end) if due else None
        rule_text = (f"main test on the first date {goal} targets count, or on {end}, whichever is earlier "
                     "(PROTOCOL 5.5, D25); a target counts from the later of its wave lock date and its outcome date")
    in_main = (scorable & (count <= stop)) if due else pd.Series(False, index=df.index)
    status = "MAIN TEST" if due else "INTERIM"
    summary = {
        "rule": rule_text,
        "main_test_targets": goal, "main_test_end_date": end, "checked_on": today,
        "n_counted_so_far": int(scorable.sum()), "date_goal_reached": reached,
        "due": bool(due), "stop_date": stop, "status": status,
        "n_main_test": int(in_main.sum()),
        "n_after_stop": int((scorable & ~in_main).sum()) if due else 0,
    }
    if fixed_stop:
        summary["stop_date_from"] = "primary series"
    if not due:
        summary["note"] = ("INTERIM: the stopping rule is not met yet. Results are descriptive (track record); "
                           "the confirmatory tests are not computed unless asked, and then labelled interim.")
    return count, in_main, summary


def status(cfg_raw: dict | None, fdirs=(), outcomes_csv: Path | None = None, today: str | None = None,
           n_planned: int | None = None) -> dict:
    """Wave-by-wave status for `oracle.py waves` and the ledger page."""
    w = rule(cfg_raw)
    out = {"rule": w, "waves": [], "checked_on": today or today_utc()}
    fdirs = order(fdirs) if fdirs else []
    if not fdirs:
        out["waves"].append({"wave": 0, "freeze_id": None, "lock_date": None, "status": "planned, not locked",
                             "n_targets": n_planned})
        return out
    out["series_problems"] = check_series(fdirs)
    preds, dups = load_predictions(fdirs)
    for i, f in enumerate(fdirs):
        p = preds[preds.wave == i] if not preds.empty else preds
        out["waves"].append({"wave": i, "freeze_id": f.name, "lock_date": lock_date(f), "status": "locked",
                             "n_targets": int(len(p)),
                             "n_live": int((p.arm == "live").sum()) if "arm" in p else None,
                             "n_post_cutoff": int((p.arm == "post_cutoff").sum()) if "arm" in p else None})
    out["n_locked_targets"] = int(len(preds))
    out["duplicates_ignored"] = dups
    out["between_wave_changes"] = between_wave_changes(fdirs)
    if outcomes_csv is not None and Path(outcomes_csv).exists() and not preds.empty:
        oc = pd.read_csv(outcomes_csv)
        df = preds.merge(oc, on="target_id", how="inner")
        if not df.empty:
            late = (df.arm == "live") & (df.date_public.astype(str).str[:10] <= df.wave_lock_date)
            ok = ~late & df.get("p_replicate", pd.Series(1.0, index=df.index)).notna()
            if "baseline_pN_p_replicate" in df:
                ok &= df.baseline_pN_p_replicate.notna()
            _, _, s = stopping(df, ok, w, today)
            out["stopping"] = s
    return out
