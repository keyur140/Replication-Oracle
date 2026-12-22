#!/usr/bin/env python3
# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Replication Oracle command line.

Typical study flow (see README.md):
  python oracle.py validate
  python oracle.py list-remote-models
  python oracle.py check-models
  python oracle.py probe     --run RUN
  python oracle.py simulate  --run RUN
  python oracle.py simulate  --run RUN --robustness       # temperature 0.7 rerun
  python oracle.py analyze   --run RUN [--robustness]
  python oracle.py report    --run RUN
  python oracle.py freeze    --run RUN
  python oracle.py verify    registry/<freeze_id>
  ... months later, after replications report ...
  python oracle.py score     --freeze registry/<freeze_id> --outcomes outcomes/outcomes.csv

  python oracle.py demo      # whole pipeline offline with the fake mock model
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from oracle import __version__  # noqa: E402
from oracle.config import load_config  # noqa: E402
from oracle.runlog import open_run, setup_logging  # noqa: E402
from oracle.targets import eligibility_report, load_targets  # noqa: E402
from oracle.util import ROOT, RUNS_DIR, TARGETS_DIR, env_api_key  # noqa: E402

ROBUST_TAG = "t07"
DISG_TAG = "disg"   # disguised-materials secondary run (decided 2026-11-03, PI)
ALL_TAGS = ["", ROBUST_TAG, DISG_TAG]


def _targets(args, cfg=None):
    dirs = None
    if getattr(args, "targets_dir", None):
        dirs = [Path(d) for d in args.targets_dir]
    ids = args.only_targets.split(",") if getattr(args, "only_targets", None) else None
    return load_targets(dirs, ids=ids)


def _cfg(args):
    only = args.only_models.split(",") if getattr(args, "only_models", None) else None
    return load_config(only_models=only, model_set=getattr(args, "model_set", "primary"))


def cmd_readiness(args):
    from oracle.readiness import check, write
    cfg = load_config(model_set="all")      # readiness covers both registered model sets
    items = check(cfg, target_goal=args.goal)
    md, n_block = write(items, Path(args.out) if args.out else ROOT)
    for i in items:
        if i["status"] != "OK":
            print(f"[{i['status']}] {i['area']}: {i['what']}")
    print(f"\n{n_block} blocker(s). Full list: {md}")
    sys.exit(1 if n_block else 0)


