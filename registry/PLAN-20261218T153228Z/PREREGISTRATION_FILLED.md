# OSF Pre-registration: ready-to-paste answers

Template: **OSF Preregistration** (the standard OSF template). Each heading below is one field of the form. Text in braces was filled in by `python scripts/fill_prereg.py registry/<PLAN-id>` from the plan lock (`plan.json`, D29).

Registration happens in two locked steps (D29). **Step 1, this registration:** the plan, code, configuration, target materials and documents are fingerprinted (`python oracle.py lock-plan`) and registered before any model is run on a target. **Step 2:** the models are run with exactly this code, the forecasts are frozen (`python oracle.py freeze`, which refuses to run if any locked file changed), and the forecast fingerprints are registered on OSF as a linked registration before any outcome is entered. A target's lock date is the date of step 2.

---

## Study Information

**Title**
The Replication Oracle: Prospective silicon-sample forecasts of replication outcomes in psychology (Wave 0)

**Authors**
KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent); ORCID: https://orcid.org/0009-0008-5261-043X
1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK
2) Independent researcher
Conducted independently; not an official Brunel University London project.

**Description**
We test whether open-weight language models, role-playing participants matched to a replication's planned sample, can forecast which findings will replicate. Every forecast is registered before the replication outcome is known. Live arm: replications not yet reported. Post-cutoff arm: replications first made public after the training cutoff of every model in the primary (confirmatory) set. This registration locks the plan, code, configuration, target materials and documents by SHA-256 (plan root hash `3f4821c5bc9f25dd2cf29d02241bc089618b26f86ae75732788c809a779bb0fb`) before any model has been run on any target. The forecasts and every raw model reply are fingerprinted and registered in a second, linked registration before any outcome is entered. Forecasts are compared with a p-value + sample-size baseline, a base rate, and public human forecasts where they exist. Code, data and documents: github.com/keyur140/Replication-Oracle-

