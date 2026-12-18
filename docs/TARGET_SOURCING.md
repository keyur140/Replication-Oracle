# Finding and screening targets

This is the "people work" part of the study. The code can't do it alone: someone has to read each protocol, judge it, and copy the materials word for word.

## What I found (2026-10-25)

`targets/candidate_sources.csv` lists 17 sources: 8 for the live arm and 9 for the post-cutoff arm. Each row has its status, a URL and the next step.

**Main finding:** public, live, text-based replications exist, but nobody keeps a single list of them. The richest live source is the **CORE pipeline** (Gilad Feldman's team). It has many Stage 1 replications of judgment-and-decision-making classics with in-principle acceptance at PCI Registered Reports. Each paper tests several effects with text vignettes, the perfect format for silicon participants. Two sites could not be read from the build environment, so these need ~1–2 hours of browsing on your computer:

- `rr.peercommunityin.org` (bot protection), for the list of Stage 1 recommendations without a Stage 2.
- `api.osf.io`, for the registrations search. `scripts/find_osf_candidates.py` does it for you.

Honest estimate: **15–40 live targets** and **40–80 post-cutoff targets** are realistic, for 55–120 in total.

## Step by step

1. **PCI RR (live, largest source).** Open https://rr.peercommunityin.org → Recommendations. Keep Stage 1 replications ("Revisiting…", "Replication of…") that have **no Stage 2** yet. For each one, open its OSF link and check that there is no results file or preprint. Record the IPA date. Estimate the report date as IPA + 12 months, unless the authors say otherwise.
2. **OSF Registries (live).** On your computer: `python scripts/find_osf_candidates.py --since 2025-01-01`. Screen the CSV it writes.
3. **PSA and AMPPS (live).** Check PSA008 and the AMPPS thought-suppression RRR (likely excluded: not text-simulable). Check the psysciacc.org newsletter for any newer project.
4. **CREP (live).** Open the August 2025 study options. Keep text-based studies with no pooled results yet.
5. **Post-cutoff (CORE in RSOS 2025–26, FReD/FLoRA, Transparent Replications, Chandrashekar et al. 2026).** For each one, find the **first public appearance of the results**: preprint, PCI Stage 2 submission or journal article, whichever is earliest. It must be after the latest model cutoff (now 2024-09-30). `python oracle.py validate` checks this automatically from `first_public_date`.
6. **Transcribe.** Copy `targets/TEMPLATE.yaml` to `targets/specs/<ID>.yaml`. Paste the materials **verbatim** from the Stage 1 protocol or materials file. Do not read the results section. Fill in `screening:`.
7. **Validate.** `python oracle.py validate` reports errors and eligibility for every file.

## Screening checklist (record in each spec's `screening:` block)

- [ ] It is a preregistered replication of a named original effect
- [ ] Live: no results anywhere. Post-cutoff: first public results date after the cutoff
- [ ] The whole procedure works as text (no images, audio, timing, physical props, confederates)
- [ ] Materials are complete and verbatim
- [ ] The original's d, N and p can be computed (write down the conversion)
- [ ] The replication's planned N per condition is known
- [ ] It splits into two-condition contrasts (one spec per contrast)

## Converting original statistics to d (write the formula in `effect_conversion_note`)

- Independent t: d = t·√(1/n₁ + 1/n₂)  (≈ 2t/√df when the groups are equal)
- Paired t: d_z = t/√n
- F(1, df) between: t = √F, then as above
- χ²(1) with N: φ = √(χ²/N), then d = 2φ/√(1−φ²)
- Proportions p₁, p₂: log-OR × √3/π
- Only p and N reported: leave effect_d as computed by `stats.d_from_p` and note it

## Human forecasts (baseline B4)

Only use forecasts made **before** results were public. Sources: Chandrashekar et al. (2026) market prices; Manifold markets by TheReplicationProject; Metaculus "Transparent Replications". Use the final market price before resolution, or the survey mean. Put it in `replication.human_forecast_prob` with its URL.