def cmd_validate(args):
    setup_logging()
    cfg = _cfg(args)
    ts = _targets(args)
    print(f"Config OK. Enabled models: {[m.id for m in cfg.enabled_models()]}")
    print(f"Latest training cutoff among enabled models: {cfg.latest_cutoff()}")
    print(f"Targets loaded: {len(ts)} "
          f"({sum(t.role == 'target' for t in ts)} targets, {sum(t.role != 'target' for t in ts)} controls)")
    models_on = [m for m in cfg.enabled_models() if not m.is_mock]
    rows = eligibility_report(ts, cfg.latest_cutoff(), models_on)
    for r in rows:
        if r["eligible"]:
            flag, why = "OK ", r["reason"]
        elif r["use"] == "some":        # per-model date rule (D27): only some models of the set forecast it
            flag, why = f"{r['n_models_eligible']}/{r['n_models_in_set']} MODELS", "per-model rule (D27): " + ", ".join(r["eligible_models"])
        else:
            flag, why = "NOT ELIGIBLE", r["reason"] + ("; no model in this set may forecast it (D27)" if models_on else "")
        print(f"  [{flag}] {r['target_id']:40s} arm={r['arm']:12s} role={r['role']:17s} {why}")
    tg = [r for r in rows if r["role"] == "target"]
    if models_on and any(r["use"] != "all" for r in tg):
        print(f"Per-model date rule (D27): {sum(r['use'] != 'none' for r in tg)} of {len(tg)} targets have at least "
              f"one model of this set that may forecast them; {sum(r['use'] == 'all' for r in tg)} have all "
              f"{len(models_on)}. Per model: " + ", ".join(
                  f"{m.id} {sum(m.id in r['eligible_models'] for r in tg)}" for m in models_on))
    from oracle.features import completeness, load_scheme, validate_features
    scheme = load_scheme()
    ferr = validate_features(ts, scheme)
    for e in ferr:
        print(f"FEATURE ERROR: {e}")
    if scheme.get("features") and any(t.role == "target" for t in ts):
        print("Feature coding completeness:")
        print(completeness(ts, scheme).to_string(index=False))
    from oracle.guards import scan_target
    leaks = {t.id: h for t in ts if (h := scan_target(t, cfg.prompt_styles, cfg.master_seed))}
    print("Prompt leak scan: " + ("OK" if not leaks else f"PROBLEMS {leaks}"))
    from oracle.targets import disguised_set
    _, nodisg = disguised_set(ts)
    print(f"Disguised materials: {sum(t.role == 'target' for t in ts) - len(nodisg)} targets ready, "
          f"{len(nodisg)} missing" + (f" {nodisg[:10]}" if nodisg else ""))
    from oracle.guards import disguise_checks
    dch = {t.id: disguise_checks(t, cfg.prompt_styles, cfg.master_seed) for t in ts if t.role == "target"}
    n_draft = sum(1 for rows in dch.values() for r in rows if r["check"].startswith("D6") and r["status"] != "PASS")
    probs = [(tid, r) for tid, rows in dch.items() for r in rows if r["status"] in ("FAIL", "WARN")]
    print(f"Disguise checks: {sum(1 for _, r in probs if r['status'] == 'FAIL')} FAIL, "
          f"{sum(1 for _, r in probs if r['status'] == 'WARN')} WARN; {n_draft} disguise(s) not yet approved by the PI")
    for tid, r in probs:
        print(f"  [{r['status']}] {tid}: {r['check']} {r['detail']}")
    gate = cfg.quality.get("known_answer_gate") or {}
    k = sum(1 for t in ts if t.role != "target" and t.raw.get("known_human_effect_d") is not None)
    if gate.get("enabled"):
        print(f"Known-answer gate: {k} controls with known effects (need >= {gate.get('min_controls', 6)})"
              + ("" if k >= int(gate.get("min_controls", 6)) else "  <- add controls, see targets/controls/CANDIDATES.md"))
    unpinned = [m.id for m in cfg.enabled_models() if not m.is_pinned]
    if unpinned:
        print(f"WARNING: unpinned models (must pin before freeze): {unpinned}")
    missing = [f"{m.id} needs ${m.api_key_env}" for m in cfg.enabled_models()
               if m.api_key_env and not env_api_key(m.api_key_env) and not m.is_mock]
    if missing:
        print("WARNING: missing API keys: " + "; ".join(missing))


def cmd_list_remote(args):
    import requests
    from oracle.util import load_yaml
    mraw = load_yaml(ROOT / "config" / "models.yaml")
    for name, p in mraw.get("providers", {}).items():
        key = env_api_key(p.get("api_key_env"))
        if p.get("api_key_env") and not key:
            print(f"--- {name}: skipped (set ${p['api_key_env']})")
            continue
        try:
            h = {"Authorization": f"Bearer {key}"} if key else {}
            r = requests.get(p["base_url"].rstrip("/") + "/models", headers=h, timeout=30)
            ids = sorted(m.get("id") for m in r.json().get("data", []))
            print(f"--- {name}: {len(ids)} models")
            for i in ids:
                print("   ", i)
        except Exception as e:
            print(f"--- {name}: error {e}")


def cmd_check_models(args):
    setup_logging()
    from oracle.simulate import check_models
    cfg = _cfg(args)
    for r in check_models(cfg):
        print(json.dumps(r))


