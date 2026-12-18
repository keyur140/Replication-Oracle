# Target search and screening protocol

KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID https://orcid.org/0009-0008-5261-043X

Version 1 (2026-12-14). This applies systematic-review practice (a written search, fixed eligibility rules, a screening log with reasons, a flow count, a second screener) to the choice of replication targets, so that nobody can say the targets were picked to suit the result. It adds detail to PROTOCOL §5 and does not change the inclusion rules there.

## 1. Question

Which preregistered replications of published findings (a) can be run entirely as text, (b) have verbatim materials and enough original statistics, and (c) have no results public (live arm) or first reported after the latest model training cutoff (post-cutoff arm)?

## 2. Sources and exact searches

| # | Source | Search | Tool |
|---|---|---|---|
| S1 | OSF Registries | title contains any of: replicat, revisit, registered report, stage 1, many labs, multi-site, multi-lab, multisite, multilab; created on or after the start date; form = Registered Report Protocol Preregistration | `scripts/osf_liveness_scan.py` |
| S2 | PCI Registered Reports recommendations | OpenAlex filter `doi_starts_with:10.24072/pci.rr`; and the site's own Stage 1 list in a browser | manual |
| S3 | CORE team registrations | OSF user registrations of the lab lead | manual |
| S4 | CREP current study options | OSF title search "CREP" and the CREP study list | manual |
| S5 | Psychological Science Accelerator | project pages and newsletters | manual (browser) |
| S6 | OpenAlex title search | "registered replication"; "registered report" + replication; "stage 1" + replication; from the start date | manual |
| S7 | Direct enquiry | written request to CORE, CREP and PSA for in-progress replications not yet listed | email, replies archived |

Each search is logged with its date and the number of records returned. Searches are re-run before every freeze.

## 3. Eligibility

Inclusion and exclusion rules are those of PROTOCOL §5.2 and §5.3. They are applied in this order, and the first rule that fails is recorded as the reason:

1. Not a replication of a named, published original effect.
2. Not text-only (images, audio, timing, physical props, physiological or neural outcomes, infants or animals, live interaction).
3. Design cannot be entered (not a two-condition between contrast, a within-person contrast or a one-sample test against a fixed value).
4. Live arm: results already public. Post-cutoff arm: first public before the cutoff.
5. Materials not available verbatim.
6. Original d, N and p cannot be computed from a citable source.
7. Planned sample size of the replication unknown.

## 4. Screening in two stages

- **Stage A, title and summary.** Rules 1 and 2 only. Anything unclear goes forward.
- **Stage B, full text.** The Stage 1 manuscript and materials are read; all seven rules are applied. For live targets the results sections, data files and any Stage 2 file are never opened. Live status is judged from file names and dates on the OSF project, the journal page and a title search, and the evidence is written in the log.

## 5. Second screener

A second person, who has seen no silicon data, screens a random 20% of Stage A records and all Stage B records independently. Agreement is reported as Cohen's kappa with the raw counts. Disagreements are settled by discussion and logged. Until a second screener is named (DECISIONS Q15), every decision is marked as single-screened and no target moves to `targets/specs/`.

## 6. Data extraction

One spec file per effect, from `targets/TEMPLATE.yaml`. Every value names its source file and place. Rules:

- Materials are pasted, never retyped from memory, and checked by `scripts/check_verbatim.py` against the plain-text export of the replication's own materials file. Any wording added by the pipeline is listed in `materials_adaptations`.
- Original statistics come from the original paper or from the replication team's Stage 1 summary of it; the conversion to d is written out and recomputed.
- Unknown values stay `null` with a note. Nothing is estimated or filled in from memory.
- Open points go in the spec's `pi_review` list. A spec with an open `pi_review` list stays in `targets/live_proposed/`.

## 7. Flow record

The numbers below are reported in the preregistration and the paper as a flow diagram, updated at each search.

| Step | Count at 2026-12-14 |
|---|---|
| Records found: OSF registrations matching the title terms since 2024-06-01 | 1,965 |
| of which registered-report protocols (S1) | 82 |
| Other records screened (CORE 5, CREP 4, PSA 1, OpenAlex and figshare 2, other OSF preregistrations 2) | 14 |
| Screened at Stage A or B | 96 |
| Excluded: not a text-only replication experiment | 66 |
| Excluded: results already public (not live) | 15 |
| Not yet screened in full | 5 |
| Need a browser to screen (site blocked) | 3 |
| Live candidates needing a PI decision or missing numbers | 5 |
| Studies with draft specs | 2 (3 effects) |

Full log with a reason per record: `targets/live_proposed/live_candidates_2026-12-14.csv`.

## 8. Known limits

- Plain OSF preregistrations of replications (about 1,400 since 2025) are listed by S1's title search but are not screened one by one, because most have no public materials, no original statistics and no commitment to report. This is a stated limit of the search, not a silent omission.
- Projects that keep their OSF page private cannot be checked for results; their live status rests on the registration text and on asking the authors.
- Screening so far was done by one screener (an AI assistant) and has not yet had the independent second screen in §5.
