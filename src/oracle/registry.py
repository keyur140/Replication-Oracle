# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Freeze predictions with SHA-256 so nothing can change unseen later.

`freeze` creates registry/<freeze_id>/ containing:
  predictions_<tag>.csv   the forecasts (what gets scored)
  MANIFEST.sha256         sha256 of every input/output file, in the
                          standard `sha256sum` format
  ROOT_HASH.txt           sha256 of MANIFEST.sha256: one 64-char value
                          that fingerprints the whole study state
  bundle.tar.gz           every hashed file, for upload to OSF
  freeze.json             metadata and the checks that were run
  OSF_UPLOAD.md           step-by-step upload instructions

Anyone can later check that nothing changed:
  python oracle.py verify registry/<freeze_id>
or with standard tools:
  sha256sum -c MANIFEST.sha256      (run from the repository root)
"""

from __future__ import annotations

import io
import logging
import shutil
import tarfile
from pathlib import Path

import pandas as pd

from . import AUTHOR
from .config import StudyConfig
from .util import REGISTRY_DIR, ROOT, iter_files, sha256_file, sha256_text, utc_now, write_json

log = logging.getLogger("oracle")

CODE_PATTERNS = ["config/*.yaml", "targets/specs/*.yaml", "targets/controls/*.yaml", "targets/disguises/*.yaml",
                 "src/oracle/*.py", "oracle.py", "requirements.txt", "requirements.lock",
                 "Dockerfile", "scripts/*.py", "docs/*.md", "README.md"]
RUN_PATTERNS = ["run.json", "commands.jsonl", "responses/**/*.jsonl", "probe/*.jsonl",
                "analysis/**/*.csv", "analysis/**/*.json", "verification/*.json", "drift/*.json",
                "machines/**/*.json", "machines/**/*.jsonl"]


def preflight(cfg: StudyConfig, dry_run: bool, check_local: bool = True) -> list[str]:
    problems = []
    for m in cfg.enabled_models():
        if m.is_mock:
            problems.append(f"model {m.id} is the MOCK backend (fake data)")
        if not m.is_pinned:
            problems.append(f"model {m.id} has no pinned revision (set `revision` in models.yaml)")
        elif m.needs_local_digest and not dry_run and check_local:
            from .simulate import local_digest
            got = local_digest(m)
            if got is None or not got.replace("sha256:", "").startswith(m.revision.replace("sha256:", "")):
                problems.append(f"model {m.id}: installed digest {got} does not match pinned {m.revision}")
    gate = cfg.quality.get("known_answer_gate") or {}
    if gate.get("enabled"):
        from .targets import load_targets
        try:
            k = sum(1 for t in load_targets() if t.role != "target" and t.raw.get("known_human_effect_d") is not None)
        except Exception as ex:  # noqa: BLE001
            k, _ = 0, ex
        if k < int(gate.get("min_controls", 6)):
            problems.append(f"known-answer gate needs >= {gate.get('min_controls', 6)} controls with "
                            f"known_human_effect_d; found {k} (see targets/controls/CANDIDATES.md)")
    try:
        from .guards import disguise_checks
        from .targets import load_targets
        for t in load_targets():
            if t.role != "target":
                continue
            for r in disguise_checks(t, cfg.prompt_styles, cfg.master_seed):
                if r["status"] == "FAIL" or (r["check"].startswith("D6") and r["status"] != "PASS"
                                             and (t.raw.get("disguise") or {}).get("status") == "DRAFT"):
                    problems.append(f"disguise of {t.id}: {r['check']} ({r['detail'] or r['status']})")
    except ValueError as ex:
        problems.append(f"targets do not load: {ex}")
    if dry_run:
        for p in problems:
            log.warning("DRY RUN, allowed: %s", p)
        return []
    return problems


# ---------------------------------------------------------------------------
# Plan lock (D29): the plan, code, configuration, targets and documents are
# fingerprinted and registered BEFORE any model is run on a target. The
# forecast freeze later refuses to run if any locked file changed.
PLAN_PATTERNS = CODE_PATTERNS + ["src/oracle/**/*.py", "scripts/**/*.py", "tests/*.py", "targets/TEMPLATE.yaml",
                                 "targets/demo/*", "screening/*.csv", "screening/*.json", "outcomes/*.md",
                                 "CITATION.cff", "LICENSE", "NOTICE.md", "COMMERCIAL.md", "REPRODUCE.md",
                                 "Makefile", "requirements.txt", "docs/img/*.png", "tools/*.py"]


def latest_plan_lock() -> Path | None:
    locks = sorted(p for p in REGISTRY_DIR.glob("PLAN-*") if (p / "plan.json").exists())
    return locks[-1] if locks else None


def lock_plan(cfg_all: StudyConfig, note: str = "", dry_run: bool = False) -> Path:
    """Fingerprint the registered plan without forecasts. `cfg_all` should hold
    both model sets (load_config(model_set="all")); local models need not be
    installed yet, their pinned digests are checked when they run."""
    problems = preflight(cfg_all, dry_run, check_local=False)
    if problems:
        raise SystemExit("Refusing to lock the plan:\n  - " + "\n  - ".join(problems))
    pid = f"{'DRYRUN-' if dry_run else ''}PLAN-{utc_now().replace(':', '').replace('-', '')}"
    out = REGISTRY_DIR / pid
    out.mkdir(parents=True, exist_ok=False)
    files = sorted(set(f for f in iter_files(ROOT, PLAN_PATTERNS) if "__pycache__" not in f.parts))
    lines = [f"{sha256_file(p)}  {p.relative_to(ROOT).as_posix()}" for p in files]
    manifest = "\n".join(lines) + "\n"
    (out / "MANIFEST.sha256").write_text(manifest, encoding="utf-8")
    root_hash = sha256_text(manifest)
    (out / "ROOT_HASH.txt").write_text(root_hash + "\n", encoding="utf-8")
    with tarfile.open(out / "bundle.tar.gz", "w:gz") as tar:
        for p in files:
            tar.add(p, arcname=p.relative_to(ROOT).as_posix())
    from . import __version__
    meta = {"plan_id": pid, "utc": utc_now(), "dry_run": dry_run, "note": note, "author": AUTHOR,
            "version": __version__, "n_files_hashed": len(files), "root_hash_sha256": root_hash,
            "bundle_sha256": sha256_file(out / "bundle.tar.gz"),
            "models": [{"id": m.id, "set": m.model_set, "model_name": m.model_name, "revision": m.revision,
                        "training_cutoff": m.training_cutoff} for m in cfg_all.enabled_models()],
            "master_seed": cfg_all.master_seed}
    write_json(out / "plan.json", meta)
    log.info("PLAN LOCKED %s  root hash %s", pid, root_hash)
    return out


def plan_changes(plan_dir: Path) -> list[str]:
    """Locked plan files that changed or disappeared since the lock."""
    v = verify(plan_dir)
    return [f"changed: {f}" for f in v["files_changed"]] + [f"missing: {f}" for f in v["files_missing"]] + \
        ([] if v["root_hash_ok"] else ["MANIFEST.sha256 does not match ROOT_HASH.txt"])


def freeze(cfg: StudyConfig, rdir: Path, tags: list[str], dry_run: bool = False,
           note: str = "") -> Path:
    problems = preflight(cfg, dry_run)
    plan = None if dry_run else latest_plan_lock()
    if plan is not None:
        ch = plan_changes(plan)
        if ch:
            problems.append(f"the registered plan {plan.name} changed since it was locked (log a deviation and "
                            f"re-lock, or restore the files): " + "; ".join(ch[:10]))
    if problems:
        raise SystemExit("Refusing to freeze:\n  - " + "\n  - ".join(problems) +
                         "\nFix these, or use --dry-run for a practice freeze (never upload a dry run).")
    fid = f"{'DRYRUN-' if dry_run else ''}freeze-{utc_now().replace(':', '').replace('-', '')}"
    out = REGISTRY_DIR / fid
    out.mkdir(parents=True, exist_ok=False)

    # copy predictions to the registry folder
    pred_files = []
    for tag in tags:
        src = rdir / "analysis" / (tag or "primary") / "predictions.csv"
        if not src.exists():
            raise SystemExit(f"missing {src}: run `analyze` (tag={tag or 'primary'}) first")
        dst = out / f"predictions_{tag or 'primary'}.csv"
        df = pd.read_csv(src)
        df.insert(0, "freeze_id", fid)
        df.to_csv(dst, index=False)
        pred_files.append(dst)
    # all models, whether or not they passed the model checks: labelled secondary set (Amendment 1)
    ung = rdir / "analysis" / "primary" / "predictions_ungated.csv"
    if ung.exists():
        df = pd.read_csv(ung)
        df.insert(0, "freeze_id", fid)
        df.to_csv(out / "predictions_ungated.csv", index=False)
        pred_files.append(out / "predictions_ungated.csv")

    files = iter_files(ROOT, CODE_PATTERNS) + iter_files(rdir, RUN_PATTERNS) + pred_files
    files = sorted(set(files))
    lines = [f"{sha256_file(p)}  {p.relative_to(ROOT).as_posix()}" for p in files]
    manifest = "\n".join(lines) + "\n"
    (out / "MANIFEST.sha256").write_text(manifest, encoding="utf-8")
    root_hash = sha256_text(manifest)
    (out / "ROOT_HASH.txt").write_text(root_hash + "\n", encoding="utf-8")

    with tarfile.open(out / "bundle.tar.gz", "w:gz") as tar:
        for p in files:
            tar.add(p, arcname=p.relative_to(ROOT).as_posix())
        data = manifest.encode()
        ti = tarfile.TarInfo("MANIFEST.sha256")
        ti.size = len(data)
        tar.addfile(ti, io.BytesIO(data))
    bundle_hash = sha256_file(out / "bundle.tar.gz")

    meta = {
        "freeze_id": fid, "utc": utc_now(), "dry_run": dry_run, "note": note, "author": AUTHOR,
        "run_id": rdir.name, "tags": tags or ["primary"], "n_files_hashed": len(files),
        "root_hash_sha256": root_hash, "bundle_sha256": bundle_hash,
        "models": [{"id": m.id, "model_name": m.model_name, "revision": m.revision,
                    "training_cutoff": m.training_cutoff} for m in cfg.enabled_models()],
        "model_set": cfg.model_set,
        "latest_training_cutoff": cfg.latest_cutoff(),
        "plan_lock": (plan.name if plan is not None else None),
        "plan_root_hash_sha256": ((plan / "ROOT_HASH.txt").read_text().strip() if plan is not None else None),
    }
    write_json(out / "freeze.json", meta)
    (out / "OSF_UPLOAD.md").write_text(_osf_instructions(meta), encoding="utf-8")
    log.info("FROZEN %s  root hash %s", fid, root_hash)
    return out


def _osf_instructions(meta: dict) -> str:
    dr = "\n> **DRY RUN. Do not upload this freeze. It used fake or unpinned models.**\n" if meta["dry_run"] else ""
    return f"""# Upload this freeze to OSF
{dr}
Freeze: `{meta['freeze_id']}`  (created {meta['utc']})

