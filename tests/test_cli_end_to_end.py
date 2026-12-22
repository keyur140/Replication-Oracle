# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""The real command line, start to finish, in a copy of the package with the fake model and the demo studies:
simulate, analyze, verify-run, freeze, score, score again. After a freeze nothing may touch the frozen files."""
import csv
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def test_scoring_through_the_command_line_leaves_the_frozen_run_untouched(tmp_path):
    pkg = tmp_path / "pkg"
    pkg.mkdir()
    for d in ("src", "config"):
        shutil.copytree(ROOT / d, pkg / d, ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(ROOT / "targets" / "demo", pkg / "targets" / "demo")
    shutil.copy(ROOT / "oracle.py", pkg)

    def run(*args):
        r = subprocess.run([sys.executable, "oracle.py", *args], cwd=pkg, capture_output=True, text=True, timeout=100)
        assert r.returncode == 0, f"{args}: {r.stdout[-800:]}{r.stderr[-800:]}"
        return r.stdout
    demo = ["--only-models", "mock", "--targets-dir", "targets/demo"]
    run("simulate", "--run", "r", *demo, "--limit", "40")
    run("analyze", "--run", "r", *demo)
    run("verify-run", "--run", "r", *demo)
    run("freeze", "--run", "r", "--only-models", "mock", "--dry-run")
    fdir = next((pkg / "registry").glob("DRYRUN-freeze-*"))
    rows = list(csv.DictReader(open(pkg / "targets" / "demo" / "demo_outcomes.csv", encoding="utf-8")))
    with open(tmp_path / "oc.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows({**r, "date_public": "2099-01-01"} for r in rows)
    for _ in range(2):                                   # `score` once refused its own freeze: it had written into the run
        run("score", "--freeze", str(fdir.relative_to(pkg)), "--outcomes", str(tmp_path / "oc.csv"), *demo)
        assert json.loads(run("verify", str(fdir.relative_to(pkg))))["verified"]


def test_commands_after_a_real_freeze_are_logged_beside_the_frozen_files(tmp_path, monkeypatch):
    sys.path.insert(0, str(ROOT / "src"))
    from oracle import runlog
    from oracle.config import load_config
    monkeypatch.setattr(runlog, "ROOT", tmp_path)
    monkeypatch.setattr(runlog, "RUNS_DIR", tmp_path / "runs")
    cfg = load_config(only_models=["mock"])
    rdir = runlog.open_run("r", cfg, "simulate", {})
    before = (rdir / "commands.jsonl").read_bytes()
    (tmp_path / "registry" / "freeze-20270101T000000Z").mkdir(parents=True)
    (tmp_path / "registry" / "freeze-20270101T000000Z" / "freeze.json").write_text('{"run_id": "r"}')
    runlog.open_run("r", cfg, "verify-run", {})
    assert (rdir / "commands.jsonl").read_bytes() == before
    assert "verify-run" in (rdir / "after_freeze" / "commands.jsonl").read_text()