def cmd_budget(args):
    """Estimate API calls and days needed, from target specs and model limits."""
    from oracle.simulate import n_participants
    from oracle.targets import model_may_forecast
    cfg = _cfg(args)
    ts = _targets(args)
    # passes: main run, the 0.7 rerun and the disguised rerun (controls are asked in every pass); each model lists its own

    def n_passes(m):
        return 1 if args.no_robustness else len(m.passes)

    # Prompt length is measured on the real prompts, not assumed. The two constants come from 1,800 control
    # calls to Llama 3.3 70B on 2026-12-21; other tokenisers differ by some percent. A model that measurably differs
    # has its own budget_template_tokens and budget_answer_tokens in config/models.yaml.
    chars_per_token, template_tokens, answer_tokens = 4.575, 25, 12
    from oracle.personas import assign_condition, sample_persona
    from oracle.prompts import build_messages, within_order

    def prompt_tokens(t, k=12):
        n = 0
        for style in cfg.prompt_styles:
            for i in range(k):
                conds = ([assign_condition(cfg.master_seed, t.id, i, t.condition_ids)] if t.design_type != "within"
                         else within_order(cfg.master_seed, t, i))
                msgs, _ = build_messages(style, t, sample_persona(cfg.master_seed, t.id, i, t.population), conds)
                n += sum(len(x["content"]) for x in msgs)
        return n / (k * len(cfg.prompt_styles)) / chars_per_token + template_tokens
    tokens = {t.id: prompt_tokens(t) for t in ts}

    def calls(m):
        # per-model date rule (D27): a model is never asked about a target whose results it may have seen
        ok = [t for t in ts if model_may_forecast(t, m.training_cutoff)]
        n = {t.id: n_participants(cfg, t) * len(cfg.prompt_styles) * n_passes(m) * 1.05 for t in ok}   # ~5% parse retries
        return int(sum(n.values())) + len(ts), sum(k * tokens[i] for i, k in n.items())   # + probe (every target)
    print(f"Targets+controls: {len(ts)}; styles: {len(cfg.prompt_styles)}; "
          f"passes: {'main run only' if args.no_robustness else 'as listed per model (main, t07 = temperature 0.7, disg = disguised)'}")
    worst, local_days, usd_all = 0, 0.0, 0.0
    for m in cfg.enabled_models():
        per_model_total, tok_in = calls(m)
        skipped = sum(not model_may_forecast(t, m.training_cutoff) for t in ts)
        skip_note = f" ({skipped} target(s) skipped by the date rule, D27)" if skipped else ""
        rpd = float(m.extra.get("requests_per_day", 0) or 0)
        rpm = float(m.extra.get("requests_per_minute", 0) or 0)
        cap = min(rpd, rpm * 60 * 24) if rpd and rpm else (rpd or rpm * 60 * 24)
        days = per_model_total / cap if cap else float("nan")
        if m.needs_local_digest and days == days:
            local_days += days        # local models share one computer: they run one after another
        else:
            worst = max(worst, days)
        cost = ""
        pin, pout = m.extra.get("usd_per_mtok_in"), m.extra.get("usd_per_mtok_out")
        if pin is not None:
            tok_in += per_model_total * (float(m.extra.get("budget_template_tokens", template_tokens)) - template_tokens)
            tok_out = per_model_total * float(m.extra.get("budget_answer_tokens", answer_tokens))
            usd = (tok_in * float(pin) + tok_out * float(pout or 0)) / 1e6
            usd_all += usd
            cost = f"  cost ~${usd:,.2f} ({tok_in / 1e6:,.1f}M prompt tokens)"
        which = "main" if args.no_robustness else "+".join(m.passes)
        print(f"  {m.id:16s} {which}: calls ~{per_model_total:,}{skip_note}; limit ~{cap:,.0f}/day -> ~{days:,.1f} days{cost}")
    print(f"Paid models together: ~${usd_all:,.2f}")
    n_local = sum(m.needs_local_digest for m in cfg.enabled_models())
    note = (f"; the {n_local} local model(s) share one computer, so they run one after another (~{local_days:,.1f} days)"
            if n_local else "")
    print(f"Wall-clock: ~{max(worst, local_days):,.1f} days (hosted models run in parallel{note}). "
          f"Prompt tokens per call: {min(tokens.values()):.0f} to {max(tokens.values()):.0f}.")


def cmd_probe(args):
    from oracle.simulate import probe
    cfg = _cfg(args)
    rdir = open_run(args.run, cfg, "probe", vars(args))
    probe(cfg, _targets(args), rdir)
    print(f"probe done: {rdir / 'probe'}")


def _tagged_targets(args, tag):
    ts = _targets(args)
    if tag != DISG_TAG:
        return ts
    from oracle.targets import disguised_set
    out, missing = disguised_set(ts)
    if missing:
        logging.getLogger("oracle").warning("no disguised materials (skipped in the disguised run): %s", missing)
    return out


def cmd_simulate(args):
    from oracle.simulate import simulate
    cfg = _cfg(args)
    rdir = open_run(args.run, cfg, "simulate", vars(args))
    temp = float(cfg.gen["robustness_temperature"]) if args.robustness else None
    tag = ROBUST_TAG if args.robustness else (DISG_TAG if args.disguised else "")
    s = simulate(cfg, _tagged_targets(args, tag), rdir, temperature=temp, tag=tag, limit_per_cell=args.limit)
    print(json.dumps(s, indent=1))
    print(f"run folder: {rdir}")
    n_err = sum(v.get("api_errors", 0) for v in s.values())
    if n_err:
        print(f"{n_err} question(s) got no answer because of service errors: run the same command again to ask them")
        sys.exit(3)


