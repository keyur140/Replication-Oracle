#!/usr/bin/env python3
# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Find registered-report replications on OSF and check whether they still look live.

  python scripts/osf_liveness_scan.py --since 2024-06-01 --out targets/live_proposed/osf_scan.csv

Step 1 lists OSF registrations whose title matches a search term and that use the
"Registered Report Protocol Preregistration" form (it records the journal and the
in-principle-acceptance date). Step 2 lists the FILE NAMES AND DATES of the project
behind each registration and flags names that suggest results exist (real data,
Stage 2, accepted manuscript) dated after the registration. It never downloads or
opens a data or results file. A flag means "probably not live"; no flag on a public
project means "no sign of results"; a private project cannot be checked.
Every row still needs a human screen (docs/TARGET_SEARCH_PROTOCOL.md).
"""
import argparse
import csv
import json
import re
import time
import urllib.parse
import urllib.request

API = "https://api.osf.io/v2"
TERMS = ["replicat", "revisit", "registered report", "stage 1", "many labs", "multi-site", "multi-lab", "multisite", "multilab"]
RESULT_NAME = re.compile(r"stage[ _-]?2|\bS2\b|RR2|results|accepted|published|final|real[ _-]?data|raw|cleaned|"
                         r"\.csv$|\.sav$|\.xlsx$|\.rds$|postprint|proof", re.I)
NOT_RESULT = re.compile(r"simulat|dummy|pilot|fake|power|NOCHECK|synthetic|example", re.I)


def get(url: str) -> dict:
    url = url.replace("[", "%5B").replace("]", "%5D")
    err = None
    for i in range(4):
        try:
            with urllib.request.urlopen(url, timeout=90) as r:
                return json.load(r)
        except Exception as e:  # noqa: BLE001
            err = e
            time.sleep(2 * (i + 1))
    return {"error": str(err)}


def registrations(term: str, since: str):
    url = f"{API}/registrations/?" + urllib.parse.urlencode(
        {"filter[title][icontains]": term, "filter[date_created][gte]": since, "page[size]": 100})
    while url:
        j = get(url)
        yield from j.get("data", [])
        url = (j.get("links") or {}).get("next")
        time.sleep(0.3)


def files(url: str, depth: int = 0, maxd: int = 3):
    while url:
        j = get(url)
        for d in j.get("data", []):
            a = d["attributes"]
            if a["kind"] == "folder":
                if depth < maxd:
                    yield from files(d["relationships"]["files"]["links"]["related"]["href"], depth + 1, maxd)
            else:
                yield a["name"], (a.get("date_modified") or "")[:10]
        url = (j.get("links") or {}).get("next")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2024-06-01")
    ap.add_argument("--out", default="targets/live_proposed/osf_scan.csv")
    a = ap.parse_args()
    seen = {}
    for term in TERMS:
        for d in registrations(term, a.since):
            at = d["attributes"]
            if at.get("registration_supplement") == "Registered Report Protocol Preregistration" and not at.get("withdrawn"):
                seen[d["id"]] = d
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["osf_registration", "title", "date_registered", "journal", "ipa_date", "project",
                    "project_visibility", "project_last_modified", "n_flagged_files", "flagged_files"])
        for rid, d in sorted(seen.items(), key=lambda kv: kv[1]["attributes"]["date_registered"]):
            at = d["attributes"]
            rr = at.get("registration_responses") or {}
            reg = at["date_registered"][:10]
            parent = ((d["relationships"].get("registered_from") or {}).get("data") or {}).get("id")
            vis, last, flagged = "", "", []
            if parent:
                n = get(f"{API}/nodes/{parent}/")
                if "data" not in n:
                    vis = "private_or_gone"
                else:
                    vis, last = "public", n["data"]["attributes"]["date_modified"][:10]
                    nodes = [parent] + [c["id"] for c in get(f"{API}/nodes/{parent}/children/?page[size]=50").get("data", [])]
                    for nid in nodes:
                        for name, dm in files(f"{API}/nodes/{nid}/files/osfstorage/?page[size]=100"):
                            if dm > reg and RESULT_NAME.search(name) and not NOT_RESULT.search(name):
                                flagged.append(f"{name}@{dm}")
            w.writerow([f"https://osf.io/{rid}", at["title"], reg, rr.get("q3", ""), rr.get("q4", ""),
                        f"https://osf.io/{parent}" if parent else "", vis, last, len(flagged), " ; ".join(flagged[:8])])
            print(rid, vis, len(flagged), flush=True)


if __name__ == "__main__":
    main()
