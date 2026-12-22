# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""EXPLORATORY pilot on the known-answer controls only (never targets), on a free Kaggle GPU (D29).

What it does
    1. Clones the registered code at a fixed commit and stops unless `oracle.py status` says MATCHES_PLAN_LOCK.
    2. Installs a fixed Ollama version and pulls the three pinned local models. `simulate` itself refuses a model
       whose digest differs from config/models.yaml.
    3. For each model, runs one `oracle.py simulate` process per control, side by side, all into one run folder.
       Nothing locked is changed: every process keeps the registered settings (30 calls a minute, 2 at a time,
       same seeds, prompts and temperature). Only the number of processes is new, because the timing run of
       2026-12-19 showed the GPU idle most of the time.
    4. Runs scripts/explore_controls.py on the finished run folder, which only analyses and writes the labelled report.

Outputs in /kaggle/working: runs_out/ (raw replies, analysis, report), timing.json, logs/, gpu.csv, ollama_tags.json.
A failed step ends the notebook with an error, so "complete" means every step passed.
"""
import glob
import gzip
import json
import os
import shutil
import subprocess
import sys
import time
import urllib.request

COMMIT = "c835be0"
PLAN = "PLAN-20261218T153402Z"
RUN = "pilot-kaggle-n60"
N_PER_CELL = 60
OLLAMA_VERSION = "0.40.24"          # the version used in the timing run
SLOTS, CONTEXT = "4", "4096"        # parallel requests on the GPU, tokens per request
MAX_HOURS = 2.5                     # stops itself: the weekly GPU allowance is shared with other projects
MODELS = {"llama31_8b_local": "llama3.1:8b-instruct-q8_0",
          "olmo2_13b_local": "olmo2:13b-1124-instruct-q8_0",
          "phi3_medium_local": "phi3:14b-medium-4k-instruct-q8_0"}
W = "/kaggle/working"
PY = sys.executable
T0 = time.time()
TIMING = {"run": RUN, "n_per_cell": N_PER_CELL, "commit": COMMIT, "plan": PLAN, "models": {}}


def sh(cmd: str, check: bool = True) -> int:
    print(f"[{time.time() - T0:6.0f}s] + {cmd}", flush=True)
    rc = subprocess.run(["bash", "-o", "pipefail", "-c", cmd]).returncode
    print(f"[{time.time() - T0:6.0f}s] exit {rc}", flush=True)
    if check and rc:
        sys.exit(f"step failed: {cmd}")
    return rc


def run_shards(model: str, ids: list[str], logs: str) -> list[int]:
    """One `simulate` process per control. The first starts alone, because it writes run.json."""
    procs = []
    for i, tid in enumerate(ids):
        cmd = [PY, "oracle.py", "simulate", "--run", RUN, "--only-models", model, "--only-targets", tid,
               "--limit", str(N_PER_CELL)]
        out = open(f"{logs}/{model}__{tid}.log", "w")
        procs.append(subprocess.Popen(cmd, stdout=out, stderr=subprocess.STDOUT))
        time.sleep(8 if i == 0 else 0.5)
    while any(p.poll() is None for p in procs):
        if time.time() - T0 > MAX_HOURS * 3600:
            for p in procs:
                if p.poll() is None:
                    p.terminate()
            print("STOPPED: time limit reached; finished replies are kept", flush=True)
            break
        time.sleep(3)
    return [p.wait() for p in procs]


def count(model: str) -> dict:
    n = valid = attempts = 0
    for f in glob.glob(f"runs/{RUN}/responses/*/{model}/*.jsonl"):
        if f.endswith(".errors.jsonl"):
            continue
        for line in open(f, encoding="utf-8"):
            r = json.loads(line)
            n, valid, attempts = n + 1, valid + bool(r["valid"]), attempts + r["n_attempts"]
    errors = sum(sum(1 for _ in open(f, encoding="utf-8"))
                 for f in glob.glob(f"runs/{RUN}/responses/*/{model}/*.errors.jsonl"))
    return {"participants": n, "valid": valid, "calls": attempts, "api_errors": errors}


def main() -> None:
    logs = f"{W}/logs"
    os.makedirs(logs, exist_ok=True)
    sh("nvidia-smi")
    sh(f"git clone -q https://github.com/keyur140/Replication-Oracle {W}/repo")
    os.chdir(f"{W}/repo")
    sh(f"git checkout -q {COMMIT} && git log --oneline -1 | tee {W}/commit.txt")
    sh(f"{PY} -m pip install -q -r requirements.txt")
    sh(f"{PY} oracle.py status | tee {W}/plan_status.txt && grep -q 'MATCHES_PLAN_LOCK {PLAN}' {W}/plan_status.txt")
    sh("(apt-get update -qq && apt-get install -y -qq zstd) >/dev/null 2>&1; which zstd")
    sh(f"curl -fsSL https://ollama.com/install.sh | OLLAMA_VERSION={OLLAMA_VERSION} sh")
    env = dict(os.environ, OLLAMA_NUM_PARALLEL=SLOTS, OLLAMA_CONTEXT_LENGTH=CONTEXT, OLLAMA_MAX_LOADED_MODELS="1",
               OLLAMA_KEEP_ALIVE="30m")
    srv = subprocess.Popen(["ollama", "serve"], env=env, stdout=open(f"{W}/ollama_serve.log", "w"),
                           stderr=subprocess.STDOUT)
    gpu = subprocess.Popen(["nvidia-smi", "--query-gpu=timestamp,index,utilization.gpu,memory.used",
                            "--format=csv,noheader", "-l", "10"], stdout=open(f"{W}/gpu.csv", "w"))
    time.sleep(8)
    sh(f"ollama --version | tee {W}/ollama_version.txt")
    sh(f"{PY} -m pip freeze > {W}/pip_freeze.txt")

    sys.path.insert(0, "src")
    from oracle.targets import load_targets
    from oracle.util import TARGETS_DIR
    ids = [t.id for t in load_targets([TARGETS_DIR / "controls"]) if t.role != "target"]
    print(f"{len(ids)} controls: {ids}", flush=True)

    failed = []
    tags = list(MODELS.values())
    sh(f"ollama pull {tags[0]} 2>&1 | tail -1")
    rest = subprocess.Popen(["bash", "-c", " && ".join(f"ollama pull {t} >/dev/null 2>&1" for t in tags[1:])])
    for model, tag in MODELS.items():
        while subprocess.run(["bash", "-c", f"ollama list | grep -q '^{tag} '"]).returncode:
            if rest.poll() not in (None, 0):
                sys.exit(f"pull failed: {tag}")
            time.sleep(3)
        t = time.time()
        urllib.request.urlopen(urllib.request.Request("http://localhost:11434/api/generate", method="POST",
                               data=json.dumps({"model": tag}).encode()), timeout=900).read()      # load, no reply asked
        load_s = time.time() - t
        t = time.time()
        rcs = run_shards(model, ids, logs)
        secs = time.time() - t
        row = {"load_seconds": round(load_s), "seconds": round(secs), "processes": len(ids), "exit_codes": rcs,
               **count(model)}
        row["calls_per_minute"] = round(row["calls"] / secs * 60, 1)
        TIMING["models"][model] = row
        print(json.dumps({model: row}), flush=True)
        json.dump(TIMING, open(f"{W}/timing.json", "w"), indent=1)
        if any(rcs):
            failed.append(model)
            sh(f"tail -n 5 {logs}/{model}__*.log", check=False)
    sh(f"curl -s localhost:11434/api/tags | tee {W}/ollama_tags.json")

    if not failed and sh(f"{PY} scripts/explore_controls.py --models {','.join(MODELS)} --n {N_PER_CELL} --no-proposed "
                         f"--run {RUN} 2>&1 | tee {W}/pilot.log", check=False):
        failed.append("explore_controls")
    srv.terminate()
    gpu.terminate()
    log = open(f"{W}/ollama_serve.log", encoding="utf-8", errors="replace").read()
    TIMING.update(prompts_cut_short=log.count("truncated = 1"), total_seconds=round(time.time() - T0), failed=failed)
    json.dump(TIMING, open(f"{W}/timing.json", "w"), indent=1)
    with gzip.open(f"{W}/ollama_serve.log.gz", "wt") as f:
        f.write(log)
    os.remove(f"{W}/ollama_serve.log")
    shutil.copytree("runs", f"{W}/runs_out")
    os.chdir(W)
    shutil.rmtree(f"{W}/repo")
    print(json.dumps(TIMING, indent=1), flush=True)
    if failed:
        sys.exit(f"failed: {failed}")


if __name__ == "__main__":
    main()