def cmd_analyze(args):
    from oracle.analyze import analyze
    cfg = _cfg(args)
    rdir = open_run(args.run, cfg, "analyze", vars(args))
    tag = ROBUST_TAG if args.robustness else (DISG_TAG if args.disguised else "")
    res = analyze(cfg, _tagged_targets(args, tag), rdir, tag=tag)
    print(json.dumps(res, indent=1, default=str))


def cmd_report(args):
    from oracle.report import forecast_report
    cfg = _cfg(args)
    rdir = open_run(args.run, cfg, "report", vars(args))
    for tag in ALL_TAGS:
        if (rdir / "analysis" / (tag or "primary") / "predictions.csv").exists():
            print(f"report: {forecast_report(rdir, tag) / 'report.html'}")


def cmd_freeze(args):
    from oracle.registry import freeze
    cfg = _cfg(args)
    rdir = open_run(args.run, cfg, "freeze", vars(args))
    tags = [""] + [t for t in (ROBUST_TAG, DISG_TAG) if (rdir / "analysis" / t / "predictions.csv").exists()]
    out = freeze(cfg, rdir, tags, dry_run=args.dry_run, note=args.note or "")
    print(f"FROZEN: {out}\nRoot hash: {(out / 'ROOT_HASH.txt').read_text().strip()}\nNext: follow {out / 'OSF_UPLOAD.md'}")


def cmd_lock_plan(args):
    setup_logging()
    from oracle.registry import lock_plan
    out = lock_plan(load_config(model_set="all"), note=args.note or "", dry_run=args.dry_run)
    print(f"PLAN LOCKED: {out}\nRoot hash: {(out / 'ROOT_HASH.txt').read_text().strip()}")


def cmd_status(args):
    from oracle.registry import latest_plan_lock, plan_changes
    plan = Path(args.plan) if args.plan else latest_plan_lock()
    if plan is None:
        print("NO_PLAN_LOCK: run `python oracle.py lock-plan` first")
        sys.exit(2)
    ch = plan_changes(plan)
    if ch:
        print(f"CHANGED_SINCE_LOCK {plan.name}:")
        for c in ch:
            print("  " + c)
        sys.exit(1)
    print(f"MATCHES_PLAN_LOCK {plan.name}")


def cmd_verify(args):
    setup_logging()
    from oracle.registry import extract_bundle, verify
    fdir = Path(args.freeze_dir)
    base = None
    if args.from_bundle:
        base = extract_bundle(fdir, Path(args.from_bundle))
    r = verify(fdir, base)
    print(json.dumps(r, indent=1))
    sys.exit(0 if r["verified"] else 1)


def cmd_score(args):
    from oracle.report import score_report
    from oracle.score import score
    from oracle.util import RUNS_DIR, append_jsonl, read_json, utc_now
    from oracle.waves import order
    cfg = _cfg(args)
    if args.stop_date and cfg.model_set != "robustness":
        raise SystemExit("--stop-date is only for the robustness set; the primary series sets its own stop date (D25)")
    fdirs = order([Path(f) for f in args.freeze])
    meta = read_json(fdirs[-1] / "freeze.json")
    out = RUNS_DIR / meta["run_id"] / "scores" / (meta["freeze_id"] if len(fdirs) == 1 else f"waves{len(fdirs)}_{meta['freeze_id']}")
    append_jsonl(out / "commands.jsonl", {"utc": utc_now(), "command": "score", "args": vars(args)})   # the run is frozen: nothing
    setup_logging(out / "score.log")                                                                    # is written into its own logs
    res = score(cfg, fdirs if len(fdirs) > 1 else fdirs[0], Path(args.outcomes), _targets(args), out,
                force=args.force, interim_tests=args.interim_tests, stop_date=args.stop_date)
    _score_crosscheck(cfg, out)
    score_report(out)
    print(json.dumps(res, indent=1, default=str))
    print(f"score report: {out / 'report.html'}")


