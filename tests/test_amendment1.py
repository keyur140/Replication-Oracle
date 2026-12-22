# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Amendment 1 (docs/AMENDMENT_1.md): fixed hosts, ten more known-answer
controls, "too few usable controls" counts as not passed, the labelled
ungated forecast set, the cap on d, and the corrected budget."""
import copy
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from oracle import stats as S  # noqa: E402
from oracle.analyze import analyze, apply_quality  # noqa: E402
from oracle.backends import OpenAICompatibleBackend  # noqa: E402
from oracle.config import load_config  # noqa: E402
from oracle.guards import scan_target  # noqa: E402
from oracle.registry import freeze  # noqa: E402
from oracle.score import score  # noqa: E402
from oracle.simulate import responses_path, simulate  # noqa: E402
from oracle.targets import load_targets  # noqa: E402
from oracle.util import append_jsonl, read_json  # noqa: E402
from oracle.verification import layer1_hosts, layer2_analysis  # noqa: E402

STYLES = ["first_person_persona", "interview_profile", "minimal_no_persona"]


# ------------------------------------------------------------------ controls
def test_twenty_known_answer_controls():
    ts = [t for t in load_targets([ROOT / "targets" / "controls"])]
    assert len(ts) == 20 and all(t.raw.get("known_human_effect_d") is not None for t in ts)
    ml2 = [t for t in ts if "_ml2_" in t.id]
    assert len(ml2) == 10
    for t in ml2:
        assert "Many Labs 2" in t.raw["known_effect_source"] and "osf.io" in t.raw["materials_source"]
        assert t.raw["materials_status"].startswith("VERBATIM")
        assert scan_target(t, STYLES, 20261025) == []
    # the new ones span no effect to a very large one, and at least three did not replicate
    ds = [t.raw["known_human_effect_d"] for t in ml2]
    assert min(ds) < 0 and max(ds) > 1.5 and sum(abs(d) < 0.15 for d in ds) >= 3


def test_controls_never_come_from_a_target_paper():
    def key(t):
        c = t.raw["original"]["citation"]
        return c.split(",")[0].strip().lower(), "".join(ch for ch in c.split("(")[1][:4] if ch.isdigit())
    ts = load_targets()
    targets = {key(t) for t in ts if t.role == "target"}
    assert not targets & {key(t) for t in ts if "_ml2_" in t.id}


# ---------------------------------------------------------------------- gate
def _cells(d_by_control, model="m", n_cells=3):
    rows = []
    for cid, d in d_by_control.items():
        for s in STYLES[:n_cells]:
            rows.append({"target_id": cid, "model_id": model, "style": s, "ok": True, "parse_fail_rate": 0.0,
                         "modal_share_min": 0.5, "d": d, "se": 0.1, "p": 0.01})
    return pd.DataFrame(rows)


def test_too_few_usable_controls_drops_the_model_but_not_from_the_ungated_set():
    cfg = load_config()
    ctrl = load_targets([ROOT / "targets" / "controls"])
    nine = {t.id: t.raw["known_human_effect_d"] for t in ctrl[:9]}           # a perfect ranking, but only 9 controls
    cells, controls = apply_quality(cfg, _cells(nine), ctrl)
    k = controls.attrs["known_answer"].iloc[0]
    assert k.k_controls == 9 and not k.passed
    assert (cells.excluded == "failed_known_answer_gate").all()
    assert (cells.excluded_ungated == "").all()
    ten = {t.id: t.raw["known_human_effect_d"] for t in ctrl[:10]}
    cells, controls = apply_quality(cfg, _cells(ten), ctrl)
    assert controls.attrs["known_answer"].iloc[0].passed and (cells.excluded == "").all()


def test_bad_cells_stay_out_of_the_ungated_set_too():
    cfg = load_config()
    ctrl = load_targets([ROOT / "targets" / "controls"])
    c = _cells({t.id: 0.2 for t in ctrl})
    c.loc[0, "parse_fail_rate"] = 0.5
    c.loc[1, "modal_share_min"] = 1.0
    cells, _ = apply_quality(cfg, c, ctrl)
    assert cells.excluded_ungated.tolist()[:3] == ["parse_failure_rate", "answer_collapse", ""]


# ------------------------------------------------------------------------- d
def test_near_zero_spread_is_capped_like_zero_spread():
    rng = np.random.default_rng(1)
    a, b = 8 + rng.normal(0, 1e-3, 60), 5 + rng.normal(0, 1e-3, 60)
    j = 1 - 3 / (4 * 120 - 9)
    assert S.between_continuous(a, b).d == pytest.approx(10 * j)
    assert S.between_continuous(b, a).d == pytest.approx(-10 * j)
    assert S.between_continuous(np.full(60, 8.0), np.full(60, 5.0)).d == pytest.approx(10 * j)     # unchanged
    assert S.within(a - b, 8.0, 5.0).d == pytest.approx(10.0)
    x, y = rng.normal(0.5, 1, 200), rng.normal(0, 1, 200)                                            # ordinary data: untouched
    sp = np.sqrt((x.var(ddof=1) + y.var(ddof=1)) / 2)
    assert S.between_continuous(x, y).d == pytest.approx((x.mean() - y.mean()) / sp * (1 - 3 / (4 * 400 - 9)))


# ---------------------------------------------------------------------- host
class _Reply:
    status_code = 200
    headers: dict = {}

    def json(self):
        return {"choices": [{"message": {"content": '{"answer": 3}'}}], "model": "x", "provider": "Parasail", "usage": {}}


def test_hosted_models_ask_one_fixed_host_and_store_its_name(monkeypatch):
    for m in load_config(model_set="all").enabled_models():
        if m.extra.get("provider") != "openrouter":
            continue
        want = m.extra["request_overrides"]["provider"]
        assert len(want["only"]) == 1 and want["allow_fallbacks"] is False and m.extra["host_name"]
        b = OpenAICompatibleBackend(m)
        b.limiter.interval = 0
        sent = {}
        monkeypatch.setattr(b.session, "post", lambda url, headers, data, timeout: sent.update(json.loads(data)) or _Reply())
        c = b.complete([{"role": "user", "content": "hi"}], seed=1, temperature=1.0, top_p=1.0, max_tokens=5)
        assert sent["provider"] == want and c.host == "Parasail"


def test_a_reply_from_another_host_fails_verification(tmp_path):
    cfg = load_config(only_models=["llama33_70b"])
    t = load_targets([ROOT / "targets" / "controls"])[:1]
    p = responses_path(tmp_path, t[0].id, "llama33_70b", STYLES[0])
    append_jsonl(p, {"attempts": [{"host": None, "error": "HTTP 503"}, {"host": "Parasail", "error": None}]})
    assert layer1_hosts(cfg, t, tmp_path)["passed"]
    append_jsonl(p, {"attempts": [{"host": "Groq", "error": None}]})
    assert not layer1_hosts(cfg, t, tmp_path)["passed"]


# ------------------------------------------------------ one run, several computers
def test_replies_of_several_computers_are_merged_and_never_mixed_up(tmp_path):
    sys.path.insert(0, str(ROOT / "scripts"))
    from merge_runs import merge

    def computer(name, model, lines, commit="c1"):
        d = tmp_path / name / "wave0"
        p = d / "responses" / "T1" / model / "minimal.jsonl"
        p.parent.mkdir(parents=True)
        p.write_text("".join(f'{{"index": {i}}}\n' for i in range(lines)))
        (d / "run.json").write_text(json.dumps({"run_id": "wave0", "config_sha256": {"m": "x"}, "environment": {"git_commit": commit}}))
        (d / "commands.jsonl").write_text("{}\n")
        return d
    runs = tmp_path / "runs"
    n = merge("wave0", [computer("a", "m1", 3), computer("b", "m2", 2)], runs)
    assert n["copied"] == 2 and (runs / "wave0" / "machines" / "merged_from.json").exists()
    merge("wave0", [computer("a_later", "m1", 5)], runs)                       # a later session of the same model
    merge("wave0", [computer("a_again", "m1", 4)], runs)                       # an older copy changes nothing
    assert len((runs / "wave0/responses/T1/m1/minimal.jsonl").read_text().splitlines()) == 5
    bad = computer("c", "m1", 6)
    (bad / "responses/T1/m1/minimal.jsonl").write_text('{"index": 9}\n')
    with pytest.raises(SystemExit, match="two different files"):
        merge("wave0", [bad], runs)
    with pytest.raises(SystemExit, match="code version"):
        merge("wave0", [computer("d", "m3", 1, commit="c2")], runs)


# ------------------------------------------------- the ungated set, end to end
def test_ungated_set_is_frozen_and_scored_when_no_model_passes(tmp_path, monkeypatch):
    """The mock model sees far fewer than ten controls, so it does not pass: no primary forecast,
    but the labelled secondary set exists, is frozen, verified and scored."""
    from oracle import registry
    cfg = load_config(only_models=["mock"])
    cfg.raw["scoring"]["bootstrap_reps"] = 50
    ts = load_targets([ROOT / "targets" / "demo"])
    rdir = tmp_path / "run"
    simulate(cfg, ts, rdir, limit_per_cell=40)
    analyze(cfg, ts, rdir)
    adir = rdir / "analysis" / "primary"
    p, u = pd.read_csv(adir / "predictions.csv"), pd.read_csv(adir / "predictions_ungated.csv")
    tg = p.role == "target"
    assert p[tg].p_replicate.isna().all() and u[u.role == "target"].p_replicate.notna().all()
    assert all(c["passed"] for c in layer2_analysis(cfg, ts, adir, ungated=True))
    monkeypatch.setattr(registry, "REGISTRY_DIR", tmp_path / "registry")
    monkeypatch.setattr(registry, "iter_files", lambda root, pats: [])
    monkeypatch.setattr(registry, "ROOT", tmp_path)
    fdir = freeze(cfg, rdir, [""], dry_run=True)
    assert (fdir / "predictions_ungated.csv").exists()
    assert "predictions_ungated.csv" in (fdir / "MANIFEST.sha256").read_text()
    oc = pd.read_csv(ROOT / "targets" / "demo" / "demo_outcomes.csv")
    oc["date_public"] = "2099-01-01"
    oc.to_csv(tmp_path / "oc.csv", index=False)
    monkeypatch.setattr("oracle.score.verify", lambda f: {"verified": True, "files_ok": 0})
    out = tmp_path / "scores"
    res = score(cfg, fdir, tmp_path / "oc.csv", ts, out, interim_tests=True)
    ung = read_json(out / "ungated_forecast_set.json")
    assert ung["label"].startswith("SECONDARY") and ung["n"] >= 10
    assert ung["silicon_ungated"]["n"] == ung["n"] == res["ungated_forecast_set"]["n"]
    assert res["H1_incremental_validity"].get("n", 0) == 0          # nothing entered the main test


# ------------------------------------------------------ passes, budget, and a service that fails
def test_primary_models_answer_three_passes_and_robustness_models_one():
    ms = load_config(model_set="all").enabled_models()
    assert {tuple(m.passes) for m in ms if m.model_set == "primary"} == {("main", "t07", "disg")}
    assert {tuple(m.passes) for m in ms if m.model_set == "robustness"} == {("main",)}
    assert {m.extra["provider"] for m in ms if m.model_set == "robustness"} == {"openrouter"}


def test_budget_counts_each_models_own_passes():
    r = subprocess.run([sys.executable, "oracle.py", "budget", "--model-set", "all"], cwd=ROOT, capture_output=True,
                       text=True, timeout=110)
    lines = {ln.split()[0]: ln for ln in r.stdout.splitlines() if "calls ~" in ln}
    assert "main+t07+disg: calls ~147,884" in lines["llama33_70b"] and "cost ~$" in lines["llama33_70b"]
    assert " main: calls ~36,342" in lines["qwen_open"] and "Paid models together" in r.stdout


def _backend_with(monkeypatch, bodies):
    m = load_config(only_models=["llama33_70b"]).enabled_models()[0]
    b = OpenAICompatibleBackend(m, max_retries=3)
    b.limiter.interval = 0
    monkeypatch.setattr("oracle.backends.time.sleep", lambda s: None)

    class R(_Reply):
        def json(self):
            return bodies.pop(0) if len(bodies) > 1 else bodies[0]
    monkeypatch.setattr(b.session, "post", lambda *a, **k: R())
    return b


def test_an_error_inside_a_normal_reply_is_not_an_unreadable_answer(monkeypatch):
    ask = dict(seed=1, temperature=1.0, top_p=1.0, max_tokens=5)
    bad = {"error": {"message": "Upstream error", "code": 502}, "user_id": "user_abc"}
    b = _backend_with(monkeypatch, [bad, {"choices": [{"finish_reason": "error", "message": {"content": ""}}]}, _Reply().json()])
    c = b.complete([], **ask)
    assert c.error is None and c.text == '{"answer": 3}'            # asked again until the host answered
    c = _backend_with(monkeypatch, [bad]).complete([], **ask)
    assert c.text == "" and "Upstream error" in c.error
    c = _backend_with(monkeypatch, [{"error": {"message": "x", "user_id": "user_abc"}}]).complete([], **ask)
    assert "user_abc" not in c.error                                # the account id never reaches the stored files


def test_simulate_stops_when_the_service_keeps_failing_and_continues_later(tmp_path, monkeypatch):
    from oracle import simulate as sim
    cfg = load_config(only_models=["mock"])
    t = load_targets([ROOT / "targets" / "controls"])[:1]
    real, calls = sim.make_backend, []

    class Down:
        def complete(self, *a, **k):
            calls.append(1)
            return sim_completion(error="HTTP 402: no credit left")
    from oracle.backends import Completion

    def sim_completion(error):
        return Completion(text="", model_reported="", fingerprint=None, latency_s=0.0, usage={}, error=error)
    monkeypatch.setattr(sim, "make_backend", lambda *a, **k: Down())
    with pytest.raises(SystemExit, match="20 service errors in a row.*no credit left"):
        simulate(cfg, t, tmp_path)
    assert 20 <= len(calls) <= 24                                   # not hundreds of refused calls
    assert not list(tmp_path.glob("responses/*/mock/minimal_no_persona.jsonl"))
    monkeypatch.setattr(sim, "make_backend", real)
    s = simulate(cfg, t, tmp_path, limit_per_cell=30)
    assert all(v["new"] == 30 and not v["api_errors"] for v in s.values())
