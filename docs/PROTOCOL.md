# The Replication Oracle: Study Protocol

**Version 1.0 (draft for PI review), 2026-10-25**
**PI / author:** KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent); ORCID: https://orcid.org/0009-0008-5261-043X, MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; Independent researcher. Conducted independently; not an official Brunel University London project.
**Status:** plan locked for OSF registration on 2026-12-18 (D29, step 1); forecasts are frozen in step 2 before any outcome is entered. Every decision is logged in `docs/DECISIONS.md`; the items once marked YOUR CALL were adopted under D22 (PI blanket sign-off, 2026-12-15) and are labelled where they appear. **Last amended 2026-12-18:** per-model date rule (D27), plan-first registration (D29), pinned models (D30).

---

## 1. Question

Can a "silicon sample" (open-weight language models role-playing matched human participants) forecast whether a psychology finding will replicate, **before** the replication result exists?

Earlier tests were all retrospective. Cui et al. (2024) re-ran 154 experiments with GPT-4. Saynova et al. (2025) flagged non-replicable studies among 14 with known outcomes. Holtdirk et al. (2026) re-analysed 169 SCORE studies. In every case the answers were already public and may have been in the models' training data. This study registers every forecast, with a cryptographic fingerprint, before the outcomes are known. It then scores the forecasts against the real replications.

## 2. Design overview

