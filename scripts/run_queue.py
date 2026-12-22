# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Collect all replies of one model: every study and control, in each of the model's passes (`passes` in
config/models.yaml: main, temperature 0.7, disguised texts), with several `oracle.py simulate` processes side by side.

    python scripts/run_queue.py --run wave0-primary --model olmo2_13b_local --processes 16 --max-hours 8

Every process asks one study in one pass with the registered settings, so nothing about the questions, the seeds or
the settings differs from one long `simulate` call. It stops by itself after --max-hours and can be started again:
`simulate` skips every reply that is already stored. It also stops when the service keeps failing (three pieces of
work in a row, for example because the credit is used up). When nothing is left to ask it also runs the two registered
checks that need the model itself: the memorisation probe and the drift check (40 stored questions asked again). It only
collects raw replies. It never analyses, prints or summarises an answer. Writes runs/<run>/queue_<model>.json;
"complete": true means nothing is left to ask.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from oracle.config import load_config  # noqa: E402
from oracle.targets import disguised_set, load_targets  # noqa: E402
from oracle.util import RUNS_DIR, utc_now, write_json  # noqa: E402

PASSES = {"main": [], "t07": ["--robustness"], "disg": ["--disguised"]}


def drop_cut_lines(rdir: Path) -> int:
    """A program stopped in the middle of writing can leave half a line at the end of a file. Remove it: that
    simulated person is asked again, with the same seed."""
    n = 0
    for f in rdir.glob("**/*.jsonl"):
        lines = f.read_text(encoding="utf-8").splitlines(keepends=True)
        if not lines:
            continue
        try:
            json.loads(lines[-1])
        except ValueError:
            f.write_text("".join(lines[:-1]), encoding="utf-8")
            n += 1
    return n


def replies(rdir: Path, model: str) -> dict[str, int]:
    out = dict.fromkeys(PASSES, 0)
    for f in rdir.glob(f"responses/*/{model}/*.jsonl"):
        if not f.name.endswith(".errors.jsonl"):
            with open(f, encoding="utf-8") as h:
                out[f.stem.split("__")[1] if "__" in f.stem else "main"] += sum(1 for _ in h)
    return out


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--processes", type=int, default=8)
    ap.add_argument("--max-hours", type=float, default=8.0)
    ap.add_argument("--passes", help="which passes, in this order (default: the ones listed for the model)")
    ap.add_argument("--targets-dir", nargs="*", help="other target folders (rehearsals)")
    a = ap.parse_args()
    rdir, t0 = RUNS_DIR / a.run, time.time()
    spec = next(m for m in load_config(only_models=[a.model], model_set="all").models if m.id == a.model)
    passes = a.passes.split(",") if a.passes else spec.passes
    cut = drop_cut_lines(rdir)
    ts = load_targets([Path(d) for d in a.targets_dir] if a.targets_dir else None)
    extra = ["--targets-dir", *a.targets_dir] if a.targets_dir else []
    queue = [(p, t.id) for p in passes for t in (disguised_set(ts)[0] if p == "disg" else ts)]
    logs = rdir / "logs" / "queue"
    logs.mkdir(parents=True, exist_ok=True)
    n_all, before = len(queue), sum(replies(rdir, a.model).values())
    print(f"{n_all} pieces of work; {before} replies already stored; {cut} cut line(s) removed", flush=True)

    running, done, failed, said, bad_in_a_row, tries = {}, [], [], 0.0, 0, Counter()
    while queue or running:
        late, gone = time.time() - t0 > a.max_hours * 3600, bad_in_a_row >= 3
        while queue and len(running) < a.processes and not late and not gone:
            p, tid = queue.pop(0)
            cmd = [sys.executable, str(ROOT / "oracle.py"), "simulate", "--run", a.run, "--model-set", spec.model_set,
                   "--only-models", a.model, "--only-targets", tid, *PASSES[p], *extra]
            with open(logs / f"{a.model}__{p}__{tid}.log", "a") as out:
                running[subprocess.Popen(cmd, cwd=ROOT, stdout=out, stderr=subprocess.STDOUT)] = f"{p}/{tid}"
            tries[f"{p}/{tid}"] += 1
            while not (rdir / "run.json").exists() and len(running) == 1 and next(iter(running)).poll() is None:
                time.sleep(0.5)                      # the first process writes run.json
            time.sleep(0.3)
        if late:
            for q in running:
                q.terminate()
        for q in [q for q in running if q.poll() is not None]:
            piece = running.pop(q)
            if q.returncode == 3 and tries[piece] < 3:            # a few questions met a service error: ask them again
                queue.append(tuple(piece.split("/", 1)))
            else:
                (done if q.returncode == 0 else failed).append(piece)
            bad_in_a_row = 0 if q.returncode in (0, 3) else bad_in_a_row + 1
        if (late or gone) and not running:
            break
        if time.time() - said > 300:
            said, n = time.time(), sum(replies(rdir, a.model).values())
            print(f"{utc_now()} {len(done)} of {n_all} finished, {len(running)} running; {n} replies stored, "
                  f"{(n - before) / max(1.0, time.time() - t0) * 60:.0f} a minute", flush=True)
        time.sleep(1)
    cut = drop_cut_lines(rdir)
    now = replies(rdir, a.model)
    errors = sum(1 for f in rdir.glob(f"responses/*/{a.model}/*.errors.jsonl") for _ in open(f, encoding="utf-8"))
    state = {"utc": utc_now(), "model": a.model, "run": a.run, "replies": now, "pieces_done": len(done),
             "pieces_left": len(queue), "stopped_or_failed": failed, "complete": not queue and not failed,
             "stopped_because": None if not queue and not failed else "time limit" if late else "the service kept failing",
             "replies_a_minute": round((sum(now.values()) - before) / (time.time() - t0) * 60, 1),
             "api_errors_logged": errors, "cut_lines_removed": cut, "hours": round((time.time() - t0) / 3600, 2)}
    if state["complete"]:
        for check in ("probe", "drift-check"):
            with open(logs / f"{a.model}__{check}.log", "a") as out:
                rc = subprocess.run([sys.executable, str(ROOT / "oracle.py"), check, "--run", a.run, "--model-set", spec.model_set,
                                     "--only-models", a.model, *extra], cwd=ROOT, stdout=out, stderr=subprocess.STDOUT).returncode
            state[check] = "done" if rc == 0 else "failed: run this command again"
            state["complete"] = state["complete"] and rc == 0
    write_json(rdir / f"queue_{a.model}.json", state)
    print(json.dumps(state, indent=1), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