def cmd_waves(args):
    from oracle.targets import load_targets
    from oracle.waves import status
    cfg = load_config()
    n_planned = None
    if not args.freeze:
        n_planned = sum(1 for t in load_targets([TARGETS_DIR / "specs"]) if t.role == "target")
    r = status(cfg.raw, [Path(f) for f in args.freeze], Path(args.outcomes) if args.outcomes else None,
               args.today, n_planned=n_planned)
    w = r["rule"]
    print(f"Stopping rule (D25): main test when {w['main_test_targets']} targets count, or on {w['main_test_end_date']}, "
          "whichever is earlier.")
    for x in r["waves"]:
        print(f"  Wave {x['wave']}: {x['status']}; lock date {x['lock_date'] or '-'}; targets {x['n_targets']}"
              + (f" (live {x['n_live']}, post-cutoff {x['n_post_cutoff']})" if x.get("n_live") is not None else ""))
    for k in ("series_problems", "duplicates_ignored", "between_wave_changes"):
        if r.get(k):
            print(f"  {k}: {json.dumps(r[k], default=str)}")
    if r.get("stopping"):
        s = r["stopping"]
        print(f"  counted so far: {s['n_counted_so_far']}; goal reached on: {s['date_goal_reached'] or '-'}; "
              f"status: {s['status']}; stop date: {s['stop_date'] or '-'}")


def _score_crosscheck(cfg, out):
    from oracle.util import write_json
    from oracle.verification import layer2_scores
    checks = layer2_scores(cfg, out)
    ok = all(c["passed"] for c in checks)
    write_json(out / "verification_scores.json", {"checks": checks, "all_passed": ok})
    for c in checks:
        print(f"[{'PASS' if c['passed'] else 'FAIL'}] {c['check']}  {c['detail']}")
    if not ok:
        logging.getLogger("oracle").error("independent recomputation of scores FAILED: see %s", out / "verification_scores.json")


def cmd_verify_run(args):
    from oracle.verification import verify_run
    cfg = _cfg(args)
    rdir = open_run(args.run, cfg, "verify-run", vars(args))
    tag = ROBUST_TAG if args.robustness else (DISG_TAG if args.disguised else "")
    sd = Path(args.scores) if args.scores else None
    r = verify_run(cfg, _tagged_targets(args, tag), rdir, tag, sd)
    for c in r["checks"]:
        print(f"[{'PASS' if c['passed'] else 'FAIL'}] {c['check']}  {c['detail']}")
    print("ALL PASSED" if r["all_passed"] else f"{r['n_failed']} FAILED")
    sys.exit(0 if r["all_passed"] else 1)


def cmd_drift(args):
    from oracle.simulate import drift_check
    cfg = _cfg(args)
    rdir = open_run(args.run, cfg, "drift-check", vars(args))
    print(json.dumps(drift_check(cfg, _targets(args), rdir, per_model=args.n), indent=1))


def cmd_second_screen(args):
    """KP26 dual-route screening, code route: re-derive every target's facts from the public sources."""
    from oracle.second_screen import run
    cut = load_config(model_set="primary").latest_cutoff()
    paths = [Path(p) for p in args.specs] or (sorted((ROOT / "targets").glob("*_proposed/*.yaml"))
                                              + sorted((ROOT / "targets/specs").glob("*.yaml")))
    res = run(paths, ROOT / args.out, cut, offline=args.offline)
    for c in res["checks"]:
        if c.status != "PASS" or args.verbose:
            print(f"{c.status:4} {c.code} {c.target}: {c.detail}")
    s = res["summary"]
    print(f"second screen: {s['targets_clean']}/{s['targets']} targets with no FAIL; checks {s['checks']}; primary cutoff {s['primary_cutoff']}")
    return 0 if s["targets_clean"] == s["targets"] else 1