**Hypotheses**
H1 (primary): Silicon forecasts add information about replication success beyond the original p-value and N. Test: logistic regression of success on logit(p-value + N forecast) and logit(silicon forecast); one-sided likelihood-ratio test that the silicon coefficient is > 0, α = .05. If the maximum-likelihood fit shows complete or quasi-complete separation (detected automatically), the Firth-penalised likelihood-ratio test (Heinze & Schemper, 2002) is used instead and both fits are reported (Q21, adopted under the PI's sign-off D22).
H1-Brier (secondary): Silicon forecasts have a lower Brier score than the p-value + N baseline (paired bootstrap; 95% CI of the difference below 0).
H1b: Silicon forecasts have AUC > 0.5.
H2: The pooled silicon effect size correlates positively with the replication effect size (Spearman, one-sided).
H3: A larger standardised discrepancy between the original effect and the silicon effect predicts lower replication success, controlling for the logit of the p-value + N baseline (logistic regression; 95% bootstrap CI of the coefficient below 0).
Primary success rule: same direction as the original and p < .05.

## Design Plan

**Study type**
Other: prospective forecasting study using simulated (LLM) participants; no human participants are recruited.

**Blinding**
Live arm: outcomes do not exist at the forecast freeze; a live target whose results appear before its forecasts are registered is flagged and kept out of the confirmatory tests. Post-cutoff arm: outcomes are entered only after the forecast freeze. The pipeline is fully automated, and no parameter can be tuned after outcomes are seen (enforced by the hash manifest).

**Study design**
For each target finding we run every enabled model (primary set: llama3.1:8b-instruct-q8_0 [sha256:b158ded76fa05be6bce8a682099ce5df8c5571340a04cf63a2923464679db576], meta-llama/llama-3.3-70b-instruct [hf:6f6073b423013f6a7d4d9f39144961bfbfbc386b], olmo2:13b-1124-instruct-q8_0 [sha256:54d0ec72e884e2768d30e5b59d16830df268a71f222cf19ffba5ff7939287c85], phi3:14b-medium-4k-instruct-q8_0 [sha256:87e27f01007b6f05e1cf8e186ca6e91062346294bd2dadef4e547ded690ece7f]; robustness set: qwen/qwen-2.5-72b-instruct [hf:495f39366efef23836d0cfae4fbe635880d2be31], mistralai/mistral-nemo [hf:04d8a90549d23fc6bd7f642064003592df51e9b3], gemma-4-31b-it [hf:842da3794eaa0b77d5f08bae87a17459d91ff475], qwen/qwen3.8-27b [hf:37561816e66b5b9153b1b64c10968c18c1e6f4a0], openai/gpt-oss-120b [hf:b5c939de8f754692c1647ca79fbf85e8c1e70f8a]) × 3 prompt styles (first-person persona, interview profile, minimal) × N silicon participants. N matches the replication's planned N per condition (clipped 50–400). The design copies the replication: between-subjects designs use balanced block randomisation; within-subjects designs use a seeded random order of conditions. Temperature 1.0 is primary; temperature 0.7 is a full robustness rerun.

**Randomization**
All randomness derives from master seed 20261025 through SHA-256: personas, condition assignment, item order, per-call seeds and bootstraps.

## Sampling Plan

**Existing data**
Registration prior to analysis of the data. Live arm: outcome data do not yet exist. Post-cutoff arm: outcome data exist publicly but have not been coded or analysed by the authors; materials were transcribed from Stage 1 protocols or materials files, not from results.

**Explanation of existing data**
Post-cutoff targets were chosen by a mechanical date rule: results first public after 2023-12-31, the latest training cutoff in the primary (confirmatory) model set. In the newer robustness set the rule is applied per model (D27): a model is never asked about, or scored on, results that were public on or before its own training cutoff. The PI may have incidental knowledge of some outcomes. Mitigations: (1) all eligible effects from listed sources are included; (2) the pipeline has no free parameters after freezing; (3) arms are reported separately.

**Data collection procedures**
Silicon data are generated through OpenAI-compatible APIs (providers: google, groq, openrouter) and three local models run through Ollama (Llama 3.1 8B, OLMo 2 13B, Phi-3 medium) whose file digests are pinned and checked before every run; hosted models are pinned to their Hugging Face weights commit and the provider-reported model id is stored with every reply. Before any call, each prompt passes a leak scan (no "replication", project names, OSF links or original author surnames). Every raw reply is stored with the seed, prompt hash, and the model ID and fingerprint reported by the provider. Hosted APIs may not honour seeds exactly, so the stored replies are the authoritative record.

**Sample size**
19 targets (2 live, 17 post-cutoff) plus 10 controls. Silicon N per target and condition as described above.

**Sample size rationale**
Targets: all eligible findings from the listed sources, accrued in rolling locked waves (PROTOCOL section 5.5, decision D25). Simulated power for H1: 75–92% at 90 targets (silicon AUC 0.67–0.70 vs baseline 0.61); see runs/power_analysis.csv. A fresh run for the target-count decision (1,000 simulations per cell, docs/power_by_target_count_2026-12-15.csv) gives, at silicon signal r = 0.75 (AUC ≈ 0.68): 0.351 with 19 targets, 0.633 with 60 and 0.803 with 90. The simulations treat targets as independent; several targets come from one paper, so a one-target-per-study sensitivity run is reported. Exploratory validation: minimum detectable silicon AUC ≈ 0.68 at 80% power with 90 targets; false-positive rate ≈ 2% (docs/EXPLORATORY_VALIDATION.md). Silicon N matches the replication so that "significant in silicon" has comparable meaning.

**Stopping rule**
Rolling locked waves (PROTOCOL section 5.5, D25). Each wave is frozen and registered before any of its outcomes is entered; a wave's lock date is the later of its freeze date and its OSF registration date. A target counts from the later of its wave's lock date and the date its outcome became public. The stop date is the first date on which 60 targets count, or 2028-12-31, whichever is earlier. The confirmatory tests run once, on every scorable target that counts on or before the stop date (ties included). The stop date depends on dates only, never on results. Before it, scoring runs are labelled interim and show the track record without the confirmatory tests. Targets that count later are scored in labelled updates, never in the main test. Code: src/oracle/waves.py; `python oracle.py waves` shows the count.

## Variables

**Manipulated variables**
Per target: the original experimental conditions (verbatim). Across the study: model family and prompt style (robustness factors).

**Measured variables**
Per silicon participant: the dependent variable of the original study (choice, Likert or numeric), in strict JSON. Per target: replication outcome (effect d, SE, p) taken from the published replication.

**Indices**
Effect d per cell (log-OR × √3/π for binary outcomes; Hedges' g for continuous; d_z for within-subject designs). Pooled with DerSimonian–Laird random effects across cells. Forecast P(replicate) = Φ((m − 1.96·se_rep)/√(se_rep² + s² + max(τ², 0.2²))).

## Analysis Plan

**Statistical models**
Logistic regression with likelihood-ratio test (H1); Brier score, log loss, AUC, calibration intercept/slope; paired bootstrap (10,000 resamples) comparing silicon with each baseline; Spearman correlation and MAE for effect sizes; logistic regression for H3.

**Transformations**
All effects converted to signed Cohen's d (positive = original direction). Conversion formulas are recorded in each target file.

**Inference criteria**
One-sided α = .05 via bootstrap CIs as stated in Hypotheses. No correction across H1–H3, because they are distinct questions; H1 (incremental validity) is the single primary test.

**Data exclusion**
Mechanical rules applied before forecasting, in this order: (1) a cell is dropped if > 20% of replies are unparseable; (2) a cell is dropped if in every condition > 95% of answers are identical (answer collapse); (3) a model is dropped if it fails all positive controls; (4) known-answer gate: a model is dropped and reported as uninformative unless its pooled control effects rank with the known human effects of the 12 controls (Spearman ρ > 0, one-sided p < .05, ≥ 10 usable controls); dropped models are never replaced after the fact; (5) a target needs ≥ 3 cells. Live targets whose results became public on or before their wave's lock date are flagged and kept out of the confirmatory tests.

**Missing data**
Targets whose replications have not reported by the stop date are listed; they are scored in labelled updates when they report and never enter the main test. Unparseable replies are excluded at participant level and their rate is reported.

**Exploratory analysis**
Spec curve by model × prompt; leave-one-family-out; complete rerun with a second, newer set of open-weight models (the primary set is confirmatory; in the newer set the post-cutoff date rule is applied per model, D27, and the set is reported on the primary stop date, also on the targets every newer model may forecast); by arm; excluding memorisation-flagged targets; calibrated vs raw; temperature 0.7; disguised-materials rerun (accuracy and agreement vs primary, per model); drift re-ask check; local vs hosted Llama 3.1 8B (when a hosted copy is available, Q22); secondary success rules; replication moderators.

## Other

Plan root hash (SHA-256): `3f4821c5bc9f25dd2cf29d02241bc089618b26f86ae75732788c809a779bb0fb`
Plan bundle hash (SHA-256): `5bd1d3670692bf4301659ec262a95a96ec75b2dabe61a6ea46f2d684a3201ab2`
Plan lock ID: `PLAN-20261218T153228Z`, created `2026-12-18T15:32:29Z`; 158 files hashed; software version 1.7.0
Verification: `python oracle.py status --plan registry/PLAN-20261218T153228Z` prints MATCHES_PLAN_LOCK, or `sha256sum -c MANIFEST.sha256` from the repository root
Step 2: the forecast freeze (`registry/freeze-<utc>/`) records this plan root hash in its `freeze.json` and is registered on OSF as a linked registration before any outcome is entered.
Protocol: `docs/PROTOCOL.md` (inside the bundle). Decisions log: `docs/DECISIONS.md`.
Exploratory validation of the pipeline on synthetic data (completed before registration, no language model used): `docs/EXPLORATORY_VALIDATION.md`.
Triple verification of every run before the forecast freeze: `runs/<run>/verification/verify_*.json`.
Uninformative measures: if a registered check shows a model or measure carries no information, its registered results are reported in full and marked uninformative; any replacement is exploratory.
Use of AI tools: the research idea, questions, hypotheses and design choices are the author's. The code and the plan were written with help from an AI assistant (Claude, by Anthropic) under the author's direction and reviewed by the author, who takes full responsibility (see `docs/DECISIONS.md`). Where the author adopted the assistant's recommended default, the decision log says so (D22).
