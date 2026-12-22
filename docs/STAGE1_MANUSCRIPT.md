# Can Language Models Forecast Replication Before It Happens? A Prospective, Pre-registered Test of Silicon-Sample Replication Forecasts, with an Open Benchmark

**Stage 1 Registered Report: DRAFT for PI revision**
Target venue: Peer Community In Registered Reports (PCI RR), then a PCI RR-friendly journal (Q12, adopted under D22)

KEYUR SHAILESHKUMAR PATEL¹ ², KP26 Research Lab (independent) · ORCID: https://orcid.org/0009-0008-5261-043X
¹ MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK
² Independent researcher
Conducted independently; not an official Brunel University London project.

> **Notes for the PI (delete before submission).**
> 1. Passages marked ✍️ need your own voice and judgement: motivation, framing, your prior work. Reviewers can tell boilerplate from conviction.
> 2. Fill in every `{brace}`.
> 3. Check every citation against the original paper. The three silicon-sample papers are cited from the project brief, not yet checked.
> 4. Most journals now require an AI-use statement: see the end.

---

## Abstract (≈ 250 words)

Large replication projects show that many published findings in psychology do not hold up, but replications are slow and costly. Language models that simulate human participants ("silicon samples") reproduce many classic effects, which raises a practical question: could they flag findings likely to fail **before** money is spent on replication? Tests of this idea on replications have been retrospective. The replication outcomes were already known and may have been in the models' training data, so apparent accuracy may reflect memory rather than simulation. We propose a prospective test. For {N≈60–100} findings, we will forecast replication success and effect size using open-weight language models from at least four model families, three prompt styles, and simulated participants matched to each replication's planned sample. Targets are either (a) under replication with no results yet public or (b) replicated only after every model's training cutoff. All forecasts, code, materials and raw model outputs are fingerprinted with SHA-256 and registered before outcomes are coded. We test whether silicon forecasts carry information about replication beyond what the original p-value and sample size already provide (H1, incremental validity), whether silicon effect sizes track replication effect sizes (H2), and whether disagreement between silicon and original results is a warning sign beyond p and N (H3). Secondary analyses ask *when* silicon participants fail, using pre-registered, double-coded study features. We also release the frozen targets as an open benchmark, so that other models, prediction markets and experts can be compared on identical, prospective targets.

**Keywords:** replication, forecasting, large language models, silicon samples, metascience, registered report

---

## 1. Introduction