def cmd_demo(args):
    """Offline end-to-end rehearsal with the mock backend and demo targets."""
    import shutil
    from oracle.analyze import analyze
    from oracle.registry import freeze, verify
    from oracle.report import forecast_report, score_report
    from oracle.score import score
    from oracle.simulate import probe, simulate
    cfg = load_config(only_models=["mock"])
    # the mock needs >= min_cells_for_prediction cells: use 3 styles x 1 model
    demo_dirs = [TARGETS_DIR / "demo"]
    ts = load_targets(demo_dirs)
    run_id = "demo"
    if (RUNS_DIR / run_id).exists():
        shutil.rmtree(RUNS_DIR / run_id)
    rdir = open_run(run_id, cfg, "demo", {})
    probe(cfg, ts, rdir)
    simulate(cfg, ts, rdir, limit_per_cell=args.limit)
    simulate(cfg, ts, rdir, temperature=float(cfg.gen["robustness_temperature"]), tag=ROBUST_TAG, limit_per_cell=args.limit)
    analyze(cfg, ts, rdir)
    analyze(cfg, ts, rdir, tag=ROBUST_TAG)
    from oracle.targets import disguised_set
    tsd, _ = disguised_set(ts)
    simulate(cfg, tsd, rdir, tag=DISG_TAG, limit_per_cell=args.limit)
    analyze(cfg, tsd, rdir, tag=DISG_TAG)
    from oracle.verification import verify_run
    for tg, tset in [("", ts), (ROBUST_TAG, ts), (DISG_TAG, tsd)]:
        vr = verify_run(cfg, tset, rdir, tg)
        print(f"triple verification [{tg or 'primary'}]: {'ALL PASSED' if vr['all_passed'] else vr}")
    forecast_report(rdir)
    fdir = freeze(cfg, rdir, ALL_TAGS, dry_run=True, note="demo with mock backend")
    print(json.dumps(verify(fdir), indent=1))
    out = rdir / "scores" / fdir.name
    # The fake outcomes are re-dated to the day after the demo freeze: a real outcome must postdate the
    # freeze, and the late-outcome and benchmark guards (rightly) refuse one that does not.
    import datetime as _dt
    import pandas as pd
    from oracle.util import read_json
    oc = pd.read_csv(TARGETS_DIR / "demo" / "demo_outcomes.csv")
    fdate = read_json(fdir / "freeze.json")["utc"][:10]
    oc["date_public"] = (_dt.date.fromisoformat(fdate) + _dt.timedelta(days=1)).isoformat()
    demo_oc = rdir / "demo_outcomes_dated.csv"
    oc.to_csv(demo_oc, index=False)
    score(cfg, fdir, demo_oc, ts, out, interim_tests=True)
    _score_crosscheck(cfg, out)
    score_report(out)
    # ---- open benchmark rehearsal with one fake outside forecaster ----
    from oracle.benchmark import check_submission, export_pack, score_benchmark
    from oracle.util import sha256_file
    meta = read_json(fdir / "freeze.json")
    pack = rdir / "benchmark_pack"
    export_pack(ts, pack, "2099-01-01T00:00:00Z", meta, cfg.raw)
    subs = rdir / "benchmark_submissions"
    subs.mkdir(exist_ok=True)
    tmpl = pd.read_csv(pack / "submission_TEMPLATE.csv")
    tmpl["p_replicate"] = 0.5
    tmpl.to_csv(subs / "demo_team.csv", index=False)
    assert check_submission(subs / "demo_team.csv", pack)["valid"]
    pd.DataFrame([{"forecaster": "demo_team (always 0.5)", "sha256": sha256_file(subs / "demo_team.csv"),
                   "commit_utc": meta["utc"], "commit_url": "https://example.org", "file": "demo_team.csv"}]
                 ).to_csv(rdir / "benchmark_commitments.csv", index=False)
    alpha = float(cfg.criterion.get("alpha", 0.05))
    score_benchmark(pack, subs, rdir / "benchmark_commitments.csv", demo_oc,
                    pack / "results", _reference_entries(fdir),
                    lambda r: int(r.rep_effect_d > 0 and r.rep_p_value < alpha), cfg.master_seed)
    print(f"\nDEMO COMPLETE (fake data).\n  forecasts: {rdir / 'report' / 'forecasts_primary' / 'report.html'}\n"
          f"  freeze:    {fdir}\n  scores:    {out / 'report.html'}\n"
          f"  benchmark: {rdir / 'benchmark_pack' / 'results' / 'leaderboard.md'}")


def _reference_entries(freeze_dir: Path):
    import pandas as pd
    from oracle.util import read_json
    meta = read_json(freeze_dir / "freeze.json")
    p = pd.read_csv(freeze_dir / "predictions_primary.csv")
    p = p[p.role == "target"]
    out = []
    for name, col, dcol in [("REF silicon (open LLMs)", "p_replicate", "pred_effect_d"),
                            ("REF p-value + N baseline", "baseline_pN_p_replicate", "baseline_pN_d"),
                            ("REF base rate", "baseline_base_rate", None)]:
        if col in p:
            out.append(pd.DataFrame({"forecaster": name, "target_id": p.target_id, "p_replicate": p[col],
                                     "pred_effect_d": p[dcol] if dcol and dcol in p else float("nan"),
                                     "commit_utc": meta["utc"]}))
    return pd.concat(out) if out else None