{meta['author']['name']} · ORCID {meta['author']['orcid']}
{'; '.join(meta['author']['affiliations'])}
{meta['author']['note']}

**Root hash (SHA-256):** `{meta['root_hash_sha256']}`
**Bundle hash (SHA-256):** `{meta['bundle_sha256']}`

1. Open the study's OSF project, then **Files > OSF Storage**. Make a folder named `{meta['freeze_id']}`.
2. Upload: `predictions_*.csv`, `MANIFEST.sha256`, `ROOT_HASH.txt`, `freeze.json`, `bundle.tar.gz`.
3. Go to **Registrations > New registration** and pick the template used in `docs/PREREGISTRATION_OSF.md`.
   Paste the root hash into the registration text, in the "Other" or "Hypotheses" field, as:
   `Prediction set root hash (SHA-256): {meta['root_hash_sha256']}`
4. Submit the registration. OSF freezes the files and adds its own timestamp. Do **not** embargo
   it past the earliest expected replication report date, or the "in advance" claim can't be checked.
5. Optional extra proof: `pip install opentimestamps-client && ots stamp ROOT_HASH.txt`
   anchors the hash in the Bitcoin blockchain for free. Upload the `.ots` file too.
6. Write the registration date shown on the OSF page (YYYY-MM-DD) into
   `registry/{meta['freeze_id']}/OSF_REGISTERED_DATE.txt`. The wave's lock date is the later of
   the freeze date and this date (PROTOCOL 5.5): a live outcome dated on or before it is flagged.