### 1.1 The cost of not knowing which findings are true
✍️ *(PI: 1–2 paragraphs in your own words on why this matters to you and to the field: wasted money, policies built on fragile findings, students learning effects that don't exist.)*

Coordinated replication projects have repeatedly found that a large share of published effects either fail to replicate or replicate with much smaller effect sizes (e.g. Open Science Collaboration, 2015; Klein et al., 2014, 2018; Camerer et al., 2018). Replication is the gold standard, but each study costs months and thousands of dollars. Only a small fraction of findings will ever be replicated directly. A cheap, early signal of which findings are fragile would let the field spend replication effort where it is most needed.

### 1.2 Forecasting replication
Humans can partly forecast replication outcomes. Prediction markets and surveys of researchers beat chance (Dreber et al., 2015; Camerer et al., 2018; Gordon et al., 2021; Chandrashekar et al., 2026). Simple statistical features of the original study, especially its p-value and sample size, carry much of that signal (Altmejd et al., 2019). Any new forecasting method must therefore be compared against this cheap statistical baseline, not just against chance.

### 1.3 Silicon samples
Language models prompted to answer as specific people reproduce many patterns of human survey and experimental data (Argyle et al., 2023; Aher et al., 2023). Cui et al. (2024) re-ran 154 psychology experiments with GPT-4 as participants and reproduced 76% of main effects, but with inflated effect sizes. Saynova et al. (2025) used simulated participants to flag non-replicable studies among 14 with known outcomes. Holtdirk et al. (2026) had language-model agents re-run the analyses of 169 SCORE studies. Ashokkumar et al. (2026) report that language models can predict the results of social science experiments. Love (2026) asked a language model directly how likely a claim was to replicate; on 57 high-powered SCORE replications its answers ranked the outcomes with an AUC of 0.84.

### 1.4 The gap: no registered forecast of replication outcomes
In many of these studies, the original findings and often the replication outcomes were public before the models were trained. A model may "reproduce" an effect because it has read the paper, the textbook summary, or the replication report, not because it simulates human cognition. Retrospective accuracy is therefore an upper bound of unknown size. The clean test is prospective: forecasts registered before outcomes exist (or on outcomes that could not have entered the training data), then scored. Recent work does this for neighbouring questions. Vivalt (2026) scored forecasts of treatment effects in economics, and Bauer et al. (2026) forecasts of moral-judgment experiments, on results that became public after the models' training cutoffs; Bafna et al. (2026) registered simulated answers to 22 new survey questions before people had answered them. To our knowledge (searches of 21 December 2026), no study has registered silicon-sample forecasts of *replication outcomes* before those outcomes were coded and tested whether they add to the original p-value and N.

### 1.5 The present study
We register silicon-sample forecasts for {N} findings that are either under replication with no results yet (live arm) or were replicated only after every model's training cutoff (post-cutoff arm). Every forecast is fixed by a cryptographic hash before outcomes are coded. We use only open-weight models, so anyone can repeat the work. Our forecasting rule has no free parameters after registration.

We ask three questions (Table 1). **H1:** Do silicon forecasts add information about replication success beyond the original p-value and N? **H2:** Do silicon effect sizes track replication effect sizes? **H3:** When silicon participants disagree with the original finding, is that a warning sign, over and above p and N? We also ask *when* silicon participants fail, and we release the targets as an open benchmark.

✍️ *(PI: one paragraph linking this to your earlier pre-registered work on model behaviour (OSF links), and why you are well placed to do it.)*

---

## 2. Methods

### 2.1 Overview and timeline
The study has five steps. (1) Identify and screen targets, and transcribe materials verbatim. (2) Run silicon participants. (3) Compute forecasts with a fixed rule. (4) Freeze and register (SHA-256, OSF). (5) Score as replications report. Steps 2–4 take place after Stage 1 in-principle acceptance (IPA), except for the safeguard below.

**Safeguard for live targets during review (Wave 0).** Live replications report on their own schedule. Some could report while this manuscript is under review. Before submission we will therefore freeze and register a Wave 0 forecast set, using exactly the pipeline described here. Live targets that report before IPA are scored from Wave 0 only and reported separately. After IPA, any reviewer-requested changes are applied and the main series starts with a wave that forecasts every approved target with the accepted pipeline. Targets found later join in rolling locked waves (PROTOCOL section 5.5, decision D25). All sets are reported in full. (Freezing a Wave 0 before submission was adopted under D22, Q13.) PCI RR's scheduled-review option, if available, would shorten this window.

**Level of bias control.** Live arm: outcome data do not exist at submission. Post-cutoff arm: outcome data exist publicly. The author has not coded or analysed them, but may have incidental knowledge of some. We will declare the appropriate PCI RR bias-control level for each arm **[check the current PCI RR guide]** and report the arms separately.

### 2.2 Targets
**Sources.** Live: Stage 1 Registered Report replications with in-principle acceptance and no Stage 2 (in particular the CORE project), Psychological Science Accelerator projects, AMPPS Registered Replication Reports, CREP, and OSF Registries. Post-cutoff: CORE replications published in 2025–26, the FORRT Replication Database, Transparent Replications, and the 28 replications forecast by Chandrashekar et al. (2026).

**Inclusion.** (1) A preregistered direct or close replication of an identifiable original effect. (2) Live: no results public at freeze. Post-cutoff: the first public appearance of results (preprint, Stage 2 submission or article) is after the latest training cutoff of any model in the primary (confirmatory) set; in the robustness set each model forecasts only targets whose results appeared after its own cutoff (D27). (3) The full procedure can be presented as text. (4) Verbatim materials are available. (5) The original reports enough to derive d, N and p.

**Exclusion.** Infant, animal, neural, physiological, reaction-time and behavioural-observation outcomes; real-time interaction or confederates; manipulations that need images, audio or physical props.

**Selection discipline.** Every effect from a listed source that passes screening is included. Screening decisions are recorded per target before the freeze. Post-cutoff materials are transcribed from Stage 1 protocols or materials files, never from results sections.

**Expected N.** On 2026-12-15, 19 targets had passed screening (2 live, 17 post-cutoff), after the main sources were exhausted at the 2023-12-31 training cutoff. Targets therefore accrue in rolling locked waves, and the main test runs once, when 60 targets count or on 2028-12-31, whichever is earlier (PROTOCOL section 5.5, decision D25).

### 2.3 Models
**Primary (confirmatory) set:** four open-weight models from three developers, all with training cutoffs no later than 31 December 2023: Llama 3.1 8B and Llama 3.3 70B (Meta), OLMo 2 13B (AI2; its training data are public) and Phi-3 medium (Microsoft). **Robustness set:** five newer open-weight models (Qwen 2.5 72B, Mistral Nemo, Gemma 4 31B, Qwen 3.8 27B and gpt-oss-120b), run through the complete pipeline and reported next to the primary set; each forecasts only the targets whose results first appeared after its own training cutoff (D27). Where a model card states no cutoff, the weights release date is used (D23). Llama 3.1 8B, OLMo 2 13B and Phi-3 medium run locally through Ollama with their file digests (SHA-256) pinned; the software refuses to run if an installed file differs, so these three models are exactly reproducible. The other six models are accessed through OpenRouter, each from one fixed host company and pinned to the published commit of its weights. Every reply records the model identifier and fingerprint that the provider reports. A model whose identity changes mid-run is rerun or excluded under a pre-registered rule. At the end of data collection a fixed sample of 40 stored prompts per model is re-asked with the same seeds (drift check); when a hosted copy of Llama 3.1 8B is available, comparing it with the local copy is a second check for silent changes.

### 2.4 Silicon participants
For each target, N simulated participants per condition match the replication's planned N per condition (clipped to 50–400). Each participant gets a demographic profile (age, gender, country, education, student status) drawn from the replication's described population. A single master seed drives everything (SHA-256 derivation): profiles, balanced block randomisation to conditions (between-subjects designs), order of conditions (within-subjects designs), and per-call seeds. Each participant is shown the verbatim materials in one of three prompt styles: first-person persona, survey interview, or minimal with no persona. All styles end with an identical instruction to answer in strict JSON. Before any call, each prompt is scanned for words that could signal that the study is famous or has been replicated (e.g. "replication", "Many Labs", OSF links, the replication project's name, the original first author's surname); a hit stops the run. Temperature is 1.0 (primary), top-p 1.0. A complete rerun of the primary set at temperature 0.7 is a pre-registered robustness check. Unparseable replies are re-asked up to twice with new seeds, then counted as missing.

### 2.5 From silicon data to forecasts
For every cell (target × model × prompt), we compute the effect as Cohen's d, signed so that positive means the original direction. Binary outcomes use log-OR × √3/π; continuous outcomes use Hedges' g; within-subject outcomes use d_z. We then apply mechanical quality rules, in order: a cell is dropped if more than 20% of its replies are unparseable; a cell is dropped if in every condition more than 95% of answers are identical (answer collapse); a model is dropped if it fails all positive controls; a model is dropped if it fails the **known-answer gate** (Section 2.7); a target needs at least 3 surviving cells. A model or measure that fails a registered check is reported in full and labelled uninformative; it is never replaced after the fact.

Cells are pooled by random-effects meta-analysis (DerSimonian–Laird), giving a mean *m*, SE *s* and between-cell variance τ². The forecast is the probability that the human replication, at its planned N, will be significant in the original direction:

  P(replicate) = Φ( (m − 1.96·se_rep) / √(se_rep² + s² + max(τ², τ_floor²)) ),  τ_floor = 0.20.

Disagreement among models and prompts (τ²) therefore pulls forecasts toward 0.5. No single model or prompt can dominate. The forecast has no parameters fitted to outcomes. The floor τ_floor sets the smallest uncertainty assumed about how far silicon effects sit from human ones, even when every model and prompt agrees. It was set to 0.20 d before any real data, after a synthetic sensitivity analysis showed that 0.10 gave over-extreme forecasts and that the H1 conclusion did not depend on the floor (Appendix A).

**Secondary forecasts.** (a) Calibrated: *m* is multiplied by a shrinkage factor, the median of the ratio of human to silicon effect over positive controls with known human effects, fixed before freeze. (b) Power ensemble: the mean of per-cell power.

### 2.6 Baselines
**B1** p-value + N: the effect implied by the original two-sided p and N, carried through the same formula with the original SE. **B2** (optional): logistic model on log₁₀p and log₁₀N, fitted to a historical replication dataset and frozen. **B3**: a constant base rate of 0.50. **B4**: public prediction-market or survey forecasts made before results were known, where they exist. No new human data are collected.

### 2.7 Controls and memorisation checks
**Known-answer controls.** Twenty effects with large multi-lab human estimates: nine from Many Labs 1 (Klein et al., 2014), ten from Many Labs 2 (Klein et al., 2018) and a placebo manipulation with an expected effect of zero. They run from d = −0.13 to d = 2.42 and include effects that did not replicate; `docs/AMENDMENT_1.md` lists each one with its table reference. **Known-answer gate.** Before any forecast counts, each model's pooled control effects must rank in the same order as the known human effects (Spearman ρ > 0, one-sided p < .05, at least 10 usable controls; a model with fewer has not passed). A pre-registration simulation showed that eight controls would wrongly drop a weak but informative model about a third of the time (Appendix A). The plan first held ten; ten more were added before any model saw a target, because a pilot showed that a large model can give nearly the same answer whoever it plays, which leaves too few usable controls (Amendment 1). This guards against a failure mode in which an automatic measure passes every software check but carries no information (the author met exactly this with an audio-text embedding model in an earlier preregistered study; Patel, 2026). **Disguised materials.** As a secondary check against memorisation, every target is also run with disguised materials: same manipulation and answer options, but new names, places, products and wording, written by the author before any silicon data existed. If disguised forecasts are as accurate as the originals, recall of the published study is an unlikely explanation. Each model is also asked, at temperature 0, whether it knows each original study and its replication outcome. Targets where any model claims to know the outcome are excluded in a pre-registered sensitivity analysis.

### 2.8 Outcomes
**Primary success rule:** a replication effect in the original direction with p < .05. Secondary rules: small telescopes (Simonsohn, 2015), and the original effect inside the replication's 95% prediction interval. Outcomes are coded from the published replication report into a fixed template after the freeze.

### 2.9 Registration and integrity
At freeze, the software computes SHA-256 hashes of all code, configuration, target materials, documentation, raw model replies and forecasts. It combines them into one root hash. Bundle and root hash are deposited in an OSF registration, optionally anchored with OpenTimestamps. Scoring software refuses to run unless every hash still matches. Before freezing, a triple verification runs: (1) provenance: sampled replies are rebuilt from the target files and master seed (persona, condition, prompt hash, call seed); (2) independent recomputation of pooled effects, forecast probabilities and scores with different code (numerical integration, statsmodels, scikit-learn); (3) re-execution of the full analysis from the raw replies. Package versions are pinned exactly and a Dockerfile is provided. Target files cannot hold any replication result; outcomes enter only after the freeze.

### 2.9b Exploratory validation of the pipeline
Before registration, the complete pipeline was run on three synthetic worlds with known truth (Appendix A; `docs/EXPLORATORY_VALIDATION.md`). No language model was used and no claim about real silicon samples follows from it. ✍️ *(PI: summarise the key validation numbers here, in your own words, after reading the appendix.)*

### 2.10 Study-feature coding (when does silicon fail?)
Each target is coded before the freeze on ten features (Table 2). Objective features (paradigm, domain, year, original N, sample WEIRDness) are coded by the PI. Four judgement features are coded independently by two coders who are blind to silicon results and outcomes: explicit information vs subtle framing; dependence on emotion or embodiment; salience of a "normative" answer; and fame of the finding. Agreement is reported as Cohen's κ.

### 2.11 Open benchmark
The frozen target pack (materials and original statistics, no outcomes) is released under CC BY 4.0 with a submission deadline before the earliest expected report. Outside forecasters (other AI systems, markets, experts) commit a SHA-256 hash of their forecasts publicly before the deadline and reveal the file later. A forecast counts for a target only if it was committed before that target's outcome became public. Benchmark results are reported descriptively and are not part of H1–H3.

### 2.12 Analysis plan
Table 1 is the design table. All bootstraps use 10,000 resamples with a fixed seed.

**Sensitivity analyses** (all reported): temperature 0.7; each model × prompt cell alone (specification curve); leave one model family out; by arm; excluding memorisation-flagged targets; calibrated vs raw; all three success rules.

**Feature analysis (secondary).** For each feature: a random-effects meta-regression of the silicon–human gap (d_silicon − d_replication), and OLS of absolute forecast error, with Holm correction across features.

### 2.13 Power
We simulated power (2,000 replications per cell; code: `oracle.py power`). Each target has a latent replication propensity; the silicon and baseline forecasts each see part of it, with correlated noise. Under a modest scenario (silicon AUC ≈ 0.67–0.70, p-value + N baseline AUC ≈ 0.61), H1 has 56–76% power with 60 targets, 75–92% with 90, and 83–97% with 120. Outright Brier superiority (H1-Brier) has only 24–52% power at 90 targets, which is why it is secondary. AUC > 0.5 has 86–96% power at 90 targets. If fewer than 30 targets are scored by the final date, H1–H3 are reported as underpowered and descriptive. A fresh run for the target-count decision (2026-12-15; 1,000 simulations per cell; `docs/power_by_target_count_2026-12-15.csv`) gives, at silicon signal r = 0.75 (AUC ≈ 0.68), H1 power of 0.351 with 19 targets, 0.412 with 30, 0.530 with 45, 0.633 with 60 and 0.803 with 90. Because eligible replications are scarce (19 approved when the main sources were exhausted), targets accrue in rolling locked waves and the main test runs once, when 60 targets count or on 2028-12-31, whichever is earlier (PROTOCOL section 5.5). ✍️ *(PI: insert the final power table from `runs/power_analysis.csv` with the scenario you consider most plausible.)*

### 2.14 Timeline
Stage 1 submission {month}. After IPA: simulation (≈ 2 weeks), freeze, registration, benchmark release. Interim track record every 6 months (no confirmatory tests before the stop date). Main test once, when 60 targets count or on 2028-12-31, whichever is earlier (PROTOCOL section 5.5); later outcomes go into labelled updates.

---

## Table 1. Design table (PCI RR format)

| Question | Hypothesis | Sampling plan | Analysis plan | Rationale for deciding the sensitivity of the test | Interpretation given different outcomes | Theory that could be shown wrong |
|---|---|---|---|---|---|---|
| Do silicon samples add information about replication beyond the original p-value and N? | **H1 (primary):** in logistic regression on logit(B1) and logit(silicon), the silicon coefficient > 0 | All eligible targets, accrued in rolling locked waves; main test when 60 count or on 2028-12-31, whichever is earlier (PROTOCOL 5.5); both arms pooled; live arm also alone if ≥ 20 | One-sided likelihood-ratio test, α = .05; bootstrap CI of the coefficient; Firth-penalised test if the fit separates | Simulation (`oracle.py power`): power 75–92% at 90 targets when silicon AUC ≈ 0.67–0.70 vs baseline 0.61 | Significant: silicon carries replication-relevant information that p and N miss, which supports silicon triage. Not significant: no evidence of added value; with power ≥ 80%, an incremental effect of the assumed size is unlikely | That LLM simulations carry replication-relevant information beyond simple statistics |
| Do silicon forecasts outperform the p-value + N baseline outright? | **H1-Brier (secondary):** Brier(silicon) < Brier(B1) | As H1 | Paired bootstrap of the Brier difference | Power only 24–52% at 90 targets; accumulates across waves | Reported with CI; a win would justify replacing, not just supplementing, statistical triage | — |
| Do silicon forecasts discriminate at all? | **H1b:** AUC > 0.5 | As H1 | Bootstrap CI of AUC | SE ≈ 0.055 at N = 90 | AUC > 0.5 with a null H1 means a signal that is redundant with p and N | — |
| Do silicon effect sizes track replication effect sizes? | **H2:** Spearman ρ > 0 | Targets with both effects | Spearman ρ, one-sided | ρ ≈ 0.26 detectable at 80% power with N = 90 | ρ > 0: silicon is informative about magnitude, not only sign | That silicon samples track effect magnitude |
| Is silicon–original disagreement a warning sign? | **H3:** coefficient on discrepancy *z* < 0, controlling for logit(B1) | As H1 | Logistic regression; bootstrap CI | Exploratory power; reported with CI | Supported: disagreement flags fragile findings beyond p and N | That silicon disagreement is merely noise |

## Table 2. Study features coded before the freeze

| Feature | Kind | Levels |
|---|---|---|
| Paradigm | objective | choice / rating / estimate / allocation / other text |
| Domain | objective | JDM / social cognition / moral / prosocial-economic / attitudes / other |
| Original year | objective | year |
| log₁₀ original N | objective | numeric |
| Original sample WEIRD | objective | 0/1 |
| Replication includes non-WEIRD samples | objective | 0/1 |
| Manipulation changes explicit information (vs subtle framing) | judgement, 2 coders | 0/1 |
| Effect depends on emotion or embodiment | judgement, 2 coders | 0/1 |
| Salient "normative" answer | judgement, 2 coders | 0/1 |
| Fame of finding | judgement, 2 coders | 0/1/2 |

---

## Data, code and materials availability
All code (Python, AGPL-3.0-only from version 1.3.0, with a commercial option; see COMMERCIAL.md), configuration, target materials, raw model outputs, forecasts and the benchmark pack will be public on OSF ({OSF link}) and GitHub ({link}). The Stage 1 snapshot is identified by its SHA-256 root hash {root hash}.

## Ethics
No human participants are recruited. The study uses publicly available materials and open-weight models. **[YOUR CALL: confirm with your institution that no ethics review is needed.]**

## AI-use statement
✍️ *(PI: state honestly how AI tools were used. Suggested: "The analysis software and an initial draft of this manuscript were prepared with assistance from an AI system (Claude, Anthropic). All design decisions were made by the author, who reviewed, edited and takes full responsibility for the content.")*

## References

- Patel, K. S. (2026). *Structured, score-like input conditioning for full-ensemble AI music generation: a preregistered computational study* [Preprint, version 1]. Preregistration: https://doi.org/10.17605/OSF.IO/AMBGF
*(to check and complete)*
- Aher, G., Arriaga, R. I., & Kalai, A. T. (2023). Using large language models to simulate multiple humans and replicate human subject studies. *ICML*.
- Altmejd, A., et al. (2019). Predicting the replicability of social science lab experiments. *PLOS ONE*, 14(12), e0225826.
- Argyle, L. P., et al. (2023). Out of one, many: Using language models to simulate human samples. *Political Analysis*, 31(3), 337–351.
- Ashokkumar, A., Hewitt, L. B., Ghezae, I., & Willer, R. (2026). Large language models can predict the results of social science experiments. *Nature*. https://doi.org/10.1038/s41586-026-10742-x
- Bafna, S., MacComas, M., Bäder, M., & Gligorić, K. (2026). Can LLM-simulated respondents pre-test survey questions? Evidence from preregistered prospective validation. *arXiv*. https://doi.org/10.48550/arXiv.2611.31532
- Bauer, O., de León Olsson, O., Erlandsson, A., & Västfjäll, D. (2026). Combined language-model forecasts outperform the best single method for predicting moral judgment experiments. *PsyArXiv*. https://doi.org/10.31234/kcape
- Camerer, C. F., et al. (2018). Evaluating the replicability of social science experiments in Nature and Science between 2010 and 2015. *Nature Human Behaviour*, 2, 637–644.
- Chandrashekar, S. P., Viganola, D., Dreber, A., Johannesson, M., Pfeiffer, T., Siegel, ?, & Feldman, G. (2026). Using prediction markets and forecasting surveys to predict 28 replication outcomes of classic articles in social psychology and judgement and decision making. *Royal Society Open Science*, 13. https://doi.org/10.1098/rsos.250377
- Cui, Z., et al. (2024). {check}
- Dreber, A., et al. (2015). Using prediction markets to estimate the reproducibility of scientific research. *PNAS*, 112(50), 15343–15347.
- Gordon, M., et al. (2021). Predicting replicability: Analysis of survey and prediction market data from large-scale forecasting projects. *PLOS ONE*, 16(4), e0248780.
- Hanley, J. A., & McNeil, B. J. (1982). The meaning and use of the area under a ROC curve. *Radiology*, 143, 29–36.
- Heinze, G., & Schemper, M. (2002). A solution to the problem of separation in logistic regression. *Statistics in Medicine*, 21(16), 2409–2419.
- Holtdirk, et al. (2026). {check}
- Klein, R. A., et al. (2014). Investigating variation in replicability: A "Many Labs" replication project. *Social Psychology*, 45, 142–152.
- Klein, R. A., et al. (2018). Many Labs 2. *AMPPS*, 1(4), 443–490.
- Love, B. C. (2026). Large language models predict which studies replicate by pattern recognition. *MetaArXiv*. https://doi.org/10.31222/osf.io/dntmq
- Open Science Collaboration (2015). Estimating the reproducibility of psychological science. *Science*, 349, aac4716.
- Saynova, et al. (2025). {check}
- Simonsohn, U. (2015). Small telescopes. *Psychological Science*, 26(5), 559–569.
- Tversky, A., & Kahneman, D. (1981). The framing of decisions and the psychology of choice. *Science*, 211, 453–458.
- Vivalt, E. (2026). Can artificial intelligence forecast treatment effects in economics? *arXiv*. https://doi.org/10.48550/arXiv.2610.38883
