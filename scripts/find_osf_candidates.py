#!/usr/bin/env python3
# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""List recent OSF registrations that look like replications, for screening.

Run on your own computer (this needs open access to api.osf.io):
  python scripts/find_osf_candidates.py --since 2025-01-01 --out targets/osf_candidates.csv

It only FINDS candidates. Every row still needs a human to screen it
(docs/TARGET_SOURCING.md): is it live, text-simulable, materials complete?
Do not open any results files while screening live candidates.
"""
import argparse
import csv
import time

import requests

API = "https://api.osf.io/v2/registrations/"
TERMS = ["replication", "replicate", "Registered Report", "Stage 1"]


def fetch(term, since, max_pages):
    url = API
    params = {"filter[title][icontains]": term, "filter[date_registered][gte]": since,
              "page[size]": 100}
    rows, page = [], 0
    while url and page < max_pages:
        r = requests.get(url, params=params if page == 0 else None, timeout=60)
        r.raise_for_status()
        j = r.json()
        for d in j.get("data", []):
            a = d.get("attributes", {})
            rows.append({
                "osf_id": d.get("id"), "title": a.get("title"), "date_registered": a.get("date_registered"),
                "registration_schema": (d.get("relationships", {}).get("registration_schema", {})
                                        .get("links", {}).get("related", {}).get("href")),
                "embargoed": a.get("embargoed"), "withdrawn": a.get("withdrawn"),
                "url": f"https://osf.io/{d.get('id')}/", "matched_term": term,
            })
        url = j.get("links", {}).get("next")
        page += 1
        time.sleep(0.5)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--since", default="2025-01-01")
    ap.add_argument("--out", default="targets/osf_candidates.csv")
    ap.add_argument("--max-pages", type=int, default=20)
    a = ap.parse_args()
    seen, out = set(), []
    for t in TERMS:
        for r in fetch(t, a.since, a.max_pages):
            if r["osf_id"] not in seen and not r["withdrawn"]:
                seen.add(r["osf_id"])
                out.append(r)
    out.sort(key=lambda r: r["date_registered"] or "", reverse=True)
    with open(a.out, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]) + ["screen_live", "screen_text_simulable",
                                                         "screen_materials", "decision", "notes"])
        w.writeheader()
        for r in out:
            w.writerow(r)
    print(f"{len(out)} candidates -> {a.out}")


if __name__ == "__main__":
    main()