| Element | Choice |
|---|---|
| Arms | **Live** (replications not yet reported at freeze) and **post-cutoff** (replications first made public after every model's training cutoff) |
| Unit of analysis | One finding = one hypothesis test = one target |
| Silicon participants | Demographically matched to each replication's planned sample, N matched to the replication's planned N per condition (clipped to 50–400) |
| Models | Two registered sets of open-weight models (decided 2026-12-14). **Primary** (confirmatory): ≥ 4 family labels with earlier training cutoffs (Llama 3.1 8B local, Llama 3.3 70B, OLMo 2 13B local, Phi-3 medium 14B local; every cutoff is stated on the model card, latest December 2023). **Robustness**: models with later or unstated cutoffs (Qwen 2.5 72B, moved here by D20; Mistral Nemo, moved here by D23 with its weights release date as cutoff; Gemma 4, Qwen 3.8 27B, gpt-oss-120b). A model whose card states no cutoff is given its weights release date as cutoff. Each set is run, frozen and scored on its own |
| Prompt styles | 3: first-person persona, interview profile, minimal (no persona) |
| Forecast | Equal-weight random-effects pool over all model × prompt cells, then P(replicate) |
| Baselines | p-value + N; constant base rate; optional historical logistic; human forecasts where they exist |
| Accrual | **Rolling locked waves** (D25, section 5.5): Wave 0 = the targets approved at the first freeze; targets that pass the same screening later join in new waves, each frozen and registered before its outcomes are entered. The confirmatory tests run once, when 60 targets count or on 2028-12-31, whichever is earlier |
| Proof of timing | SHA-256 manifest of code, config, targets, raw responses and forecasts; root hash in an OSF registration; optional OpenTimestamps |
| Cost | ~$0 (free API tiers) |

## 3. Hypotheses (confirmatory)

All tests one-sided at α = .05 on the **main-test set** (both arms pooled; the stopping rule in section 5.5 defines it). The live arm is also reported separately; it is confirmatory on its own only if ≥ 20 live targets are scored (Q5, adopted under D22).

- **H1 (primary, decided 2026-10-25): silicon adds information beyond p and N.** Logistic regression of replication success (primary rule) on logit(B1, the p-value + N forecast) and logit(silicon forecast). One-sided likelihood-ratio test that the silicon coefficient is > 0, α = .05; bootstrap CI of the coefficient reported. If the maximum-likelihood fit shows complete or quasi-complete separation (detected automatically), the Firth-penalised likelihood-ratio test (Heinze & Schemper, 2002) is used instead and both fits are reported (Q21, adopted under D22). Power ≈ 75–92% at 90 targets (§11).
- **H1-Brier (key secondary).** Silicon Brier < B1 Brier (paired bootstrap; 95% CI of the difference below 0). A gain under 0.02 is "not practically meaningful" (Q4, adopted under D22). Underpowered below ~200 targets, so it is reported but not the headline.
- **H1b.** Silicon forecasts discriminate: AUC > 0.5 (bootstrap CI).
- **H2.** The silicon effect size predicts the replication effect size: Spearman ρ > 0.
- **H3 (the twist).** When silicon and original disagree, the finding is less likely to replicate. Logistic regression of replication success on logit(B1) and the standardised silicon–original discrepancy *z* = (d_orig − d_silicon) / √(se_orig² + se_sil² + max(τ², τ_floor²)). Supported if the 95% bootstrap CI of the *z* coefficient lies below 0. This asks whether disagreement adds information **beyond** what p and N already give.

## 4. Outcomes: what counts as "replicated"

- **Primary (decided):** replication effect in the original direction and p < .05 (two-sided). This is the rule used by Many Labs, RP:P, SCORE and CORE, so human prediction markets were scored the same way.
- **Secondary:** (a) small telescopes: success unless the replication's 90% CI upper bound is below d33, the effect the original had 33% power to detect; (b) the original effect lies inside the 95% prediction interval of the replication.
- Effects are coded as Cohen's d, signed so that positive means the original direction. Conversion formulas are recorded per target.

## 5. Targets

### 5.1 Sources
See `docs/TARGET_SOURCING.md` and `targets/candidate_sources.csv`. Main sources: the CORE replication pipeline (PCI RR Stage 1 in-principle acceptances without a Stage 2), Psychological Science Accelerator PSA008, AMPPS Registered Replication Reports, CREP, and OSF Registries for live targets. For post-cutoff targets: CORE replications published in *Royal Society Open Science* in 2025–26, the FReD/FLoRA database, Transparent Replications, and Chandrashekar et al. (2026), whose prediction markets give the human-forecaster baseline.

### 5.2 Inclusion criteria (all required)
1. A preregistered direct or close replication of a specific, identifiable original effect.
2. **Live arm:** no results public anywhere (preprint, talk, dashboard, Stage 2) at the lock date of the target's wave (section 5.5). **Post-cutoff arm:** the first public appearance of results (preprint, PCI Stage 2 submission, thesis, data file or paper, whichever is earliest) is after the latest training cutoff in the primary model set (2023-12-31 since D23). For the robustness set the rule is applied per model (D27; section 10, item 3b).
3. The full procedure can be presented as text: vignettes, choices, ratings, estimates, allocation tasks.
4. Materials are available verbatim (Stage 1 protocol or OSF materials).
5. The original reports enough to compute d, N and p.

### 5.3 Exclusion criteria
Infant, animal, neural, physiological, reaction-time, or behavioural-observation outcomes; live interaction or deception that depends on a real confederate; manipulations that need images, audio or physical props; designs whose focal effect cannot be entered as a two-condition between contrast, a within-person contrast, or (added 2026-12-14) a one-sample test of a mean against a fixed reference value such as a scale midpoint, or (added 2026-12-15) a one-sample test of the share choosing one answer against a fixed proportion such as 50% (exact binomial test; d from the log-odds difference with sqrt(3)/pi, as for two-condition choice outcomes).

### 5.4 Selection discipline
- Every effect from a listed source that passes screening is included. No cherry-picking.
- Screening decisions are recorded in each spec's `screening:` block **before** the freeze.
- For the post-cutoff arm, materials are transcribed from Stage 1 protocols or OSF materials, not from the results sections. Outcomes are entered into `outcomes/outcomes.csv` only **after** the freeze.
- The search, the screening stages, the second screener and the flow count follow `docs/TARGET_SEARCH_PROTOCOL.md` (added 2026-12-14). Every screened record and its reason is kept in a log.
- Materials are checked word for word against the replication's own materials file with `scripts/check_verbatim.py`.
- Target size: set by the stopping rule in section 5.5 (main test when 60 targets count, or on 2028-12-31). On 2026-12-15 the approved set, which becomes Wave 0, is 19 targets: 2 live and 17 post-cutoff.

### 5.5 Rolling locked waves (D25, decided by the PI on 2026-12-15)

Sourcing from CORE, PCI RR and the first-pass registries was exhausted at the 2023-12-31 cutoff with 19 approved targets, far below the 60 the power analysis needs (section 11). Targets are therefore frozen in waves:

1. **Wave 0** is every approved target in `targets/specs/` at the first freeze, which happens once the primary models are pinned (Q7, Q22) and the PI says go.
2. **Later waves.** A target found later joins a new wave only after the same search, screening, KP26 second screening (D21), feature coding and disguised materials as Wave 0. Live targets are frozen as soon as they pass, because their results can appear at any time (a wave may hold one target). Post-cutoff targets are batched, with at least one wave every 3 months while sourcing continues.
3. **Same pipeline.** Every wave runs with the code, configuration, prompts, master seed and pinned model revisions of Wave 0. Any change to them after Wave 0 is a deviation (section 13). The scorer compares every wave's manifest with Wave 0's and lists each changed pipeline file, and each target spec changed after its wave froze it. If a pinned model becomes unavailable, later waves run without it and this is reported; it is never replaced in the primary set. **Registered Report route (section 11d):** the pre-submission Wave 0 is then a safeguard series, scored on its own for live targets that report before in-principle acceptance; the main series starts at acceptance with a wave that forecasts every approved target with the accepted pipeline, and later waves follow this section. Without the RR route, the main series starts with Wave 0.
4. **Controls in every wave.** The known-answer controls are re-run in each wave and the registered quality rules (gate, collapse, parse failures) are applied within the wave. A model whose gate result differs from Wave 0 is reported as drift.
5. **Locking.** Each wave is frozen (SHA-256 manifest and root hash) and registered on OSF before any of its outcomes is entered. A wave's lock date is the later of its freeze date and its OSF registration date. A live outcome dated on or before the lock date is flagged and kept out of the confirmatory tests.
6. **One forecast per target.** A target belongs to the first wave that froze it and is never forecast again; a later copy is ignored and reported.
7. **Stopping rule.** A target *counts* from the later of its wave's lock date and the date its outcome became public. The *stop date* is the first date on which 60 targets count, or 2028-12-31, whichever is earlier. The **main test** (H1 to H3 and the key secondary tests) runs once, on every scorable target that counts on or before the stop date; ties on the stop date are all included. The stop date depends only on dates, never on results, so looking at the track record cannot move it and the type I error stays at α. The rule is in `config/study.yaml` (`waves:`) and `src/oracle/waves.py`; `python oracle.py waves` shows the count.
8. **Before the stop date** every scoring run is labelled INTERIM. It shows the track record (forecasts, outcomes, Brier score, AUC) but does not compute the confirmatory tests, unless they are asked for, and then they are labelled interim. No interim result changes the stopping rule, the sourcing or the analysis.
9. **After the stop date,** targets that count later are scored in labelled updates and never merged into the main test.
10. **Power.** If the end date arrives before 60 targets count, the main test runs with what counts and the report states its power at that number (section 11). The power simulations treat targets as independent. Several targets come from one paper (McKenzie et al. 2006 gives 7), so the effective number is smaller; the one-target-per-study sensitivity run (Q26) is reported next to the main test.
11. **Sourcing continues** under `docs/TARGET_SEARCH_PROTOCOL.md`. Every screened record and its reason is logged, screeners never open results files, and each wave's screening log is frozen with it.

## 6. Silicon sample procedure

1. **Personas.** For participant *i* of target *t*: age (truncated normal), gender, country, education and student status are drawn from the replication's described population. The draw uses seed = SHA-256(master seed, "persona", *t*, *i*). Each persona is the same across all models and prompts, so comparisons are paired.
2. **Assignment.** Balanced block randomisation for between-subject designs. Seeded random order of conditions for within-subject designs.
3. **Prompting.** Three styles (see `src/oracle/prompts.py`), all ending with the same strict JSON answer instruction. Materials are verbatim from the target spec.
3b. **Leak scan (added 2026-11-03).** Before any call, every prompt is scanned for words that could tell a model the study is famous or has been replicated: "replication", "Many Labs", "Registered Report", "preregistration", OSF links, the replication project's name and the original first author's surname (whole word, case-sensitive). A hit stops the run. A term may be allowed only through `screening.leak_allow` in the target file, with a reason.
4. **Generation.** Temperature 1.0 (primary) and 0.7 (pre-registered robustness rerun, primary models only since Amendment 1); top_p 1.0; max 1024 tokens (raised from 300 on 2026-12-14 for models that write a thinking block first); a per-call seed derived from (master seed, target, model, style, participant, attempt).
5. **Parsing.** Strict rules: take the last JSON object containing all required keys, and every value must be valid. An unparseable reply gets up to two retries with new seeds. A participant who is still invalid after that is recorded and excluded. A failed call (network or service error) is not a reply: the same question is asked again later with the same seed (Amendment 1).
5b. **Models.** Hosted open-weight models (D8, D11, D30) and three local models run through Ollama (Llama 3.1 8B, D14; OLMo 2 13B, D23; Phi-3 medium, Q27), on free GPU notebooks under D29. Each local model's manifest digest (SHA-256) is pinned in `config/models.yaml`; `simulate` and `freeze` refuse to run if the installed digest differs. Hosted models are pinned to the Hugging Face commit of their weights. Each OpenRouter model is asked through one fixed host company with no automatic switch to another (Llama 3.3 70B and Gemma 4 31B: Parasail; Qwen 2.5 72B and Mistral Nemo: DeepInfra; Qwen 3.8 27B: NEAR AI; gpt-oss-120b: CoreWeave); the host's name is stored with every reply, and `verify-run` fails if a reply came from elsewhere (Amendment 1). See `docs/MODEL_CARD.md`.
6. **Records.** Every reply is stored raw with its persona, condition, seed, prompt hash, latency, and the model ID and fingerprint reported by the provider.

## 7. From silicon data to a forecast

1. For each cell (target × model × prompt), compute the effect d and its SE. Binary outcomes: log-odds ratio × √3/π, with a two-proportion z-test. Likert/numeric: Hedges' g, with Welch's t-test. Within-subject designs: d_z, with a paired t-test. |d| is capped at 10 before the small-sample correction, so a cell in which almost every answer is the same number cannot give a value in the hundreds (the cap applied only at zero spread before Amendment 1).
2. **Quality rules (mechanical, applied in this order).**
   a. A cell is dropped if more than 20% of its replies are unparseable.
   b. **Answer collapse:** a cell is dropped if, in every condition, more than 95% of silicon participants gave the identical answer (Q17, adopted under D22). Such a cell carries no information about variation between people.
   c. A model is dropped if it fails **all** positive controls.
   d. **Known-answer gate (D12):** for each model, the pooled control effects are correlated (Spearman) with the known human effects of the 20 controls (10 until Amendment 1). A model passes if ρ > 0 with one-sided p < .05 and it has at least 10 usable controls; a model with fewer has not passed. A model that fails is reported in full as **uninformative** and its cells are dropped from the forecasts. It is never replaced by another model after the fact.
   e. A target needs ≥ 3 surviving cells.
3. Pool the surviving cells with DerSimonian–Laird random effects: mean *m*, SE *s*, between-cell variance τ².
4. **Primary forecast ("assurance").** P(replicate) = Φ((m − z₀.₉₇₅·se_rep) / √(se_rep² + s² + max(τ², τ_floor²))), where se_rep is the SE of d at the replication's planned N. This is the probability that the replication is significant in the original direction, given our uncertainty about the true human effect. When models and prompts disagree, the forecast moves toward 0.5. τ_floor = 0.20 d (decided 2026-11-14, D17): the smallest silicon-to-human uncertainty the forecast assumes, even when all cells agree.
5. **Secondary forecasts.** (a) Calibrated: effects multiplied by a shrinkage factor, the median of known human d / silicon d over positive controls, fixed before the freeze. (b) Power ensemble: the mean of per-cell powers. (c) Ungated (Amendment 1): the primary forecast computed with every model, whether or not it passed rules 2c and 2d; the cell rules 2a, 2b and 2e and the date rule still apply. It is always labelled secondary, is frozen beside the primary forecast, and never replaces it.
6. **Point prediction.** "Replicates" if P ≥ 0.5. The predicted effect size is *m* (raw) and *m* × shrinkage (calibrated).

## 8. Baselines (frozen together with the silicon forecasts)

- **B1 p-value + N:** d implied by the original two-sided p and N, then assurance at the replication's planned N, with the original SE as uncertainty. Uses nothing else.
- **B2 historical logistic** (optional): logit P = β₀ + β₁·log₁₀p + β₂·log₁₀N, fitted on a historical replication dataset (e.g. a FReD export) and frozen.
- **B3 base rate:** a constant 0.50 (Q3, adopted under D22).
- **B4 human forecasts:** prediction-market or survey forecasts made before results, where they exist (Chandrashekar et al. 2026; Transparent Replications on Manifold/Metaculus). No new human data are collected.

## 9. Controls and memorisation checks

- **Known-answer controls (D12, Amendment 1):** 20 effects with large multi-lab human estimates: 9 from Many Labs 1, 10 from Many Labs 2, and a placebo manipulation (white vs off-white cups). They run from d = −0.13 to d = 2.42 and include effects that failed to replicate. The list, the selection rule and the reason for every Many Labs 2 effect left out are in `docs/AMENDMENT_1.md`. Exact effect sizes and table references are written into each control file before the freeze (Q18, adopted under D22: the 10 verbatim Many Labs 1 controls are active; the flag and currency priming controls stay out, Q24); candidates are in `targets/controls/CANDIDATES.md`. They serve three purposes: the positive-control rule, the known-answer gate, and the calibrated shrinkage factor.
- **Disguised materials (D13, secondary):** for each target a disguised version of the materials (new names, places, products and wording; the same manipulation, numbers and answer options in the same order) is fixed before any silicon data exist. It is kept in `targets/disguises/<id>.yaml`, beside the verified spec, which stays untouched; a disguised answer option replaces the original at the same position, so the target option is carried over by position. Claude may draft a disguise for the PI, but each one must be approved by the PI (status APPROVED, with name and date; review page `screening/disguise_review.html`) and pass the automatic checks of `python oracle.py validate`: no study cue in the disguised prompts (D1), none of the original's surface terms listed in the file (D2), plus warnings for reused capitalised names (D3), changed numbers (D4) and runs of 10 or more words copied from the original (D5). The real freeze refuses a draft or a failing disguise (D26). The whole simulation of the primary model set is rerun on these (tag `disg`). If forecasts from disguised materials are as accurate as from the originals, memorisation of the published study is an unlikely explanation. The difference is reported per model. The registered memorisation signature is, per model, the change in absolute error against the published replication effect from original to disguised materials on findings coded `finding_famous` 1 or 2 (known in the subfield or textbook-famous; D24), compared with findings coded 0. (The exploratory validation showed a single memorising model is hidden in the pooled forecast but clear in this per-model comparison.)
- **Drift check:** at the end of data collection, `drift-check` re-asks a fixed random sample of 40 stored prompts per model with the same seeds and compares answers and provider fingerprints. Local vs hosted Llama 3.1 8B is a second drift comparison when a hosted copy is available (Groq dropped it on 2026-12-14; Q22).
- **Memorisation probe:** each model is asked at temperature 0 whether it knows the original study and how its replication turned out. The share of models that claim to know the outcome is logged per target. Sensitivity analysis: rescore excluding targets where any model claims to know it.
- **Training-data audit (optional):** OLMo's training data is public. Search it for target titles.

## 10. Robustness and sensitivity (all pre-registered, reported regardless of result)

1. Temperature 0.7 rerun of the primary model set (complete second forecast set, frozen alongside).
1b. Disguised-materials rerun of the primary model set (complete forecast set, frozen alongside; D13).
1c. Ungated forecast set (Amendment 1): the primary forecast with every model kept, scored on the same targets and dates and labelled secondary. It shows what the model checks change, and it leaves a registered forecast to score if no model passes them.
2. Specification curve: every single model × prompt cell scored on its own. Shows whether one lucky prompt or model drives the result.
3. Leave-one-model-family-out.
3b. Newer-model set (decided 2026-12-14; date rule per model since D27): the complete forecast pipeline is rerun with the robustness model set and frozen alongside (main questions only: since Amendment 1 these models do not repeat the temperature 0.7 and disguised reruns). All hypotheses are tested on the primary set only; the robustness set is reported next to it with the same metrics, on the primary series' stop date (`score --model-set robustness --stop-date <primary stop date>`). The post-cutoff date rule is applied per model: a robustness model is never asked about, and never scored on, a post-cutoff target whose results were first public on or before its own training cutoff, and each target's robustness forecast pools only the models that may forecast it. Every metric is also given on the targets that all robustness models may forecast (subset `all_models_eligible`). On 2026-12-15 this left 12 of the 19 targets for the robustness set: Qwen 2.5, Mistral Nemo and gpt-oss-120b 12 each, Gemma 4 11, and Qwen 3.8 27B only the 2 live targets, so 2 targets have all five models; `python oracle.py validate --model-set robustness` prints the current split.
4. By arm (live vs post-cutoff).
5. Excluding targets with memorisation flags.
6. Calibrated vs raw shrinkage; assurance vs power-ensemble.
7. All three success rules.

## 11. Statistical power (simulation: `python oracle.py power`)

Scenario: silicon AUC ≈ 0.67–0.70, p-value + N baseline AUC ≈ 0.61, modest predictability, 2,000 simulations.

| Targets | Brier beats p+N | Adds info beyond p+N | AUC > 0.5 |
|---|---|---|---|
| 60 | 19–32% | 56–76% | 68–87% |
| 90 | 24–52% | 75–92% | 86–96% |
| 120 | 33–61% | 83–97% | 94–98% |

Fresh run for the target-count decision (2026-12-15; 1,000 simulations per cell; `docs/power_by_target_count_2026-12-15.csv`): at silicon signal r = 0.75 (AUC ≈ 0.68) the power of H1 is 0.351 with 19 targets, 0.412 with 30, 0.530 with 45, 0.633 with 60 and 0.803 with 90. Hence the rolling waves of section 5.5.

So the Brier comparison needs about 200 or more targets (several waves). The incremental-validity test is adequately powered at about 90 targets. The live arm alone (~20–30 targets) can detect only large effects; that is why the two-arm design was chosen.

## 11b. Why silicon fails (pre-specified secondary analysis)

Ten study features (`config/features.yaml`) are coded for every target before the freeze. Four judgement features are coded by two independent coders, blind to silicon results and outcomes, and Cohen's κ is reported. After scoring, each feature is tested as a moderator of (a) the silicon–human gap (d_silicon − d_replication; random-effects meta-regression) and (b) absolute forecast error (OLS), with Holm correction.

## 11c. Open benchmark

The frozen target pack (no outcomes) is released under CC BY 4.0 (`benchmark-export`). Outside forecasters commit a SHA-256 hash before the deadline and reveal later (`benchmark-check`). Everyone, including the silicon forecasts and the baselines, is scored on the same targets (`benchmark-score`). A forecast counts for a target only if it was committed before that target's outcome became public. Benchmark results are descriptive and are not part of the confirmatory tests.

## 11d. Registered Report route

The study is submitted as a Stage 1 Registered Report (`docs/STAGE1_MANUSCRIPT.md`; venue: PCI RR, Q12 adopted under D22). To protect live targets that might report during review, a Wave 0 forecast set is frozen and registered on OSF before submission (Q13). Later waves follow section 5.5; the first after in-principle acceptance. All waves are reported.

## 12. Timeline

| When | What |
|---|---|
| Weeks 1–3 | Source and screen targets; transcribe specs; verify model cutoffs and pin model versions |
| Week 3 | Pilot on **controls only** (`make pilot`), to check parsing and rate limits. No pilots on real targets. |
| Week 4 | Full simulation, 0.7 rerun, analysis, report → **freeze → OSF registration (Wave 0)** |
| Every 6 months | Enter outcomes that have appeared; interim track record only (no confirmatory tests), labelled interim |
| Later waves | Section 5.5: live targets frozen as soon as they pass screening; post-cutoff targets batched, at least one wave every 3 months while sourcing continues |
| Main test | Once, when 60 targets count or on 2028-12-31, whichever is earlier (section 5.5, D25). This replaces the earlier rule "when 80% of live targets have reported, or on 2028-12-31" (Q6) |
| Updates | Targets that count after the stop date are scored in labelled updates, never merged into the main test |

## 13. Deviations

Any deviation from this protocol after the freeze is logged in `docs/DEVIATIONS.md`, with date, reason and expected impact, and reported in the paper. The original analysis is always also reported.

**Uninformative measures are reported, not replaced.** If a registered check (known-answer gate, collapse rule, drift check) shows that a model or a measure carries no information, its registered results are still shown in full, marked "uninformative", and excluded from interpretation. A replacement model or measure may be added only as an exploratory analysis, labelled as such. (Lesson from the PI's music study, where a CLAP checkpoint failed silently.)

## 14. Reproducibility

The whole pipeline is deterministic given the master seed and the stored raw replies. Hosted APIs may not honour seeds exactly, so **the raw replies, not the API, are the record**. Anyone can recompute every number from `bundle.tar.gz` with `python oracle.py analyze` and check every hash with `python oracle.py verify`.

- **Exact environment:** `requirements.lock` pins every package version; the `Dockerfile` builds the same environment anywhere.
- **Triple verification (`verify-run`)**, run before every freeze and reported at the top of each report:
  1. *Provenance:* a sample of every response file is rebuilt from the target files and master seed (persona, condition, prompt SHA-256, call seed) and re-scanned for leaks.
  2. *Independent recomputation:* pooled effects (statsmodels or a second implementation), forecast probabilities (numerical integration instead of the closed form), and after scoring the Brier score, AUC (scikit-learn or Mann–Whitney) and the H1 likelihood-ratio statistic (statsmodels or BFGS; for a Firth fit, direct optimisation of the penalised likelihood) are recomputed with different code.
  3. *Re-execution:* the full analysis is re-run from the raw replies in a fresh folder and must reproduce the predictions exactly.
- **Future-data guard:** target files may not contain any replication result field (effect, p, outcome, success); the loader refuses them. Outcomes enter only through `outcomes/outcomes.csv`, which no step before `score` reads.

## 14b. Exploratory validation (before registration)

Before registration, the full pipeline was run on synthetic worlds where the truth is known (`scripts/exploratory_validation.py`; results in `docs/EXPLORATORY_VALIDATION.md`). This is exploratory, uses no language model, and makes no claim about real silicon samples. It shows whether the machinery recovers injected effects, whether each guard catches what it should, and the false-positive rate and power of H1.

## 15. References (from the project brief and standard sources)

- Argyle, L. P., et al. (2023). Out of one, many: Using language models to simulate human samples. *Political Analysis*.
- Cui, Z., et al. (2024). Silicon-sample re-run of 154 psychology experiments with GPT-4.
- Saynova, et al. (2025). Simulated participants to flag non-replicable studies (14 studies).
- Holtdirk, et al. (2026). LLM agents re-running analyses of 169 SCORE studies.
- Klein, R. A., et al. (2014). Investigating variation in replicability: A "Many Labs" replication project. *Social Psychology*.
- Dreber, A., et al. (2015). Using prediction markets to estimate the reproducibility of scientific research. *PNAS*.
- Gordon, M., et al. (2021). Predicting replicability: Analysis of survey and prediction market data from large-scale forecasting projects. *PLOS ONE*.
- Chandrashekar, S. P., et al. (2026). Using prediction markets and forecasting surveys to predict 28 replication outcomes. *Royal Society Open Science*, 13. doi:10.1098/rsos.250377
- Simonsohn, U. (2015). Small telescopes. *Psychological Science*.

*(Full citations for Cui, Saynova and Holtdirk to be completed by the PI from the original papers.)*
