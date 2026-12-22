# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""The registered run of one local model on a free Kaggle GPU (step 2, D29), in as many sessions as it needs.

What it does
    1. Clones the registered code at a fixed commit and stops unless `oracle.py status` says MATCHES_PLAN_LOCK for
       the plan named below.
    2. Copies in the replies of earlier sessions, if they are attached (kernel output `runs_out/`), so nothing is
       asked twice.
    3. Installs a fixed Ollama version and pulls the pinned model; `simulate` refuses a different digest. A model that
       fits on one of the two GPUs gets one Ollama server per GPU, behind one local address (SERVERS = 2); a bigger
       one is split over both GPUs by Ollama itself (SERVERS = 1).
    4. Runs scripts/run_queue.py, which stops by itself before the session limit and can be continued.

It only collects raw replies. It never analyses, prints or summarises an answer, so nobody sees a forecast before
all models are finished and the forecasts are locked. Output: runs_out/ (raw replies) and state.json.
"""
import gzip
import http.client
import json
import os
import shutil
import subprocess
import sys
import threading
import time
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

COMMIT = "@@COMMIT@@"
PLAN = "@@PLAN@@"
MODEL, OLLAMA_TAG = "@@MODEL@@", "@@TAG@@"
RUN = "wave0-primary"
OLLAMA_VERSION = "0.40.24"             # the version used in the pilots
SERVERS = int("@@SERVERS@@")           # 1 = model split over both GPUs, 2 = one full copy on each GPU
SLOTS, CONTEXT = "@@SLOTS@@", "2048"   # parallel requests per server; tokens per request: the longest question of the
#                                        study is about 640 tokens and an answer may have 1,024, so nothing is cut
PROCESSES = "@@PROCESSES@@"            # studies asked side by side; each keeps to 30 calls a minute
MAX_HOURS = "@@HOURS@@"
W, PY, T0 = Path("/kaggle/working"), sys.executable, time.time()


def sh(cmd: str) -> None:
    print(f"[{time.time() - T0:6.0f}s] + {cmd}", flush=True)
    rc = subprocess.run(["bash", "-o", "pipefail", "-c", cmd]).returncode
    if rc:
        sys.exit(f"step failed ({rc}): {cmd}")


def balance(port: int, backends: list[int]) -> None:
    """One local address for several Ollama servers. Every client connection stays with the server that had the
    fewest connections when it opened, so all questions of one study go to the same copy of the model and its
    cached prompt can be reused. It passes every request and reply through unchanged."""
    lock, load = threading.Lock(), dict.fromkeys(backends, 0)

    class Pass(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def setup(self):
            super().setup()
            with lock:
                self.to = min(load, key=load.get)
                load[self.to] += 1
            self.up = http.client.HTTPConnection("127.0.0.1", self.to, timeout=600)

        def finish(self):
            with lock:
                load[self.to] -= 1
            self.up.close()
            super().finish()

        def forward(self):
            body = self.rfile.read(int(self.headers.get("Content-Length") or 0))
            try:
                self.up.request(self.command, self.path, body, {"Content-Type": "application/json"})
                r = self.up.getresponse()
                status, kind, data = r.status, r.getheader("Content-Type") or "application/json", r.read()
            except (OSError, http.client.HTTPException) as e:
                self.up.close()                       # opened again by the next request; `simulate` retries a 502
                status, kind, data = 502, "text/plain", str(e).encode()
            self.send_response(status)
            self.send_header("Content-Type", kind)
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        do_GET = do_POST = forward

        def log_message(self, *args):
            pass

    threading.Thread(target=ThreadingHTTPServer(("127.0.0.1", port), Pass).serve_forever, daemon=True).start()


def main() -> None:
    sh("nvidia-smi")
    sh(f"git clone -q https://github.com/keyur140/Replication-Oracle {W}/repo")
    os.chdir(W / "repo")
    sh(f"git checkout -q {COMMIT} && git log --oneline -1 | tee {W}/commit.txt")
    sh(f"{PY} -m pip install -q -r requirements.txt")
    sh(f"{PY} oracle.py status | tee {W}/plan_status.txt && grep -q 'MATCHES_PLAN_LOCK {PLAN}' {W}/plan_status.txt")
    earlier = sorted(Path("/kaggle/input").glob(f"**/runs_out/{RUN}"))
    for e in earlier:
        shutil.copytree(e, f"runs/{RUN}", dirs_exist_ok=True)
    print("earlier sessions:", [str(e) for e in earlier], flush=True)

    sh("(apt-get update -qq && apt-get install -y -qq zstd) >/dev/null 2>&1; which zstd")
    sh(f"curl -fsSL https://ollama.com/install.sh | OLLAMA_VERSION={OLLAMA_VERSION} sh >/dev/null 2>&1")
    gpu = subprocess.Popen(["nvidia-smi", "--query-gpu=timestamp,index,utilization.gpu,memory.used",
                            "--format=csv,noheader", "-l", "60"], stdout=open(W / "gpu.csv", "w"))
    ports = [11434] if SERVERS == 1 else [11435 + i for i in range(SERVERS)]
    servers = []
    for i, port in enumerate(ports):
        env = dict(os.environ, OLLAMA_HOST=f"127.0.0.1:{port}", OLLAMA_NUM_PARALLEL=SLOTS, OLLAMA_CONTEXT_LENGTH=CONTEXT,
                   OLLAMA_MAX_LOADED_MODELS="1", OLLAMA_KEEP_ALIVE="24h")
        if SERVERS > 1:
            env["CUDA_VISIBLE_DEVICES"] = str(i)
        servers.append(subprocess.Popen(["ollama", "serve"], env=env, stdout=open(W / f"ollama_serve_{i}.log", "w"),
                                        stderr=subprocess.STDOUT))
        time.sleep(8)
        if i == 0:
            sh(f"ollama --version | tee {W}/ollama_version.txt; {PY} -m pip freeze > {W}/pip_freeze.txt")
            sh(f"OLLAMA_HOST=127.0.0.1:{port} ollama pull {OLLAMA_TAG} 2>&1 | tail -1")
        urllib.request.urlopen(urllib.request.Request(f"http://127.0.0.1:{port}/api/generate", method="POST",
                               data=json.dumps({"model": OLLAMA_TAG}).encode()), timeout=900).read()      # load only
    if SERVERS > 1:
        balance(11434, ports)
    sh(f"curl -s localhost:11434/api/tags | tee {W}/ollama_tags.json; nvidia-smi")

    sh(f"{PY} scripts/run_queue.py --run {RUN} --model {MODEL} --processes {PROCESSES} --max-hours {MAX_HOURS}")
    for q in [*servers, gpu]:
        q.terminate()
    log = "".join((W / f"ollama_serve_{i}.log").read_text(encoding="utf-8", errors="replace") for i in range(SERVERS))
    state = json.loads(Path(f"runs/{RUN}/queue_{MODEL}.json").read_text(encoding="utf-8"))
    state.update(commit=COMMIT, plan=PLAN, prompts_cut_short=log.count("truncated = 1"))
    (W / "state.json").write_text(json.dumps(state, indent=1), encoding="utf-8")
    with gzip.open(W / "ollama_serve.log.gz", "wt") as f:
        f.write(log)
    for i in range(SERVERS):
        (W / f"ollama_serve_{i}.log").unlink()
    shutil.copytree("runs", W / "runs_out")
    os.chdir(W)
    shutil.rmtree(W / "repo")


if __name__ == "__main__":
    main()
