# How to reproduce this work

The Replication Oracle · version 1.8.0 · a KP26 Research Lab project
KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID https://orcid.org/0009-0008-5261-043X
*Conducted independently; not an official Brunel University London project.*

Everything needed to check or rebuild this work is inside this folder. You should not need to contact the author.
`tests/test_reproduce.py` fails if this file falls out of step with the configuration, so it is checked on every test run.

## 1. Check you have the exact files

```bash
sha256sum -c replication-oracle-v1.8.0.zip.sha256     # the release zip, next to this folder
```
The SHA-256 of every file is listed in `fingerprints/FINGERPRINTS_<date>_v<version>.md` in the project's OSF and GitHub pages.

## 2. Build the exact environment

Python 3.13. Exact package versions are in `requirements.lock`.

```bash
python -m pip install -r requirements.lock
# or, fully isolated:
docker build -t replication-oracle .
```

## 3. Re-run the checks (offline, no API keys, about 1 minute)

```bash
python -m pytest -q tests        # all tests must pass
python oracle.py demo            # full rehearsal with a FAKE model; numbers mean nothing
python oracle.py readiness       # what is still missing before the real freeze
```

## 4. Frozen seeds

| What | Seed | Where it is set |
|---|---|---|
| Study (personas, condition assignment, item order, per-call model seeds, bootstraps) | `20261025` | `config/study.yaml` → `master_seed` |
| Synthetic validation benchmark | `20261103` | `scripts/exploratory_validation.py --seed` |

Hosted APIs may not honour seeds exactly, so the stored raw replies (with prompt hash and provider-reported model id) are the authoritative record, not a re-run.

## 5. Open-weight models

Two registered model sets (decided 2026-12-14): **primary** is the confirmatory analysis, **robustness** is a registered rerun with newer models (`--model-set robustness`, own run id; these five answer the main questions once, the primary models also the temperature 0.7 and disguised reruns). The post-cutoff date rule is applied per model (D27): `simulate` never asks a model about a target whose results were public on or before its training cutoff, and `analyze` drops any such answers. Every primary model may forecast every approved target; `python oracle.py validate --model-set robustness` prints which robustness model may forecast which target.

| id | Model | Weights licence family | Revision / hash | Status |
|---|---|---|---|---|
| llama31_8b | llama-3.1-8b-instant (Groq) | Llama 3.1 | UNPINNED | DISABLED 2026-12-14: Groq no longer lists this model; replacement to choose (Q22) |
| llama31_8b_local | llama3.1:8b-instruct-q8_0 (Ollama) | Llama 3.1 | `sha256:b158ded76fa05be6bce8a682099ce5df8c5571340a04cf63a2923464679db576` | primary set; pinned 2026-12-18 to the manifest digest from registry.ollama.ai; `check-models` must print the same after `ollama pull` |
| llama33_70b | meta-llama/llama-3.3-70b-instruct (OpenRouter, fixed host Parasail fp8 since Amendment 1) | Llama 3.3 | `hf:6f6073b423013f6a7d4d9f39144961bfbfbc386b` (Hugging Face weights commit, read 2026-12-18) | primary set |
| qwen_open | qwen/qwen-2.5-72b-instruct (OpenRouter, fixed host DeepInfra fp8 since Amendment 1) | Qwen licence | `hf:495f39366efef23836d0cfae4fbe635880d2be31` (Hugging Face weights commit, read 2026-12-18) | robustness set since 2026-12-15 (D20); card states no cutoff, so the weights release date 2024-09-19 is used (D23, checked 2026-12-15) |
| phi3_medium_local | phi3:14b-medium-4k-instruct-q8_0 (Ollama) | MIT | `sha256:87e27f01007b6f05e1cf8e186ca6e91062346294bd2dadef4e547ded690ece7f` | primary set (Q27, adopted under D22); pinned 2026-12-18 to the manifest digest from registry.ollama.ai |
| olmo2_13b_local | olmo2:13b-1124-instruct-q8_0 (Ollama) | Apache-2.0 | `sha256:54d0ec72e884e2768d30e5b59d16830df268a71f222cf19ffba5ff7939287c85` | primary set since 2026-12-15 (D23); pinned 2026-12-18 to the manifest digest from registry.ollama.ai |
| mistral_open | mistralai/mistral-nemo (OpenRouter, fixed host DeepInfra fp8 since Amendment 1) | Apache-2.0 | `hf:04d8a90549d23fc6bd7f642064003592df51e9b3` (Hugging Face weights commit, read 2026-12-18) | robustness set since 2026-12-15 (D23) |
| gemma_open | google/gemma-4-31b-it (OpenRouter, fixed host Parasail fp8, thinking off, since Amendment 1) | Apache-2.0 (Hugging Face card) | `hf:842da3794eaa0b77d5f08bae87a17459d91ff475` (Hugging Face weights commit, read 2026-12-18) | robustness set; answered a test call 2026-12-14; training cutoff January 2025 (model card, checked 2026-12-15) |
| qwen38_27b | qwen/qwen3.8-27b (OpenRouter, fixed host NEAR AI fp8, thinking off, since Amendment 1) | Apache-2.0 (Hugging Face card) | `hf:37561816e66b5b9153b1b64c10968c18c1e6f4a0` (Hugging Face weights commit, read 2026-12-18) | robustness set; answered a test call 2026-12-14; card states no cutoff, so the weights release date 2026-08-14 is used (D23, checked 2026-12-15) |
| gpt_oss_120b | openai/gpt-oss-120b (OpenRouter, fixed host CoreWeave fp4, since Amendment 1) | Apache-2.0 (Hugging Face card) | `hf:b5c939de8f754692c1647ca79fbf85e8c1e70f8a` (Hugging Face weights commit, read 2026-12-18) | robustness set; answered a test call 2026-12-14 (needs room to reason, so the cap is 1024 tokens); knowledge cutoff June 2024 (OpenAI model page, checked 2026-12-15 through web search) |