7. Write the OSF registration DOI into `registry/{meta['freeze_id']}/OSF_DOI.txt` (this file is
   not hashed, so adding it later is fine).

To verify later: `python oracle.py verify registry/{meta['freeze_id']}`
"""


def verify(freeze_dir: Path, base: Path | None = None) -> dict:
    """Recompute every hash in MANIFEST.sha256 against the files under `base`
    (repository root by default, or a folder where bundle.tar.gz was extracted)."""
    base = base or ROOT
    manifest = (freeze_dir / "MANIFEST.sha256").read_text(encoding="utf-8")
    root_expected = (freeze_dir / "ROOT_HASH.txt").read_text(encoding="utf-8").strip()
    root_ok = sha256_text(manifest) == root_expected
    bad, missing, ok = [], [], 0
    for line in manifest.strip().splitlines():
        h, rel = line.split("  ", 1)
        p = base / rel
        if not p.exists():
            missing.append(rel)
        elif sha256_file(p) != h:
            bad.append(rel)
        else:
            ok += 1
    return {"freeze": freeze_dir.name, "root_hash_ok": root_ok, "files_ok": ok,
            "files_changed": bad, "files_missing": missing,
            "verified": root_ok and not bad and not missing}


def extract_bundle(freeze_dir: Path, dest: Path) -> Path:
    if dest.exists():
        shutil.rmtree(dest)
    dest.mkdir(parents=True)
    with tarfile.open(freeze_dir / "bundle.tar.gz", "r:gz") as tar:
        tar.extractall(dest, filter="data")
    return dest
