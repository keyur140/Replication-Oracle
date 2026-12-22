# OSF Pre-registration: ready-to-paste answers

Template: **OSF Preregistration** (the standard OSF template). Each heading below is one field of the form. Text in `{braces}` is filled in by `python scripts/fill_prereg.py registry/<PLAN-id>` from the plan lock (`plan.json`, D29).

Registration happens in two locked steps (D29). **Step 1, this registration:** the plan, code, configuration, target materials and documents are fingerprinted (`python oracle.py lock-plan`) and registered before any model is run on a target. **Step 2:** the models are run with exactly this code, the forecasts are frozen (`python oracle.py freeze`, which refuses to run if any locked file changed), and the forecast fingerprints are registered on OSF as a linked registration before any outcome is entered. A target's lock date is the date of step 2.

---

## Study Information

**Title**
The Replication Oracle: Prospective silicon-sample forecasts of replication outcomes in psychology (Wave {wave_number})

**Authors**
KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent); ORCID: https://orcid.org/0009-0008-5261-043X
1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK
2) Independent researcher
Conducted independently; not an official Brunel University London project.

**Description**
We test whether open-weight language models, role-playing participants matched to a replication's planned sample, can forecast which findings will replicate. Every forecast is registered before the replication outcome is known. Live arm: replications not yet reported. Post-cutoff arm: replications first made public after the training cutoff of every model in the primary (confirmatory) set. This registration locks the plan, code, configuration, target materials and documents by SHA-256 (plan root hash `{plan_root_hash}`) before any model has been run on any target. The forecasts and every raw model reply are fingerprinted and registered in a second, linked registration before any outcome is entered. Forecasts are compared with a p-value + sample-size baseline, a base rate, and public human forecasts where they exist. Code, data and documents: github.com/keyur140/Replication-Oracle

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
For each target finding we run every enabled model ({models}) × 3 prompt styles (first-person persona, interview profile, minimal) × N silicon participants. N matches the replication's planned N per condition (clipped 50–400). The design copies the replication: between-subjects designs use balanced block randomisation; within-subjects designs use a seeded random order of conditions. Temperature 1.0 is primary. The primary models answer everything two more times: at temperature 0.7 (a full robustness rerun) and with disguised texts. The robustness models answer the main questions once (Amendment 1).

**Randomization**
All randomness derives from master seed {master_seed} through SHA-256: personas, condition assignment, item order, per-call seeds and bootstraps.

## Sampling Plan

**Existing data**
Registration prior to analysis of the data. Live arm: outcome data do not yet exist. Post-cutoff arm: outcome data exist publicly but have not been coded or analysed by the authors; materials were transcribed from Stage 1 protocols or materials files, not from results.

**Explanation of existing data**
Post-cutoff targets were chosen by a mechanical date rule: results first public after {latest_cutoff}, the latest training cutoff in the primary (confirmatory) model set. In the newer robustness set the rule is applied per model (D27): a model is never asked about, or scored on, results that were public on or before its own training cutoff. The PI may have incidental knowledge of some outcomes. Mitigations: (1) all eligible effects from listed sources are included; (2) the pipeline has no free parameters after freezing; (3) arms are reported separately.

**Data collection procedures**
Silicon data are generated through OpenAI-compatible APIs (providers: {providers}) and three local models run through Ollama (Llama 3.1 8B, OLMo 2 13B, Phi-3 medium) whose file digests are pinned and checked before every run; hosted models are pinned to their Hugging Face weights commit, each OpenRouter model is asked through one fixed host company, and the provider-reported model id and host are stored with every reply. Before any call, each prompt passes a leak scan (no "replication", project names, OSF links or original author surnames). Every raw reply is stored with the seed, prompt hash, and the model ID and fingerprint reported by the provider. Hosted APIs may not honour seeds exactly, so the stored replies are the authoritative record.

