# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Fill docs/PREREGISTRATION_OSF.md from a plan lock (D29). Every value is
read from plan.json, the configuration or the locked target files; nothing
is typed by hand. Writes <plan>/PREREGISTRATION_FILLED.md and refuses if
any placeholder is left or the plan changed since it was locked.

    python scripts/fill_prereg.py registry/PLAN-<utc>
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from oracle.config import load_config  # noqa: E402
from oracle.registry import plan_changes  # noqa: E402
from oracle.targets import load_targets  # noqa: E402


def values(plan: Path) -> dict:
    meta = json.loads((plan / "plan.json").read_text(encoding="utf-8"))
    cfg = load_config()                                     # primary (confirmatory) set
    prim = [m for m in meta["models"] if m["set"] == "primary"]
    rob = [m for m in meta["models"] if m["set"] == "robustness"]
    ts = load_targets()
    tg = [t for t in ts if t.role == "target"]
    allc = load_config(model_set="all")
    provs = sorted({m.extra.get("provider") or m.backend for m in allc.enabled_models()
                    if (m.extra.get("provider") or "") != "ollama"})
    fmt = lambda ms: ", ".join(f"{m['model_name']} [{m['revision']}]" for m in ms)  # noqa: E731
    return {
        "wave_number": "0", "plan_root_hash": meta["root_hash_sha256"], "plan_bundle_hash": meta["bundle_sha256"],
        "plan_id": meta["plan_id"], "plan_utc": meta["utc"], "n_files": str(meta["n_files_hashed"]),
        "version": meta["version"], "master_seed": str(meta["master_seed"]),
        "models": f"primary set: {fmt(prim)}; robustness set: {fmt(rob)}",
        "latest_cutoff": max(m["training_cutoff"] for m in prim),
        "providers": ", ".join(provs),
        "n_targets": str(len(tg)), "n_live": str(sum(t.arm == "live" for t in tg)),
        "n_post": str(sum(t.arm == "post_cutoff" for t in tg)), "n_controls": str(sum(t.role != "target" for t in ts)),
        "tau_floor": str(cfg.prediction.get("tau_floor")), "bootstrap_reps": f"{int(cfg.scoring['bootstrap_reps']):,}",
    }


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else argv
    plan = Path(argv[0])
    ch = plan_changes(plan)
    if ch:
        print("REFUSED: the plan changed since it was locked: " + "; ".join(ch[:10]))
        return 1
    v = values(plan)
    txt = (ROOT / "docs" / "PREREGISTRATION_OSF.md").read_text(encoding="utf-8")
    txt = txt.replace("Text in `{braces}` is filled in", "Text in braces was filled in")
    for k, val in v.items():
        txt = txt.replace("{" + k + "}", val)
    left = re.findall(r"\{[A-Za-z_]+\}", txt)
    if left:
        print(f"REFUSED: placeholders left: {sorted(set(left))}")
        return 1
    bad = [c for c in "<>&" if c in txt.split("---", 1)[1]]          # OSF form fields reject these (PUBLISH_PLAN)
    out = plan / "PREREGISTRATION_FILLED.md"
    out.write_text(txt, encoding="utf-8")
    print(f"wrote {out}" + (f"  (note: characters {bad} appear; replace them before pasting into OSF)" if bad else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
