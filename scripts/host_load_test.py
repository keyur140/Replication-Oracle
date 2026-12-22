# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Which hosting company can carry the run? 240 questions per host, 32 at a time, from two REGISTERED known-answer
controls (never a target), with the study's own prompts and settings. Used for Amendment 1, section 5.

    python scripts/host_load_test.py --out docs/pilot/2026-12-22/host_load_test.json      # needs OPENROUTER_API_KEY

It costs about 15 US cents. Hosts change from day to day, so a new run gives other times, prices and refusals; the
stored file is the record of the test the choice was based on.
"""
from __future__ import annotations

import argparse
import copy
import json
import statistics as st
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from oracle.backends import OpenAICompatibleBackend  # noqa: E402
from oracle.config import load_config  # noqa: E402
from oracle.personas import assign_condition, sample_persona  # noqa: E402
from oracle.prompts import build_messages, dv_for, parse_answer  # noqa: E402
from oracle.targets import load_targets  # noqa: E402
from oracle.util import utc_now, write_json  # noqa: E402

CONTROLS = ("CTRL_POS_asian_disease", "CTRL_POS_quote_attribution")
OFF, ON = {"reasoning": {"enabled": False}}, {"reasoning": {"enabled": True}}
JOBS = [("gpt_oss_120b", "coreweave/fp4", {}), ("gpt_oss_120b", "akashml/fp4", {}), ("gpt_oss_120b", "near-ai/fp4", {}),
        ("gpt_oss_120b", "deepinfra/bf16", {}), ("qwen38_27b", "near-ai/fp8", OFF), ("qwen38_27b", "coreweave/fp8", OFF),
        ("gemma_open", "parasail/fp8", OFF), ("gemma_open", "parasail/fp8", ON), ("qwen_open", "deepinfra/fp8", {}),
        ("mistral_open", "deepinfra/fp8", {})]


def questions(cfg):
    ts = [t for t in load_targets([ROOT / "targets" / "controls"]) if t.id in CONTROLS]
    assert len(ts) == 2 and all(t.role != "target" for t in ts)
    out = []
    for t in ts:
        for style in cfg.prompt_styles:
            for i in range(40):
                conds = [assign_condition(cfg.master_seed, t.id, i, t.condition_ids)]
                msgs, keys = build_messages(style, t, sample_persona(cfg.master_seed, t.id, i, t.population), conds)
                out.append((msgs, dv_for(t, conds), keys, 1000 + i))
    return out


def test(cfg, spec, host, extra, qs, at_once):
    spec = copy.deepcopy(spec)
    spec.extra["request_overrides"] = {"provider": {"only": [host], "allow_fallbacks": False}, **extra}
    b = OpenAICompatibleBackend(spec, max_retries=1)          # one try each: a refusal is counted, not hidden
    b.limiter.interval = 0
    g, t0 = cfg.gen, time.time()

    def ask(q):
        c = b.complete(q[0], seed=q[3], temperature=float(g["temperature"]), top_p=float(g["top_p"]),
                       max_tokens=int(g["max_tokens"]))
        return c, c.error is None and parse_answer(c.text, q[1], q[2]) is not None
    with ThreadPoolExecutor(at_once) as ex:
        res = list(ex.map(ask, qs))
    wall, ok = time.time() - t0, [c for c, _ in res if c.error is None]
    lat = sorted(c.latency_s for c in ok) or [0.0]
    return {"model": spec.model_name, "host": host, "thinking": extra.get("reasoning", {}).get("enabled", "default"),
            "asked": len(qs), "answered": len(ok), "readable": sum(r for _, r in res),
            "mean_prompt_tokens": round(st.mean(c.usage.get("prompt_tokens", 0) for c in ok), 1) if ok else None,
            "mean_answer_tokens": round(st.mean(c.usage.get("completion_tokens", 0) for c in ok), 1) if ok else None,
            "usd_per_1000": round(sum(c.usage.get("cost") or 0 for c in ok) / max(1, len(ok)) * 1000, 4),
            "answers_a_minute": round(len(ok) / wall * 60), "median_seconds": round(lat[len(lat) // 2], 2),
            "errors": dict(Counter(c.error[:8] for c, _ in res if c.error)),
            "hosts_reported": sorted({str(c.host) for c in ok})}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--at-once", type=int, default=32)
    a = ap.parse_args()
    cfg = load_config(model_set="all")
    models, qs = {m.id: m for m in cfg.models}, questions(cfg)
    with ThreadPoolExecutor(5) as ex:
        rows = list(ex.map(lambda j: test(cfg, models[j[0]], j[1], j[2], qs, a.at_once), JOBS))
    write_json(Path(a.out), {"utc": utc_now(), "controls": CONTROLS, "questions_at_once": a.at_once, "hosts": rows})
    for r in rows:
        print(json.dumps(r))
    return 0


if __name__ == "__main__":
    sys.exit(main())