def cmd_bench_export(args):
    from oracle.benchmark import export_pack
    from oracle.util import read_json
    cfg = _cfg(args)
    meta = read_json(Path(args.freeze) / "freeze.json") if args.freeze else None
    out = Path(args.out) if args.out else ROOT / "benchmark" / f"pack_{meta['freeze_id'] if meta else 'draft'}"
    export_pack(_targets(args), out, args.deadline, meta, cfg.raw)
    print(f"benchmark pack: {out}")


def cmd_bench_check(args):
    from oracle.benchmark import check_submission
    r = check_submission(Path(args.file), Path(args.pack))
    print(json.dumps(r, indent=1))
    if r["valid"]:
        print(f"\nCOMMIT THIS (publicly, with a timestamp, before the deadline):\n  sha256 {r['sha256']}")
    sys.exit(0 if r["valid"] else 1)


def cmd_bench_score(args):
    from oracle.benchmark import score_benchmark
    cfg = _cfg(args)
    alpha = float(cfg.criterion.get("alpha", 0.05))
    ref = _reference_entries(Path(args.freeze)) if args.freeze else None
    out = Path(args.out) if args.out else Path(args.pack) / "results"
    board = score_benchmark(Path(args.pack), Path(args.submissions), Path(args.commitments),
                            Path(args.outcomes), out, ref,
                            lambda r: int(r.rep_effect_d > 0 and r.rep_p_value < alpha), cfg.master_seed)
    print(board.round(3).to_string(index=False))
    print(f"leaderboard: {out / 'leaderboard.md'}")


def cmd_power(args):
    from oracle.power import simulate_power
    from oracle.util import RUNS_DIR
    ns = [int(x) for x in args.n.split(",")]
    rs = [float(x) for x in args.r_silicon.split(",")]
    df = simulate_power(ns, rs, r_baseline=args.r_baseline, rho=args.rho, sims=args.sims,
                        predictability=args.predictability)
    print(df.round(3).to_string(index=False))
    out = RUNS_DIR / "power_analysis.csv"
    out.parent.mkdir(exist_ok=True)
    df.to_csv(out, index=False)
    print(f"saved {out}")