**Sample size**
{n_targets} targets ({n_live} live, {n_post} post-cutoff) plus {n_controls} controls. Silicon N per target and condition as described above.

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
Effect d per cell (log-OR × √3/π for binary outcomes; Hedges' g for continuous; d_z for within-subject designs). The size of d is capped at 10 before the small-sample correction. Pooled with DerSimonian–Laird random effects across cells. Forecast P(replicate) = Φ((m − 1.96·se_rep)/√(se_rep² + s² + max(τ², {tau_floor}²))).

## Analysis Plan

**Statistical models**
Logistic regression with likelihood-ratio test (H1); Brier score, log loss, AUC, calibration intercept/slope; paired bootstrap ({bootstrap_reps} resamples) comparing silicon with each baseline; Spearman correlation and MAE for effect sizes; logistic regression for H3.

**Transformations**
All effects converted to signed Cohen's d (positive = original direction). Conversion formulas are recorded in each target file.

**Inference criteria**
One-sided α = .05 via bootstrap CIs as stated in Hypotheses. No correction across H1–H3, because they are distinct questions; H1 (incremental validity) is the single primary test.

**Data exclusion**
Mechanical rules applied before forecasting, in this order: (1) a cell is dropped if > 20% of replies are unparseable; (2) a cell is dropped if in every condition > 95% of answers are identical (answer collapse); (3) a model is dropped if it fails all positive controls; (4) known-answer gate: a model is dropped and reported as uninformative unless its pooled control effects rank with the known human effects of the 20 controls (Spearman ρ > 0, one-sided p < .05, ≥ 10 usable controls; a model with fewer usable controls has not passed); dropped models are never replaced after the fact; (5) a target needs ≥ 3 cells. Live targets whose results became public on or before their wave's lock date are flagged and kept out of the confirmatory tests.

**Missing data**
Targets whose replications have not reported by the stop date are listed; they are scored in labelled updates when they report and never enter the main test. Unparseable replies are excluded at participant level and their rate is reported.

**Exploratory analysis**
Ungated forecast set (every model kept, whether or not it passed the model checks; labelled secondary); spec curve by model × prompt; leave-one-family-out; complete rerun with a second, newer set of open-weight models (the primary set is confirmatory; in the newer set the post-cutoff date rule is applied per model, D27, and the set is reported on the primary stop date, also on the targets every newer model may forecast); by arm; excluding memorisation-flagged targets; calibrated vs raw; temperature 0.7 (primary models); disguised-materials rerun (primary models; accuracy and agreement vs primary, per model); drift re-ask check; local vs hosted Llama 3.1 8B (when a hosted copy is available, Q22); secondary success rules; replication moderators.

## Other

Amendment 1 (2026-12-22), made after a pilot of Llama 3.3 70B on the ten registered controls and before any model was asked about a target or any outcome was opened: ten known-answer controls added from Many Labs 2 (20 in total, pass mark unchanged); a model with fewer than 10 usable controls has not passed the known-answer gate; a labelled secondary forecast set keeps every model; one fixed host for each OpenRouter model; three robustness models moved from free services, whose limits are too small for the run, to OpenRouter; the five robustness models answer the main questions once, and the temperature 0.7 and disguised reruns are for the four primary models; the cap of 10 on an effect size also covers cells with almost no spread; a failed call is asked again with the same seed and never counted as an answer; corrected cost estimate and novelty wording. Reasons and evidence: `docs/AMENDMENT_1.md`; log: `docs/DEVIATIONS.md`. The plan first registered (root hash 1ad976f6e57514103912ef781518deb89a091743ac4cdc8c8e688bb646d78b3f) stays public and unchanged.
Plan root hash (SHA-256): `{plan_root_hash}`
Plan bundle hash (SHA-256): `{plan_bundle_hash}`
Plan lock ID: `{plan_id}`, created `{plan_utc}`; {n_files} files hashed; software version {version}
Verification: `python oracle.py status --plan registry/{plan_id}` prints MATCHES_PLAN_LOCK, or `sha256sum -c MANIFEST.sha256` from the repository root
Step 2: the forecast freeze (`registry/freeze-<utc>/`) records this plan root hash in its `freeze.json` and is registered on OSF as a linked registration before any outcome is entered.
Protocol: `docs/PROTOCOL.md` (inside the bundle). Decisions log: `docs/DECISIONS.md`.
Exploratory validation of the pipeline on synthetic data (completed before registration, no language model used): `docs/EXPLORATORY_VALIDATION.md`.
Triple verification of every run before the forecast freeze: `runs/<run>/verification/verify_*.json`.
Uninformative measures: if a registered check shows a model or measure carries no information, its registered results are reported in full and marked uninformative; any replacement is exploratory.
Use of AI tools: the research idea, questions, hypotheses and design choices are the author's. The code and the plan were written with help from an AI assistant (Claude, by Anthropic) under the author's direction and reviewed by the author, who takes full responsibility (see `docs/DECISIONS.md`). Where the author adopted the assistant's recommended default, the decision log says so (D22).