**Honest status (2026-12-18):** every enabled model is pinned. The three local models are pinned to the SHA-256 of their Ollama manifest, read from registry.ollama.ai without downloading; `simulate` refuses to run if the pulled file differs. The hosted models are pinned to their Hugging Face weights commit; a hosted provider does not promise that exact commit, so each stored reply keeps the provider-reported model id, and `drift-check` re-asks a fixed sample at the end. `freeze` refuses to run while any enabled model is UNPINNED.

## 6. Reproduce the existing results

| Result | Command | Output |
|---|---|---|
| Synthetic validation benchmark | `python scripts/exploratory_validation.py --targets 90 --max-n 150 --mc-sims 2000 --seed 20261103` | `docs/validation_results.json`, `docs/figures/` |
| Known-answer gate with 10 and 20 controls, simulation (Amendment 1) | `python scripts/gate_with_20_controls.py` | printed; table in `docs/AMENDMENT_1.md` |
| Pilot of Llama 3.3 70B on the ten registered controls (Amendment 1), from the stored raw answers | `python scripts/pilot_tables.py` | `docs/pilot/pilot_hosts_2026-12-21.json` |
| Load test of the hosts of the five robustness models (Amendment 1); a new run gives that day's times and prices | `python scripts/host_load_test.py --out <file>` (needs `OPENROUTER_API_KEY`) | `docs/pilot/2026-12-22/host_load_test.json` |
| Collect all replies of one model, in as many sittings as needed | `python scripts/run_queue.py --run wave0-primary --model <model id> --processes 16 --max-hours 8` | `runs/wave0-primary/` |
| Put the replies of several computers into one run folder | `python scripts/merge_runs.py --run wave0-primary <folder> <folder> ...` | `runs/wave0-primary/` |
| Exploratory real-model controls run (2026-11-21) | `python scripts/explore_controls.py --models gemma_open --n 60` (ran on Google AI Studio with `GOOGLE_API_KEY`, `max_tokens` 1024 and `send_seed: false`; the settings of that day are in version 1.7.0 and the run notes) | `explore/` |

| Second screen of every approved target (KP26 code route, D21) | `python oracle.py second-screen` (needs internet; downloads the cited OSF files fresh) | `screening/second_screen_<date>.csv`, `.json`, `_sources_<date>.csv` |
| Blind-check page for a second person (KP26 blind route) | `python scripts/build_blind_check.py`; import coder-2 codes with `python scripts/import_blind_codes.py <answers.json>` | `screening/blind_check.html` |
| Status report and live ledger page | `python scripts/build_pages.py` | `docs/STATUS_REPORT.html`, `ledger/index.html` |
| Disguised-materials review page (D26) | `python scripts/build_disguise_review.py`; import the PI's answers with `python scripts/import_disguise_review.py <answers.json>` | `screening/disguise_review.html`; status lines in `targets/disguises/*.yaml` |
| Rolling-waves count and stop date (D25) | `python oracle.py waves [--freeze registry/<id> ...] [--outcomes outcomes/outcomes.csv]` | printed |

The pages and the blind check are built only from files in this folder, so they rebuild identically from the same files (except the build date). The pilot chart reads `docs/pilot/exploratory_controls_2026-11-21.json`, a copy of the 2026-11-21 run's summary.

The controls run calls a hosted model, so a re-run gives new samples, not identical numbers. The original raw replies are the record. That run used the pre-1.4.0 control wording (three verbatim-corrected controls and nine drafts); from 1.4.0 the controls carry the exact Many Labs 1 text, so a new run is not comparable with it.

## 7. Confirmatory study (after the freeze)

```bash
python oracle.py simulate --run main && python oracle.py analyze --run main
python oracle.py freeze --run main          # writes registry/<freeze_id>/ with a SHA-256 manifest
python oracle.py verify registry/<freeze_id>
python oracle.py waves --freeze registry/<wave0_id> [registry/<wave1_id> ...] --outcomes outcomes/outcomes.csv
python oracle.py score --freeze registry/<wave0_id> [registry/<wave1_id> ...] --outcomes outcomes/outcomes.csv
# robustness set: its own waves, reported on the primary series' stop date (D27)
python oracle.py score --model-set robustness --freeze registry/<robustness_wave0_id> [...] --outcomes outcomes/outcomes.csv --stop-date <primary stop date>
```

Targets are frozen in rolling locked waves (PROTOCOL section 5.5, D25). The stopping rule is in `config/study.yaml` (`waves:`): the main test runs once, when 60 targets count or on 2028-12-31, whichever is earlier. Before that, `score` is labelled INTERIM and does not compute the confirmatory tests. The main-test set depends only on the wave lock dates and outcome dates, so anyone re-running `score` on the same freezes and outcomes gets the same set.