def main():
    ap = argparse.ArgumentParser(description=f"Replication Oracle v{__version__}")
    sub = ap.add_subparsers(dest="cmd", required=True)

    def common(p, run=True):
        if run:
            p.add_argument("--run", help="run id (folder under runs/); created if new")
        p.add_argument("--only-models", help="comma-separated model ids (overrides `enabled` and --model-set)")
        p.add_argument("--model-set", default="primary", choices=["primary", "robustness", "all"],
                       help="which registered model set to use (default: primary). Use a separate --run id per set.")
        p.add_argument("--only-targets", help="comma-separated target ids")
        p.add_argument("--targets-dir", nargs="*", help="override target folders")

    p = sub.add_parser("validate"); common(p, run=False); p.set_defaults(f=cmd_validate)
    p = sub.add_parser("readiness", help="everything still missing before the real freeze and OSF registration")
    p.add_argument("--goal", type=int, default=90, help="planned number of targets"); p.add_argument("--out")
    p.set_defaults(f=cmd_readiness)
    p = sub.add_parser("list-remote-models"); p.set_defaults(f=cmd_list_remote)
    p = sub.add_parser("check-models"); common(p, run=False); p.set_defaults(f=cmd_check_models)
    p = sub.add_parser("budget"); common(p, run=False)
    p.add_argument("--no-robustness", action="store_true"); p.set_defaults(f=cmd_budget)
    p = sub.add_parser("probe"); common(p); p.set_defaults(f=cmd_probe)
    p = sub.add_parser("simulate"); common(p)
    p.add_argument("--robustness", action="store_true", help="temperature 0.7 rerun (tag t07)")
    p.add_argument("--disguised", action="store_true", help="disguised-materials secondary run (tag disg)")
    p.add_argument("--limit", type=int, help="cap participants per cell (pilot runs only)")
    p.set_defaults(f=cmd_simulate)
    p = sub.add_parser("analyze"); common(p); p.add_argument("--robustness", action="store_true")
    p.add_argument("--disguised", action="store_true"); p.set_defaults(f=cmd_analyze)
    p = sub.add_parser("report"); common(p); p.set_defaults(f=cmd_report)
    p = sub.add_parser("verify-run", help="triple verification of a run (provenance, recomputation, re-execution)")
    common(p); p.add_argument("--robustness", action="store_true"); p.add_argument("--disguised", action="store_true")
    p.add_argument("--scores", help="also recheck a scores folder"); p.set_defaults(f=cmd_verify_run)
    p = sub.add_parser("drift-check", help="re-ask a sample of stored prompts to detect silent model changes")
    common(p); p.add_argument("--n", type=int, default=40); p.set_defaults(f=cmd_drift)
    p = sub.add_parser("freeze"); common(p)
    p.add_argument("--dry-run", action="store_true", help="practice freeze; allows mock/unpinned models")
    p.add_argument("--note"); p.set_defaults(f=cmd_freeze)
    p = sub.add_parser("lock-plan", help="fingerprint the plan, code, targets and docs before any target is run (D29)")
    p.add_argument("--note"); p.add_argument("--dry-run", action="store_true"); p.set_defaults(f=cmd_lock_plan)
    p = sub.add_parser("status", help="MATCHES_PLAN_LOCK, or the files changed since the plan lock")
    p.add_argument("--plan", help="registry/PLAN-<utc> (default: the latest)"); p.set_defaults(f=cmd_status)
    p = sub.add_parser("verify"); p.add_argument("freeze_dir")
    p.add_argument("--from-bundle", help="extract bundle.tar.gz here and verify against it")
    p.set_defaults(f=cmd_verify)
    p = sub.add_parser("score"); common(p, run=False)
    p.add_argument("--freeze", required=True, nargs="+",
                   help="registry/<freeze_id> of every wave of one series (rolling locked waves, PROTOCOL 5.5)")
    p.add_argument("--outcomes", required=True)
    p.add_argument("--force", action="store_true", help="score even if verification fails (reported as such)")
    p.add_argument("--interim-tests", action="store_true",
                   help="before the stop date, also compute the confirmatory tests (labelled INTERIM, not the main test)")
    p.add_argument("--stop-date", help="YYYY-MM-DD: for --model-set robustness, the primary series' stop date "
                                       "(the robustness set is reported on that date, PROTOCOL 3b, D27)")
    p.set_defaults(f=cmd_score)
    p = sub.add_parser("waves", help="rolling locked waves: locked targets, counted outcomes, stop date (PROTOCOL 5.5)")
    p.add_argument("--freeze", nargs="*", default=[], help="registry/<freeze_id> of every wave so far")
    p.add_argument("--outcomes", help="outcomes/outcomes.csv")
    p.add_argument("--today", help="YYYY-MM-DD (default: today, UTC)")
    p.set_defaults(f=cmd_waves)
    p = sub.add_parser("benchmark-export"); common(p, run=False)
    p.add_argument("--freeze", help="registry/<freeze_id> to link (recommended)")
    p.add_argument("--deadline", required=True, help="commit deadline, UTC, e.g. 2026-12-31T23:59:59Z")
    p.add_argument("--out"); p.set_defaults(f=cmd_bench_export)
    p = sub.add_parser("benchmark-check"); p.add_argument("file"); p.add_argument("--pack", required=True)
    p.set_defaults(f=cmd_bench_check)
    p = sub.add_parser("benchmark-score"); common(p, run=False)
    p.add_argument("--pack", required=True); p.add_argument("--submissions", required=True)
    p.add_argument("--commitments", required=True); p.add_argument("--outcomes", required=True)
    p.add_argument("--freeze", help="add silicon + baselines from this freeze as reference entries")
    p.add_argument("--out"); p.set_defaults(f=cmd_bench_score)
    p = sub.add_parser("power", help="simulation power analysis for H1")
    p.add_argument("--n", default="30,60,90,120"); p.add_argument("--r-silicon", default="0.55,0.65,0.75")
    p.add_argument("--r-baseline", type=float, default=0.45); p.add_argument("--rho", type=float, default=0.3)
    p.add_argument("--predictability", type=float, default=1.0, help="how predictable replication is (1 = modest, 2 = high)")
    p.add_argument("--sims", type=int, default=2000); p.set_defaults(f=cmd_power)
    p = sub.add_parser("second-screen", help="KP26 dual-route screening: recompute every target's facts from OSF")
    p.add_argument("specs", nargs="*"); p.add_argument("--out", default="screening")
    p.add_argument("--offline", action="store_true"); p.add_argument("-v", "--verbose", action="store_true")
    p.set_defaults(f=cmd_second_screen)
    p = sub.add_parser("demo"); p.add_argument("--limit", type=int, default=None); p.set_defaults(f=cmd_demo)
    args = ap.parse_args()
    args.f(args)


if __name__ == "__main__":
    main()
