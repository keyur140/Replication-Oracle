# Changelog

KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID https://orcid.org/0009-0008-5261-043X

## 1.8.0 (2026-12-22): Amendment 1
- **Amendment 1 to the registered plan** (`docs/AMENDMENT_1.md`, `docs/DEVIATIONS.md`), written after a pilot of Llama 3.3 70B on the ten registered controls and before any model was asked about a target:
  - ten known-answer controls added from Many Labs 2 (20 in total; `targets/controls/ML2_SELECTION.md` gives the rule and the reason for each of the 28 effects);
  - a model with fewer than 10 usable controls has not passed the known-answer gate (the code only warned before; the protocol text already said so);
  - `predictions_ungated.csv`: the same forecast with every model kept, always labelled secondary; frozen, verified and scored beside the primary forecast (`ungated_forecast_set.json`);
  - one fixed host per OpenRouter model; the host's name is stored with every reply and checked by `verify-run` (V1.3);
  - Gemma 4 31B, Qwen 3.8 27B and gpt-oss-120b moved from Google AI Studio and Groq, whose free limits are too small for the run, to one fixed OpenRouter host each;
  - the five robustness models answer the main questions once (`passes: [main]` in `config/models.yaml`); the temperature 0.7 and disguised reruns are for the primary models;
  - the ±10 cap on d also applies when the spread of answers is almost zero;
  - a failed call is asked again later with the same seed, a service error inside a reply is never counted as an answer, and `simulate` stops after 20 service errors in a row;
  - the memorisation probe allows 1,024 tokens per answer (150 before, too few for a model that thinks first);
  - commands run after a freeze are logged beside the frozen files (`score` wrote into the frozen log and then refused the freeze);
  - `budget` counts each model's passes and measures the length of the real prompts.
- Novelty wording corrected and recent related work cited in the Stage 1 draft and the project brief.
- New: `scripts/gate_with_20_controls.py` (simulation of the gate with 10 and 20 controls), `scripts/pilot_tables.py` with the raw pilot answers in `docs/pilot/2026-12-21/`, `scripts/host_load_test.py` with its result in `docs/pilot/2026-12-22/`, `scripts/run_queue.py` (collects the replies of one model in as many sittings as needed, then runs its memorisation probe and drift check), `scripts/merge_runs.py` (puts the replies of several computers into one run folder), `tools/osf_update_registration.py` (adds an amended plan to the OSF registration), `tools/make_wiki.py`, pictures `controls_known_effects.png` and `pilot_usable_controls.png`, and the Kaggle programs in `kaggle/`.
- 15 new tests (97 pass). No model has been run on a target and no outcome has been entered.

## 1.7.0 (2026-12-18)
- **Plan-first registration** (D29): `oracle.py lock-plan` writes `registry/PLAN-<utc>/` (MANIFEST.sha256 of every code, config, target, disguise, screening and document file; ROOT_HASH.txt; plan.json; bundle.tar.gz). `oracle.py status` reports MATCHES_PLAN_LOCK or the changed files. The forecast `freeze` refuses if the plan changed since the latest lock and records the plan root hash. `scripts/fill_prereg.py` fills the OSF text from the lock.
- **Every model revision pinned** (D30, closes Q7): local models by the SHA-256 of their registry.ollama.ai manifest; hosted models by the Hugging Face commit of their weights. Readiness: 0 blockers.
- **Hosted models on OpenRouter** (D30): Llama 3.3 70B kept in the primary set by the PI (card 2026-12-18, about 20 USD); Qwen 2.5 72B and Mistral Nemo moved too (robustness set).
- **Repository kit in the author's house style**: GitHub workflows (tests on Python 3.11 to 3.13 with `sha256sum -c`, wiki sync, OpenSSF scorecard), AUTHORS.yaml, .zenodo.json, SECURITY.md, CONTRIBUTING.md, ISSUES.md, docs/DEVIATIONS.md, wiki pages, README banner and badges, SHA256SUMS.txt (`tools/make_sha256sums.py`), PDFs of the main documents (`tools/make_pdfs.py`), OSF tools (`tools/osf_register_plan.py`, `tools/osf_upload.py`, adapted from EARLY-ACT KP26).
- **Documents for every reader, in the author's EARLY-ACT style**: `docs/INTRODUCTION.md` (three layers: easy words, using it, under the hood), `docs/PROJECT_BRIEF.md`, `docs/IMPACT.md`, `docs/MODEL_CARD.md`, an updated `docs/DATA_CARD.md`, and ten pictures in `docs/img/` drawn by `tools/make_visuals.py` from the package's own files (no outcome appears in any picture). Colourful PDFs of every document in `docs/pdf/`. README "In pictures" section; 16 wiki pages. The plan lock now also covers `docs/img/*.png` and `tools/*.py`.
- PROTOCOL 5b names all three local models; README key table reflects D30.
- 8 new tests (82 pass). Nothing is frozen or run on targets.

