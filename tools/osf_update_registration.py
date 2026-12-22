# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Add an amended plan to an existing OSF registration as an official OSF update.

usage: python tools/osf_update_registration.py registry/PLAN-<utc> --registration dzwgq --why <text file> [--submit]

OSF keeps the first version of every answer and shows the update next to it, with its date and the reason.
Steps:
  1. refuse if the amended plan changed since its lock;
  2. read the answers now on OSF and compare them with the amended plan's PREREGISTRATION_FILLED.md;
  3. print every answer that differs (without --submit nothing is written to OSF);
  4. with --submit: start an update, store the changed answers and the reason, check them word for word and
     submit. OSF emails the author an approval link; without a click it approves itself after 48 hours.
Files cannot be added to a registration after it is made: the amended files are on GitHub under the fingerprint
quoted in the update, and go into the forecast registration (step 2). The token is read from OSF_TOKEN, never printed.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from oracle.registry import plan_changes  # noqa: E402
from osf_register_plan import API, FIELDS, answers, call, clean  # noqa: E402


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("plan")
    ap.add_argument("--registration", required=True)
    ap.add_argument("--why", required=True, help="text file with the reason for the update")
    ap.add_argument("--submit", action="store_true")
    a = ap.parse_args()
    plan = Path(a.plan).resolve()
    ch = plan_changes(plan)
    if ch:
        sys.exit("REFUSED: plan changed since it was locked: " + "; ".join(ch[:10]))
    meta = json.loads((plan / "plan.json").read_text(encoding="utf-8"))
    if meta.get("dry_run"):
        sys.exit("REFUSED: this is a practice (dry-run) plan lock")
    new = {k: v for k, v in answers(plan / "PREREGISTRATION_FILLED.md").items() if k in FIELDS}
    why = clean(Path(a.why).read_text(encoding="utf-8"))
    if len(why) > 2048 or "@@" in why:
        sys.exit(f"REFUSED: the reason has {len(why)} characters (OSF stores at most 2,048) or an unfilled @@ mark")
    rows = call("GET", f"{API}/registrations/{a.registration}/schema_responses/")["data"]
    old = next(r for r in rows if r["attributes"]["reviews_state"] == "approved")["attributes"]["revision_responses"]
    changed = {k: v for k, v in new.items() if old.get(k) != v}
    for k in changed:
        print(f"--- {k} ({', '.join(FIELDS[k])})\nWAS: {str(old.get(k))[:1500]}\nNOW: {changed[k][:1500]}\n")
    print(f"{len(changed)} of {len(new)} answers change; {len(why)} characters of reason")
    if not a.submit:
        print("practice only: nothing was written to OSF")
        return
    open_ = [r for r in rows if r["attributes"]["reviews_state"] == "in_progress"]
    sid = open_[0]["id"] if open_ else call("POST", f"{API}/schema_responses/", {"data": {
        "type": "schema-responses", "relationships": {"registration": {"data": {
            "type": "registrations", "id": a.registration}}}}})["data"]["id"]
    call("PATCH", f"{API}/schema_responses/{sid}/", {"data": {"type": "schema-responses", "id": sid, "attributes": {
        "revision_justification": why, "revision_responses": changed}}})
    got = call("GET", f"{API}/schema_responses/{sid}/")["data"]["attributes"]
    bad = [k for k, v in changed.items() if got["revision_responses"].get(k) != v]
    if bad or got["revision_justification"] != why:
        sys.exit(f"not stored word for word: {bad or 'the reason'}; the update {sid} is not submitted")
    call("POST", f"{API}/schema_responses/{sid}/actions/", {"data": {"type": "schema-response-actions", "attributes": {
        "trigger": "submit"}, "relationships": {"target": {"data": {"type": "schema-responses", "id": sid}}}}})
    st = call("GET", f"{API}/schema_responses/{sid}/")["data"]["attributes"]["reviews_state"]
    print(f"update {sid} submitted; state: {st}")
    (plan.parent / f"{plan.name}_osf_update.json").write_text(json.dumps({
        "plan": plan.name, "plan_root_hash": meta["root_hash_sha256"], "registration": a.registration, "update": sid,
        "state": st, "changed_answers": sorted(changed)}, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
