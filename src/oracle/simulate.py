# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Run silicon participants through every target, model and prompt style.

Each call is fully determined by (master_seed, target, model, style,
participant index, attempt): same persona, same condition, same seed.
Results are appended to JSONL as they arrive, so an interrupted run
resumes exactly where it stopped.
"""

from __future__ import annotations

import logging
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from .backends import make_backend
from .config import ModelSpec, StudyConfig
from .personas import assign_condition, sample_persona
from .prompts import (PROMPT_VERSION, build_messages, composite_value, contamination_messages, dv_for, parse_answer,
                      within_order)
from .targets import Target, model_may_forecast
from .util import append_jsonl, derive_seed, read_jsonl, sha256_text, utc_now

log = logging.getLogger("oracle")

MAX_ERRORS_IN_A_ROW = 20      # then the service is down, or the credit or a daily limit is used up: stop, continue later


def n_per_condition(cfg: StudyConfig, t: Target) -> int:
    s = cfg.sample
    lo, hi = int(s["min_per_condition"]), int(s["max_per_condition"])
    if s["n_per_condition"] == "match_replication":
        n = t.planned_n_per_condition or lo
    else:
        n = int(s["n_per_condition"])
    return max(lo, min(hi, n))


def n_participants(cfg: StudyConfig, t: Target) -> int:
    n = n_per_condition(cfg, t)
    return n * len(t.condition_ids) if t.design_type != "within" else n


def responses_path(rdir: Path, target_id: str, model_id: str, style: str, tag: str = "") -> Path:
    suffix = f"__{tag}" if tag else ""
    return rdir / "responses" / target_id / model_id / f"{style}{suffix}.jsonl"


def _one_participant(cfg: StudyConfig, backend, model: ModelSpec, t: Target, style: str,
                     idx: int, temperature: float, tag: str) -> dict:
    persona = sample_persona(cfg.master_seed, t.id, idx, t.population)
    if t.design_type != "within":
        conds = [assign_condition(cfg.master_seed, t.id, idx, t.condition_ids)]
    else:
        conds = within_order(cfg.master_seed, t, idx)
    messages, keys = build_messages(style, t, persona, conds)
    g = cfg.gen
    attempts = []
    parsed = None
    for attempt in range(int(g["max_parse_retries"]) + 1):
        seed = derive_seed(cfg.master_seed, "call", t.id, model.id, style, idx, attempt, tag)
        c = backend.complete(messages, seed=seed, temperature=temperature,
                             top_p=float(g["top_p"]), max_tokens=int(g["max_tokens"]))
        parsed = parse_answer(c.text, dv_for(t, conds), keys) if not c.error else None
        attempts.append({"attempt": attempt, "seed": seed, "raw": c.text, "error": c.error,
                         "latency_s": round(c.latency_s, 3), "model_reported": c.model_reported,
                         "fingerprint": c.fingerprint, "host": c.host, "usage": c.usage})
        if parsed is not None or c.error:      # a failed call is not an unreadable answer: the same question is asked
            break                              # again later with the same seed, not now with the next one
    # map q1..qk back to condition ids for within designs
    answers = None
    item_answers = None
    if parsed is not None:
        if t.dv.get("items"):                       # composite rating: one value per prompt, the item mean
            answers = {conds[0]: composite_value(t.dv, parsed)}
            item_answers = parsed
        elif keys == ["answer"]:
            answers = {conds[0]: parsed["answer"]}
        else:
            answers = {cid: parsed[k] for cid, k in zip(conds, keys)}
    return {
        "utc": utc_now(), "target_id": t.id, "model_id": model.id, "model_name": model.model_name,
        "model_revision": model.revision, "style": style, "tag": tag, "index": idx,
        "persona": persona.as_dict(), "conditions_shown": conds, "answers": answers, "item_answers": item_answers,
        "valid": answers is not None, "n_attempts": len(attempts), "attempts": attempts,
        "temperature": temperature, "prompt_version": PROMPT_VERSION,
        "prompt_sha256": sha256_text(repr(messages)),
        "api_error": attempts[-1]["error"] if attempts else None,
    }


def local_digest(model: ModelSpec) -> str | None:
    """Digest of a local Ollama model, from its /api/tags endpoint."""
    import requests
    base = (model.base_url or "http://localhost:11434/v1").rstrip("/")
    base = base[:-3] if base.endswith("/v1") else base
    try:
        tags = requests.get(base + "/api/tags", timeout=10).json().get("models", [])
    except Exception:
        return None
    for t in tags:
        if t.get("name") == model.model_name or t.get("model") == model.model_name:
            return "sha256:" + str(t.get("digest", "")).replace("sha256:", "")
    return None


def assert_local_digest(model: ModelSpec) -> None:
    if not model.needs_local_digest:
        return
    got = local_digest(model)
    if got is None:
        raise SystemExit(f"{model.id}: local model {model.model_name} not found. Is Ollama running and the model pulled?")
    if not model.is_pinned:
        raise SystemExit(f"{model.id}: set revision: \"{got}\" in config/models.yaml first (digest pinning).")
    want = model.revision.replace("sha256:", "")
    if not got.replace("sha256:", "").startswith(want):
        raise SystemExit(f"{model.id}: installed model digest {got} differs from pinned {model.revision}. "
                         "Refusing to run: the model file changed.")


def leak_check(cfg: StudyConfig, targets: list[Target]) -> None:
    from .guards import scan_target
    problems = {t.id: h for t in targets if (h := scan_target(t, cfg.prompt_styles, cfg.master_seed))}
    if problems:
        raise SystemExit("Prompt leak scan failed (these words could tell a model the study is famous or "
                         "replicated). Edit the materials or add the term to screening.leak_allow with a "
                         f"reason:\n  {problems}")


def simulate(cfg: StudyConfig, targets: list[Target], rdir: Path, temperature: float | None = None,
             tag: str = "", limit_per_cell: int | None = None) -> dict:
    temperature = float(cfg.gen["temperature"] if temperature is None else temperature)
    workers = int(cfg.gen.get("max_concurrency", 4))
    lock = threading.Lock()
    summary = {}
    leak_check(cfg, targets)
    for model in cfg.enabled_models():
        assert_local_digest(model)
        backend = make_backend(model, timeout_s=float(cfg.gen["request_timeout_s"]))
        for t in targets:
            if not model_may_forecast(t, model.training_cutoff):
                # per-model date rule (D27): this model may have seen the results, so it is never asked
                summary[f"{t.id}/{model.id}"] = {"skipped": "results first public on or before this model's "
                                                            f"training cutoff {model.training_cutoff} (D27)"}
                log.info("simulate %s/%s: skipped, results public before the model's cutoff (D27)", t.id, model.id)
                continue
            for style in cfg.prompt_styles:
                path = responses_path(rdir, t.id, model.id, style, tag)
                done = {r["index"] for r in read_jsonl(path) if r.get("api_error") is None}
                n = n_participants(cfg, t)
                if limit_per_cell:
                    n = min(n, limit_per_cell)
                todo = [i for i in range(n) if i not in done]
                key = f"{t.id}/{model.id}/{style}"
                if not todo:
                    summary[key] = {"n": n, "new": 0}
                    continue
                log.info("simulate %s: %d to do (%d done) temp=%.2f", key, len(todo), len(done), temperature)
                n_err, bad = 0, {"in_a_row": 0, "last": None}

                def ask(i):
                    if bad["in_a_row"] >= MAX_ERRORS_IN_A_ROW:
                        return None
                    rec = _one_participant(cfg, backend, model, t, style, i, temperature, tag)
                    with lock:
                        if rec["api_error"]:
                            bad["in_a_row"], bad["last"] = bad["in_a_row"] + 1, rec["api_error"]
                        elif bad["in_a_row"] < MAX_ERRORS_IN_A_ROW:
                            bad["in_a_row"] = 0
                    return rec
                with ThreadPoolExecutor(max_workers=workers) as ex:
                    for f in as_completed([ex.submit(ask, i) for i in todo]):
                        rec = f.result()
                        if rec is None:
                            continue
                        if rec["api_error"]:
                            n_err += 1  # not saved as final: retried on the next run
                            append_jsonl(path.with_suffix(".errors.jsonl"), rec)
                        else:
                            append_jsonl(path, rec)
                if bad["in_a_row"] >= MAX_ERRORS_IN_A_ROW:
                    raise SystemExit(f"{key}: {MAX_ERRORS_IN_A_ROW} service errors in a row, so this run stops here. Every "
                                     f"reply is stored; the same command continues from there. Last error: {bad['last']}")
                if n_err:
                    log.warning("%s: %d API errors (not counted; rerun to retry)", key, n_err)
                summary[key] = {"n": n, "new": len(todo) - n_err, "api_errors": n_err}
    return summary


def probe(cfg: StudyConfig, targets: list[Target], rdir: Path) -> None:
    """Ask each model what it knows about each original study (temperature 0)."""
    import json
    for model in cfg.enabled_models():
        backend = make_backend(model, timeout_s=float(cfg.gen["request_timeout_s"]))
        for t in targets:
            path = rdir / "probe" / f"{model.id}.jsonl"
            if any(r["target_id"] == t.id for r in read_jsonl(path)):
                continue
            seed = derive_seed(cfg.master_seed, "probe", t.id, model.id)
            c = backend.complete(contamination_messages(t), seed=seed, temperature=0.0,
                                 top_p=1.0, max_tokens=int(cfg.gen["max_tokens"]))   # room for models that think first
            if c.error:
                raise SystemExit(f"probe {t.id}/{model.id}: {c.error}. Run the same command again to continue.")
            knows, status = None, None
            try:
                import re
                m = re.findall(r"\{[^{}]*\}", c.text or "")
                obj = json.loads(m[-1]) if m else {}
                knows = bool(obj.get("knows_study")) if "knows_study" in obj else None
                status = obj.get("replication_status")
            except Exception:
                pass
            append_jsonl(path, {"utc": utc_now(), "target_id": t.id, "model_id": model.id,
                                "raw": c.text, "error": c.error, "knows_study": knows,
                                "replication_status": status, "seed": seed, "host": c.host})
            log.info("probe %s/%s: knows=%s status=%s", t.id, model.id, knows, status)


def check_models(cfg: StudyConfig) -> list[dict]:
    out = []
    for m in cfg.enabled_models():
        b = make_backend(m, timeout_s=60)
        c = b.complete([{"role": "user", "content": 'Reply with ONLY this JSON: {"answer": "ok"}'}],
                       seed=1, temperature=0.0, top_p=1.0, max_tokens=512)   # room for models that reason before answering
        row = {"model_id": m.id, "ok": c.error is None and bool(c.text), "reply": (c.text or "")[:80],
               "error": c.error, "model_reported": c.model_reported, "pinned": m.is_pinned}
        if m.needs_local_digest:
            row["local_digest"] = local_digest(m)
            row["pin_with"] = f'revision: "{row["local_digest"]}"' if row["local_digest"] else "model not found"
        out.append(row)
    return out


def drift_check(cfg: StudyConfig, targets: list[Target], rdir: Path, per_model: int = 40,
                tag: str = "") -> list[dict]:
    """Re-ask a fixed sample of already-answered prompts (same seed, same
    temperature) and compare the new answers with the stored ones. Run it
    at the end of data collection: a hosted model that changed silently
    shows up as a shift. (Idea from MEWS: re-ask a stored prompt without
    the cache.)"""
    import numpy as np
    from scipy import stats as st
    from .util import rng_for, write_json
    rows = []
    tmap = {t.id: t for t in targets}
    for model in cfg.enabled_models():
        assert_local_digest(model)
        backend = make_backend(model, timeout_s=float(cfg.gen["request_timeout_s"]))
        pool = []
        for t in targets:
            for style in cfg.prompt_styles:
                pool += [r for r in read_jsonl(responses_path(rdir, t.id, model.id, style, tag)) if r.get("valid")]
        if not pool:
            continue
        rng = rng_for(cfg.master_seed, "drift", model.id)
        sample = rng.sample(pool, min(per_model, len(pool)))
        same, n, old_num, new_num, fps_old, fps_new = 0, 0, [], [], set(), set()
        for r in sample:
            t = tmap[r["target_id"]]
            new = _one_participant(cfg, backend, model, t, r["style"], int(r["index"]), float(r["temperature"]), tag)
            fps_old.update(a.get("fingerprint") for a in r["attempts"])
            fps_new.update(a.get("fingerprint") for a in new["attempts"])
            if not new["valid"]:
                continue
            n += 1
            same += int(new["answers"] == r["answers"])
            if t.dv["type"] != "choice":
                for c in r["answers"]:
                    if c in new["answers"]:
                        old_num.append(float(r["answers"][c]))
                        new_num.append(float(new["answers"][c]))
        row = {"model_id": model.id, "n_reasked": n, "share_identical": same / n if n else None,
               "fingerprints_before": sorted(map(str, fps_old)), "fingerprints_now": sorted(map(str, fps_new)),
               "fingerprint_changed": bool(fps_new - fps_old - {None})}
        if len(old_num) >= 5:
            row["wilcoxon_p_numeric_shift"] = float(st.wilcoxon(np.array(new_num) - np.array(old_num)).pvalue) \
                if np.any(np.array(new_num) != np.array(old_num)) else 1.0
            row["mean_shift"] = float(np.mean(np.array(new_num) - np.array(old_num)))
        rows.append(row)
        log.info("drift %s: %s", model.id, row)
    write_json(rdir / "drift" / f"drift_{utc_now().replace(':', '')}.json", {"tag": tag or "primary", "models": rows})
    return rows