## 1.6.3 (2026-12-15)
- **All 19 disguises approved by the PI** on the review page (answers saved 2026-12-15T10:19:57Z, kept as `screening/disguise_review_answers_2026-12-15.json`; 19 approve, 0 change requests). `scripts/import_disguise_review.py` set status APPROVED with name and date. Checks: 0 FAIL, 1 expected WARN (D4, Fox & Rottenstreich S4). No wording changed. 80 tests pass. Nothing is frozen, registered, pushed or run on targets.

## 1.6.2 (2026-12-15)
- **Per-model date rule** (D27): in the robustness set, a model is never asked about, or scored on, a post-cutoff target whose results were first public on or before its own training cutoff (`simulate` skips the pair; `analyze` drops any such answers with the reason `results_public_before_model_cutoff`). Forecasts pool only the models that may forecast each target; `predictions.csv` records `n_models_eligible`, `models_eligible` and `n_models_in_set`, and scoring adds the subset `all_models_eligible`. The robustness set can now use 12 of the 19 targets instead of 2 (Qwen 2.5, Mistral Nemo and gpt-oss-120b 12 each, Gemma 4 11, Qwen 3.8 27B the 2 live ones). The primary set is unchanged: every primary model may forecast every approved target (tested).
- **Robustness set reports on the primary stop date**: `score --model-set robustness --stop-date <primary stop date>` (refused for the primary set, which sets its own stop date under D25).
- `validate` shows which models of the set may forecast each target; `budget` counts only the calls the date rule allows and adds up the local models, which share one computer (primary set: about 6 days of local running, not 2).
- Stage 1 draft and OSF prereg: the model paragraph now matches D23 (four primary models from three developers, five newer robustness models, three local models with pinned digests); the local vs hosted Llama 3.1 8B comparison is marked as needing a hosted copy (Q22).
- 6 new tests (80 pass). Nothing is frozen, registered, pushed or run on targets.

