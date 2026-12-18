# Live target sourcing: first pass (2026-12-14)

KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID https://orcid.org/0009-0008-5261-043X

Status: working notes for PI review. Nothing here is frozen, registered or published.

## Result in one paragraph

Goal was about 90 (minimum 60) live, unreported, text-only replication targets. This pass screened 96 candidates in full or by title and found **2 studies that can be written up today** (3 effects drafted in this folder), **5 more that look live but need a PI decision or missing numbers**, and **3 that need a browser**. 15 candidates that looked live turned out to have results already public. The live pool reachable from public registries is far smaller than the plan assumed.

## What was searched

| Source | How | What came back |
|---|---|---|
| OSF Registries | `api.osf.io/v2/registrations` filtered by title words (replicat, revisit, registered report, stage 1, many labs, multi-site, multi-lab) and created since 2024-06-01 | 1,965 registrations |
| OSF "Registered Report Protocol" registrations (journal and IPA date recorded) | subset of the above | 82, all scanned |
| PCI Registered Reports | site is blocked from the cloud; its recommendations are indexed in OpenAlex (`doi_starts_with:10.24072/pci.rr`) | 275 recommendations, 2021 to 2026-12-03 |
| CORE team (Feldman lab) | OSF user registrations | 261 registrations, 2025 batch read |
| CREP | OSF registrations by title | 4 current study options seen |
| Psychological Science Accelerator | web search only (site blocked) | status as of February 2026 newsletter |
| OpenAlex title search | "registered replication", "registered report" + replication, since 2025-06 | about 200 works |

## How "live" was checked

For each candidate the OSF project behind the registration was listed (file names and dates only; no data or results file was opened). A candidate was marked **not live** when the project showed a real-data file, a Stage 2 manuscript or an accepted paper dated after registration, or when OpenAlex showed the published article or a later PCI RR recommendation. Private projects cannot be checked this way and are marked as such.

## Findings that change the plan

1. **Most registered-report replications report within months.** CORE runs data collection within days of registering (McKenzie et al. 2006: registered 2025-05-26, real data file dated 2025-05-27). By the time a Stage 1 is visible on OSF, results often exist privately, and are public within a year.
2. **Text-only replications are a minority.** Of the 82 registered-report protocols, 66 are not text-only replication experiments (EEG, perception, infants, qualitative, original research).
3. **Many good targets are post-cutoff, not live.** Anderson et al. (2012) Study 5, Wolsko et al. (2016), McKenzie et al. (2006), Newman et al. (2011), Arkes et al. (1994) all reported after 2024-09-30. They fit the post-cutoff arm.
4. **Design types.** Several live effects are one-sample tests against a scale midpoint (Gray & Wegner Studies 3a to 3c). Update, same day: v1.4.0 adds a `one_sample` design type, and Study 3a is now drafted. Within-person contrasts (Kneer & Machery) were already supported; that study still needs its original statistics and the CREP pooled plan.

## Files in this folder

- `live_candidates_2026-12-14.csv`: all 96 candidates with link, journal, IPA date, evidence and decision.
- `LIVE_CORE_GrayWegner2009_S4a_pain.yaml`: complete draft; passes the package's target check; scenario text and question match the Qualtrics export word for word.
- `LIVE_CORE_NewmanBloom2012_S2_purpose.yaml`: complete draft; passes the check; live status and planned N flagged.
- `LIVE_CORE_GrayWegner2009_S3a_responsibility.yaml`: complete draft using the new one-sample design (added later the same day).
- `OUTREACH_DRAFTS.md`: draft enquiries to CORE, CREP and the PSA. Not sent.

Each draft has a `pi_review` list. Drafts stay here until the PI clears that list, then move to `targets/specs/`.

## Needs the PI's browser (blocked from the cloud)

| What | Where | Why |
|---|---|---|
| PCI RR list of Stage 1 recommendations with no Stage 2 | https://rr.peercommunityin.org | Stage is not labelled in OpenAlex; the site shows it |
| PSA008, PSA010 status and protocols | https://psysciacc.org | Site blocked; PSA010 may be a strong live target |
| Kunda & Oleson (1995) registered replication protocol | https://doi.org/10.6084/m9.figshare.31981191 | Figshare blocked; looks live and text-based |
| Original papers for effect sizes (Birtel & Crisp 2012; Kneer & Machery 2019) | journal sites | Stage 1 files do not give d, N and p |

## Options for reaching the sample size (PI decision)

- **A. Smaller live arm, larger post-cutoff arm.** Keep every live target found (realistically 10 to 25 contrasts) and fill the rest from replications first reported after the model cutoff. The live arm stays the clean test; the post-cutoff arm carries the power.
- **B. Rolling registry.** Register predictions in waves as new Stage 1 protocols appear, instead of one freeze. Slower, but it is the only way to reach 60+ truly live targets.
- **C. Ask the pipelines directly.** CORE, CREP and the PSA each know their unlisted, in-progress replications. One email each could add more live targets than any further registry search.
- **D. Extend the pipeline** to one-sample designs (done in v1.4.0), which adds usable effects per CORE paper.

## Not done in this pass

- Plain OSF preregistrations of replications (about 1,400 since 2025) were listed but not screened one by one: most have no public materials, no original statistics and no commitment to report.
- 5 registered-report protocols are marked `unscreened` in the CSV.
- No human forecast was found for any live candidate.