## 1.6.1 (2026-12-15)
- **Rolling locked waves** (D25, the PI's answer to Q28 on 2026-12-15): the 19 approved targets become Wave 0; targets that pass the same screening later join in new waves, each frozen and registered before its outcomes are entered. The confirmatory tests run once, on the main-test set: a target counts from the later of its wave's lock date and its outcome date, and the stop date is the first date on which 60 targets count, or 2028-12-31, whichever is earlier. Before the stop date, `score` is labelled INTERIM and does not compute the confirmatory tests (`--interim-tests` computes them, labelled). New `src/oracle/waves.py`; `score --freeze` takes every wave of one series (refuses mixed model sets or dry-run plus real freezes; the first wave that froze a target owns it; files changed between waves are listed); new `oracle.py waves`; `waves:` block in `config/study.yaml`; PROTOCOL section 5.5; OSF preregistration and Stage 1 text updated; the target count no longer blocks the Wave 0 freeze in `readiness`.
- **Disguised materials drafted** for all 19 targets (D26, refines Q20): `targets/disguises/<id>.yaml` beside each verified spec (specs unchanged), status DRAFT until the PI approves. New names, places, products and wording; the same manipulation, numbers and answer options in the same order. Disguised options and scale labels replace the originals by position, so target options carry over automatically. New checks D1 to D5 in `validate` and `readiness` (leak scan of the disguised prompts, the original's surface terms, reused names, numbers, copied word runs): all 19 pass D1 and D2, one expected warning (OMX Stockholm 30 adds the number 30). The real freeze refuses a DRAFT or failing disguise. Phone review page `screening/disguise_review.html` (`scripts/build_disguise_review.py`) and `scripts/import_disguise_review.py`.
- **Robustness-set cutoffs sourced** (Q7): Gemma 4 31B January 2025 (model card); Qwen 3.8 27B and Qwen 2.5 72B state none, so their weights release dates apply (2026-08-14 and 2024-09-19, D23 rule); gpt-oss-120b June 2024 (OpenAI's model page). Licences recorded in REPRODUCE.md. Pinning revisions stays open until the freeze.
- **Fix**: the demo's fake outcomes are re-dated to the day after the demo freeze; with the fixed 2026-12-01 date the benchmark step stopped with "nothing to score yet" once that date had passed.
- PROTOCOL: the remaining YOUR CALL markers are labelled with the decision that settled them; the post-cutoff rule now names the primary set's 2023-12-31 cutoff (D23).
- Pages show the waves and the disguise status. 74 tests pass. Nothing is frozen, registered, pushed or run on targets.

## 1.6.0 (2026-12-15)
- **19 approved targets** in `targets/specs/` (2 live, Gray & Wegner 2009; 17 post-cutoff from 8 reported CORE replications: Arkes et al. 1994 x2, Arkes 1996 x2, Fox & Rottenstreich 2003 x2, McKenzie et al. 2006 x7, Norton et al. 2007, Olivola & Shafir 2013, Read et al. 1999, Tsang 2006). Every spec carries an `evidence:` block (files, verbatim quotes, the statistic each number comes from), a `pi_signoff:` block (D22) and the ten study features. Newman & Bloom 2012 stays held in `live_proposed/` (its abstract reads like real results). The post-cutoff register (32 replications) records why each other study was excluded: results public before the cutoff, a design that cannot be entered as text, or sources that cannot be found. No results file, thesis or Stage 2 report was opened; no outcome is recorded.
- **Model sets** (D20, D23): Qwen 2.5 and Mistral Nemo move to the robustness set; OLMo 2 13B (local) and Phi-3 medium (local, Q27) join Llama 3.1 8B and Llama 3.3 70B in the primary set. The primary set's latest training cutoff is now 2023-12-31, taken from the model cards. Rule: a model whose card states no cutoff is given its weights release date.
- **KP26 dual-route second screener** (D21): `oracle.py second-screen` re-downloads every cited OSF file, hashes it, checks materials word for word, finds every quote in its source, recomputes d and p, re-reads OSF file dates and re-checks eligibility (latest run: 20 of 20 targets with no FAIL; 145 PASS, 18 WARN, all simulated-data files from Stage 1 plans). `scripts/build_blind_check.py` builds `screening/blind_check.html`, a phone page where a second person types the key facts blind and gets agreement and Cohen's kappa; it now also collects coder 2's four judgement-feature codes, which `scripts/import_blind_codes.py` writes into the specs.
- **Pipeline**: answer options may differ by condition (`conditions[].options`, `dv.target_option_by_condition`); composite ratings (`dv.items`, `reverse_items`, `composite_items`) score the mean of several items; z statistics in the second screen. Existing prompts are unchanged (prompt version 1.0.0).
- **Fixes**: the registered memorisation check grouped "textbook-famous" findings with obscure ones (`finding_famous == 1`); famous now means 1 or 2, in code and PROTOCOL section 9 (D24). `score.py` no longer fails on an empty cells file (`demo --limit 3`). `readiness` counts only the "Still open" questions; settings adopted under D22 are marked DECIDED in `config/study.yaml`.
- **Blanket PI sign-off** (D22): Claude's recommended default is adopted and logged for Q1, Q3 to Q6, Q8 to Q10, Q12 to Q18, Q20, Q21 and Q23 to Q27. Still open: Q7 (pin model versions at the freeze), Q22 (model access) and Q28 (final target count).
- **Pages**: `docs/STATUS_REPORT.html` (illustrated status report) and `ledger/index.html` (phone-friendly ledger for GitHub Pages: each hypothesis with "sealed, not yet run", lock fingerprints, exploratory pilot chart), built from the package files by `scripts/build_pages.py`. Not public.
- 58 tests pass. Nothing is frozen, registered, pushed or run on targets.

## 1.5.0 (2026-12-15)
- **One-sample tests on choice answers** (Q25): a `one_sample` design may now use a choice DV. The share choosing the target answer is tested against a fixed proportion (`hypothesis.reference`, e.g. 0.5) with an exact binomial test; d is the log-odds difference times sqrt(3)/pi, the same conversion as two-condition choice outcomes. `stats.one_sample_binary`, `analyze.py`, spec checks; 3 new tests (47 pass). Needed for classic "most people choose X" findings.
- **Post-cutoff arm**: 10th draft spec (Norton et al. 2007 Study 1b) and a screening register of 32 reported replications (`targets/post_cutoff_proposed/post_cutoff_screening_2026-12-15.csv`). Most CORE replications reported before the primary set's latest cutoff (2024-09-30) and are ineligible. New open question Q26 (several targets from one paper).
- No change to configuration values, prompts or existing analyses.

## 1.4.2 (2026-12-14)
- **Post-cutoff arm, first drafts**: `targets/post_cutoff_proposed/` holds 9 draft target specs from two reported CORE replications (McKenzie et al. 2006, 7 contrasts; Arkes et al. 1994, 2 contrasts), each with sources, a written d conversion and a `pi_review` list, plus a screening log. Three other reported replications were screened and excluded (Anderson 2012 S5, Wolsko 2016, Newman 2011). Materials are verbatim from the Stage 1 questionnaire exports (checked by script). No results file was opened and no outcome is recorded. `targets/specs/` is still empty.
- No change to methods, configuration values, prompts, analyses or code.

## 1.4.1 (2026-12-14)
- **Two registered model sets** (D18): each model has `set: primary | robustness`. Default runs use the primary set (older cutoffs, confirmatory); `--model-set robustness` runs the newer free-tier models (Gemma 4, Qwen 3.8 27B, gpt-oss-120b) as a registered robustness rerun. The post-cutoff date rule is applied within the active set. `readiness` checks both sets. Freeze records the set. 4 new tests in `tests/test_model_sets.py`.
- `check-models` test call now allows 512 tokens so models that reason before answering do not return an empty reply.
- Training cutoffs of the three robustness models are placeholders until confirmed on the model cards.

## 1.4.0 (2026-12-14)
- **Controls now verbatim.** Nine known-answer controls carry the exact Many Labs 1 wording from the project's own materials file (https://osf.io/xvpu3), checked by script. Seven moved from `proposed/` to active; ten controls with a known human effect are active, so the known-answer gate can run. The two already-active controls changed: sunk costs (free-ticket sentence and question) and gain/loss framing (Many Labs 1 wording, Programs C and D in the loss frame). Results of the 2026-11-21 exploratory run used the old wording and are not comparable. Flag and currency priming stay in `proposed/` because Many Labs 1 used image primes (Q24).
- **New design type `one_sample`**: one condition, mean tested against a fixed reference (for example a scale midpoint). `targets.py`, `stats.py`, `analyze.py`, `simulate.py`, `guards.py`, `verification.py`; 5 new tests in `tests/test_one_sample.py`. Between and within designs are unchanged. (Q25)
- **Models**: Gemma entry now `gemma-4-31b-it` with `send_seed: false` (Gemma 3 retired); hosted Llama 3.1 8B on Groq disabled because Groq no longer lists it (Q22). No model is pinned yet.
- **Generation**: `max_tokens` 300 to 1024 so models that write a thinking block first are not cut off (Q23).
- **Target selection**: `docs/TARGET_SEARCH_PROTOCOL.md` (written search, ordered exclusion reasons, two-stage screening, second screener, flow count); `scripts/osf_liveness_scan.py`; `scripts/check_verbatim.py`.
- `targets/live_proposed/`: third draft spec (Gray & Wegner 2009 Study 3a, one-sample) and draft enquiry emails.
- Nothing is frozen or registered; these are pre-registration changes, so no deviation is logged.

## 1.3.2 (2026-12-14)
- First pass of live target sourcing: `targets/live_proposed/` holds the screening report, the register of 96 screened candidates and 2 draft target specs awaiting PI review. `targets/specs/` is still empty.
- No change to methods, configuration values, prompts, analyses or code.

## 1.3.1 (2026-12-10)
- Added REPRODUCE.md (exact commands, frozen seeds, model names and revision status) and NOTICE.md (licences, third-party material, AI use).
- New test `tests/test_reproduce.py` fails if REPRODUCE.md falls out of step with the version, seed or model list.
- No change to methods, configuration values, prompts or analyses.

## 1.3.0 (2026-12-04)
- Branding and licence only; no change to methods, configuration values, prompts, analyses or tests.
- Now a KP26 Research Lab project (the author's personal research name; not a registered company).
- Code licence changed from MIT to AGPL-3.0-only, with a commercial licence option (`COMMERCIAL.md`).
  Copies of 1.2.0 and earlier shared under MIT stay MIT. Documents, materials, forecasts and benchmarks stay CC BY 4.0.
- Lab contact added: kp26.research.lab@gmail.com. File headers of code and config updated (this changes their SHA-256).
- New test: every code file carries the new header, and no email other than the lab email appears in the package.

## 1.2.0 (2026-11-14)
- H1: automatic separation check with a Firth-penalised likelihood-ratio fallback (Q21 default;
  `scoring.h1_separation_fallback`). Triple verification recomputes the Firth statistic by direct
  optimisation.
- Controls: all 16 Many Labs 1 effect sizes read from Klein et al. (2014) Table 2; the two existing
  control values confirmed; 9 proposed controls drafted in `targets/controls/proposed/` (12 in total).
- Choice DVs can code a different option per condition (`target_option_by_condition`), needed for
  allowed/forbidden and category-scale controls.
- New command `oracle.py readiness`: every blocker and to-do item before the real freeze.
- Exploratory validation re-run with the registered 12-control design; τ floor sensitivity (Q2) added.
- τ floor set to 0.20 d (PI decision D17, 2026-11-14).
- Tests: 27.

## 1.1.0 (2026-11-03)
- Known-answer gate, answer-collapse rule, prompt leak scan, disguised-materials run, digest-pinned
  local Llama 3.1 8B, triple verification, drift check, requirements.lock and Dockerfile.
- Exploratory validation on three synthetic worlds.

## 1.0.0 (2026-10-26)
- First complete package.
