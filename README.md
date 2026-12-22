<p align="center">
  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:2a78d6,50:7b3fbf,100:d55e00&height=150&section=header&text=The%20Replication%20Oracle&fontColor=ffffff&fontSize=42&desc=Forecasting%20which%20findings%20replicate%2C%20before%20the%20replication%20reports&descSize=15&descAlignY=72" alt="The Replication Oracle" width="100%"/>
</p>

# The Replication Oracle

**A KP26 Research Lab project**

Predict which psychology findings will replicate, **before** the replication reports, using open-source language models as simulated ("silicon") participants. Every prediction is fingerprinted with SHA-256 and registered on OSF, then scored against the real results.

- **Author:** KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
- **ORCID:** [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
- **Affiliations:** 1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; 2) Independent researcher
- *Conducted independently; not an official Brunel University London project.*
- *KP26 Research Lab is the author's personal research name. It is not a registered company.*
- **Lab contact:** kp26.research.lab@gmail.com
- Stage 1 Registered Report draft: [`docs/STAGE1_MANUSCRIPT.md`](docs/STAGE1_MANUSCRIPT.md) · Protocol: [`docs/PROTOCOL.md`](docs/PROTOCOL.md) · OSF form answers: [`docs/PREREGISTRATION_OSF.md`](docs/PREREGISTRATION_OSF.md) · Decisions: [`docs/DECISIONS.md`](docs/DECISIONS.md) · Finding targets: [`docs/TARGET_SOURCING.md`](docs/TARGET_SOURCING.md)

**Use of AI assistance:** An AI assistant (Claude, by Anthropic) was used to help draft text, write and test code, and prepare documents. The research idea, the study design and every key decision were made by the author, who reviewed all outputs and takes full responsibility for the work.

Licence: code AGPL-3.0-only, or a paid commercial licence (see [`COMMERCIAL.md`](COMMERCIAL.md)); documents, materials, forecasts and benchmarks CC BY 4.0 (see [`LICENSE`](LICENSE)). Version 1.8.0. To check or rebuild the work, see [`REPRODUCE.md`](REPRODUCE.md); licences and credits: [`NOTICE.md`](NOTICE.md).


![Version](https://img.shields.io/badge/version-1.8.0-2a78d6)
![Python](https://img.shields.io/badge/python-3.11%2B-2a78d6)
![Code licence](https://img.shields.io/badge/code-AGPL--3.0%20%2B%20commercial-0ca30c)
![Docs licence](https://img.shields.io/badge/docs-CC%20BY%204.0-0ca30c)
[![tests](https://github.com/keyur140/Replication-Oracle/actions/workflows/tests.yml/badge.svg)](https://github.com/keyur140/Replication-Oracle/actions/workflows/tests.yml)
![Status](https://img.shields.io/badge/results-none%20yet%3A%20forecasts%20not%20run-eb6834)
![ORCID](https://img.shields.io/badge/ORCID-0009--0008--5261--043X-a6ce39)

```mermaid
flowchart LR
    A["19 replication targets<br/>verbatim materials,<br/>every field sourced"] --> B["Plan lock<br/>SHA-256 + OSF<br/>(step 1)"]
    B --> C["Open-weight models<br/>as silicon participants<br/>3 prompt styles"]
    C --> D["Forecast<br/>P(replicates)<br/>per target"]
    D --> E["Forecast lock<br/>SHA-256 + OSF<br/>(step 2)"]
    E --> F["Scored in public<br/>vs p + N baseline<br/>hits and misses"]
```

## In pictures

> **In easy words:** AI models play the people in a psychology study. From their answers we forecast whether a real repeat of that study will succeed, lock the forecast with a digital fingerprint, register it on OSF, and only then compare it with the real result. **Status: plan locked; no model has been run on any target and no outcome has been entered.**

![How the Replication Oracle works](docs/img/how_it_works.png)

![Two locks, both before any outcome](docs/img/two_locks.png)

![Key numbers](docs/img/key_numbers.png)

<details><summary><b>More pictures: targets, models, date rule, timeline, power</b></summary>

![The 19 Wave 0 targets (original effects only)](docs/img/targets_original_effects.png)

![Model training cutoffs](docs/img/models_and_cutoffs.png)

![Who may forecast what](docs/img/date_rule_matrix.png)

![Timeline](docs/img/timeline.png)

![Planned power](docs/img/power_by_targets.png)

![The 20 control studies and their known effects](docs/img/controls_known_effects.png)

</details>

| Read this | For |
|---|---|
| [Introduction (three layers)](docs/INTRODUCTION.md) · [PDF](docs/pdf/Introduction.pdf) | Anyone: easy words first, then details |
| [Project brief](docs/PROJECT_BRIEF.md) · [PDF](docs/pdf/Project_Brief.pdf) | One-page overview |
| [Impact](docs/IMPACT.md) · [PDF](docs/pdf/Impact.pdf) | Why it could matter, and what a failure would teach |
| [Model card](docs/MODEL_CARD.md) · [Data card](docs/DATA_CARD.md) | The nine models; the data the study makes |
| [Protocol](docs/PROTOCOL.md) · [Decisions](docs/DECISIONS.md) · [OSF answers](docs/PREREGISTRATION_OSF.md) | Researchers and reviewers |
| [OSF registration record](OSF_REGISTRATION.md) | Links, DOI and fingerprints of the registration |
| [Amendment 1](docs/AMENDMENT_1.md) · [PDF](docs/pdf/Amendment_1.pdf) · [Deviations log](docs/DEVIATIONS.md) | What changed after the plan was registered, why, and what did not change |


---

## 1. Quick start (10 minutes)

You need Python 3.10 or newer.

```bash
cd replication-oracle
python -m pip install -r requirements.lock   # exact versions (requirements.txt = minimums)
python oracle.py demo          # full offline rehearsal with a FAKE model
python -m pytest -q tests      # unit tests
```

`demo` runs the whole pipeline on fake data: simulate → analyse → report → freeze → verify → score. Open the reports it prints to see what real output will look like. Demo numbers mean nothing scientifically.

## 2. Add your API keys

Keys (sign up, then create a key). Since Amendment 1 (22 December 2026) the registered models need only OpenRouter (paid; estimate for the whole run: about 20 USD, of which about 12 for Llama 3.3 70B and about 8 for the five robustness models) and Ollama on a GPU for the three local models:

| Provider | Get a key | Environment variable |
|---|---|---|
| OpenRouter (**paid**; Llama 3.3 70B and the five robustness models) | https://openrouter.ai/keys | `OPENROUTER_API_KEY` |
| Groq (not used since Amendment 1) | https://console.groq.com/keys | `GROQ_API_KEY` |
| Mistral (not used since D30) | https://console.mistral.ai/api-keys | `MISTRAL_API_KEY` |
| Google AI Studio (not used since Amendment 1) | https://aistudio.google.com/apikey | `GOOGLE_API_KEY` |
| Cerebras (optional) | https://cloud.cerebras.ai | `CEREBRAS_API_KEY` |
| Hugging Face (optional) | https://huggingface.co/settings/tokens | `HF_TOKEN` |
| DeepInfra (not used since D30) | https://deepinfra.com/dash/api_keys | `DEEPINFRA_API_KEY` |
| Together (paid alternative) | https://api.together.ai/settings/api-keys | `TOGETHER_API_KEY` |

Mac/Linux: copy `.env.example` to `.env`, fill it in, then `set -a; source .env; set +a`.
Windows PowerShell: `$env:OPENROUTER_API_KEY="your-key"` (one line per key).
Keys are read from the environment only and are never written to any file.

## 2b. What is still missing? (run this first, and again before freezing)

```bash
python oracle.py readiness             # lists every BLOCKER and TO-DO before the real freeze; writes readiness.md
```

## 2c. Exploratory real-model run on the controls (optional, before registration)

```bash
python scripts/explore_controls.py --models llama31_8b_local --n 60      # or: make explore MODELS=llama31_8b_local
```

Real models answer the known-answer controls only (public Many Labs 1 and 2 results, never targets), so this
cannot leak anything about the targets. It shows parse rates, answer collapse, direction of each effect and
whether the model would pass the known-answer gate. Output: `runs/<run>/explore/EXPLORATORY_REAL_CONTROLS.md`.
It is labelled exploratory and is never part of a freeze.

## 3. Choose and pin the models

```bash
python oracle.py list-remote-models    # what each provider offers today
# edit config/models.yaml: exact model_name for each enabled model
python oracle.py check-models          # one test call per model; prints the local Ollama digest to pin
# Local model (decided 2026-11-03): install Ollama, `ollama pull llama3.1:8b-instruct-q8_0`
# (~8.5 GB, needs ~10 GB free RAM), then paste the digest from check-models into
# config/models.yaml -> llama31_8b_local -> revision: "sha256:...".
python oracle.py budget                # how many calls / days the study needs
```

Then set each model's `revision` to `provider:model-id@YYYY-MM-DD` (the date you checked). Confirm each `training_cutoff` on the model card. `freeze` refuses unpinned models.

## 4. Add targets

1. Read `docs/TARGET_SOURCING.md` and `targets/candidate_sources.csv`.
0. Controls: review `targets/controls/CANDIDATES.md` (Many Labs 1 values read from Table 2) and the drafts in
   `targets/controls/proposed/`; replace the draft materials with the verbatim ones and move each file up one folder.
2. Copy `targets/TEMPLATE.yaml` to `targets/specs/<ID>.yaml` for each finding. Paste the materials verbatim.
3. `python oracle.py validate` checks every file and the post-cutoff eligibility.

## 5. Run the study

```bash
RUN=wave1
python oracle.py simulate --run pilot --only-targets CTRL_POS_asian_disease,CTRL_POS_sunk_cost,CTRL_NEG_placebo --limit 60
python oracle.py analyze  --run pilot && python oracle.py report --run pilot    # controls only: check parsing

python oracle.py probe    --run $RUN                 # memorisation probe
python oracle.py simulate --run $RUN                 # temperature 1.0 (primary)
python oracle.py simulate --run $RUN --robustness    # temperature 0.7 rerun
python oracle.py analyze  --run $RUN
python oracle.py analyze  --run $RUN --robustness
python oracle.py simulate --run $RUN --disguised     # disguised-materials rerun (secondary)
python oracle.py analyze  --run $RUN --disguised
python oracle.py drift-check --run $RUN              # re-ask 40 stored prompts per model
python oracle.py verify-run --run $RUN               # triple verification (also --robustness / --disguised)
python oracle.py report   --run $RUN                 # runs/wave1/report/.../report.html
```

**Disguised materials** (secondary memorisation check, PROTOCOL section 9) live in `targets/disguises/<id>.yaml`, beside each verified spec. `python scripts/build_disguise_review.py` writes `screening/disguise_review.html`, where the PI approves each one or asks for a change on a phone; `python scripts/import_disguise_review.py <answers.json>` records the approvals. The real freeze refuses a disguise that is still a draft.

`simulate` saves every answer as it arrives. If it stops (rate limit, laptop sleep, network), run the same command again and it continues where it stopped. API errors are retried and never counted as answers.

Pilots run on **controls only**. Never pilot on real targets: that would let you tune on them.

## 6. Freeze and register

```bash
python oracle.py freeze --run wave1
python oracle.py verify registry/<freeze_id>
```

Then follow `registry/<freeze_id>/OSF_UPLOAD.md`: upload the files, paste the root hash into the OSF registration (answers are ready in `docs/PREREGISTRATION_OSF.md`), and submit. **After this point nothing in the frozen run may change.** Log any deviation in `docs/DEVIATIONS.md`.

## 7. Score (months later)

As each replication reports, add a row to `outcomes/outcomes.csv` (template: `outcomes/outcomes_TEMPLATE.csv`).

```bash
python oracle.py waves --freeze registry/<wave0_id> registry/<wave1_id> --outcomes outcomes/outcomes.csv
python oracle.py score --freeze registry/<wave0_id> registry/<wave1_id> --outcomes outcomes/outcomes.csv
# robustness set (newer models): reported on the primary series' stop date (D27)
python oracle.py score --model-set robustness --freeze registry/<robustness_wave0_id> --outcomes outcomes/outcomes.csv --stop-date <primary stop date>
```

Targets are frozen in **rolling locked waves** (PROTOCOL section 5.5, decision D25): pass every wave's freeze. `waves` shows how many targets count and whether the stop date has been reached (60 targets, or 2028-12-31, whichever is earlier). Before the stop date, `score` is labelled INTERIM and writes the track record only; the confirmatory tests run once, on the main-test set the stopping rule defines. Scoring first re-verifies every hash and refuses to run if anything changed, or if freezes from different model sets are mixed; files that changed between waves are listed as possible deviations. It writes Brier, log loss, AUC, calibration, bootstrap comparisons against each baseline, effect-size accuracy (H2), the disagreement test (H3), and a per-model/per-prompt robustness table.

## 8. Open benchmark (let the world compete on the same targets)

```bash
python oracle.py benchmark-export --freeze registry/<freeze_id> --deadline 2027-01-31T23:59:59Z
#   -> benchmark/pack_<freeze_id>/ : targets.json, targets.csv, RULES.md, submission template
# an outside team fills the template, then:
python oracle.py benchmark-check their_forecasts.csv --pack benchmark/pack_<freeze_id>
#   -> prints the SHA-256 they publish (commit) before the deadline; they reveal the file later
python oracle.py benchmark-score --pack benchmark/pack_<freeze_id> --submissions <folder> \
    --commitments commitments.csv --outcomes outcomes/outcomes.csv --freeze registry/<freeze_id>
#   -> leaderboard.md: every team + silicon + baselines, on the same targets
```

## 8b. Exploratory validation (synthetic, before registration)

`python scripts/exploratory_validation.py` runs the whole pipeline on three synthetic
worlds with known truth (about 30 minutes) and writes `docs/EXPLORATORY_VALIDATION.md`,
`docs/validation_results.json` and figures in `docs/figures/`. Attach these to the
preregistration as the pipeline's validation. No language model is used.

## 9. Power analysis and "why silicon fails"

- `python oracle.py power` simulates the power of the three main tests for different numbers of targets and signal strengths. The table goes into the Registered Report.
- `config/features.yaml` defines 10 study features. Code them in each target's `features:` block (a second coder fills `features_coder2:` for the judgement ones, without seeing any results). `validate` shows coding completeness. `score` runs the moderator analysis and reports coder agreement (Cohen's kappa).

---

## What gets saved (everything)

```
runs/<run_id>/
  run.json                  environment, package versions, config hashes, models
  commands.jsonl            every command run, with arguments and time
  logs/oracle.log           full log
  responses/<target>/<model>/<style>[__t07].jsonl
                            every raw answer: persona, condition, seed, prompt hash,
                            provider-reported model id + fingerprint, latency, retries
  probe/<model>.jsonl       memorisation probe replies
  analysis/primary|t07/     cells.csv, predictions.csv, controls.csv,
                            model_quality.csv, shrinkage.json
  report/forecasts_*/       report.html, report.md, figures
  scores/<freeze_id>/       metrics, bootstrap comparisons, H2/H3, spec curve, report
registry/<freeze_id>/       predictions, MANIFEST.sha256, ROOT_HASH.txt,
                            bundle.tar.gz, freeze.json, OSF_UPLOAD.md
```

## How the code is organised

| File | Job |
|---|---|
| `oracle.py` | Command line |
| `src/oracle/config.py` | Loads and checks `config/study.yaml` and `config/models.yaml` |
| `src/oracle/targets.py` | Loads and validates target specs; post-cutoff eligibility |
| `src/oracle/personas.py` | Seeded demographic personas; balanced condition assignment |
| `src/oracle/prompts.py` | The 3 prompt styles; strict JSON answer parsing; memorisation probe |
| `src/oracle/backends.py` | One OpenAI-compatible client for every provider; rate limiting; retries; mock model |
| `src/oracle/simulate.py` | Runs participants, saves replies, resumes after interruption |
| `src/oracle/stats.py` | Effect sizes, random-effects pooling, assurance, Brier/AUC/calibration, bootstrap |
| `src/oracle/analyze.py` | Cells → quality rules → controls → forecasts → baselines |
| `src/oracle/registry.py` | SHA-256 freeze, bundle, verification |
| `src/oracle/score.py` | Scoring against outcomes; H1–H3; robustness |
| `src/oracle/report.py` | HTML/Markdown reports and figures |
| `src/oracle/features.py` | Feature coding checks, coder reliability, moderator meta-regressions |
| `src/oracle/benchmark.py` | Open benchmark: public pack, commit-reveal checks, leaderboard |
| `src/oracle/power.py` | Simulation power analysis |
| `scripts/find_osf_candidates.py` | Search OSF for candidate replications (run on your computer) |

## Reproducibility guarantees

- One master seed drives everything. Seeds are derived with SHA-256, so they are identical on every machine.
- Hosted APIs don't always honour seeds exactly, so **the saved raw replies are the record**. `analyze` recomputes every number from them, deterministically.
- Each reply stores the model ID and fingerprint the provider reports, which catches silent model swaps.
- `freeze` hashes code, configs, targets, docs, raw replies and forecasts into one root hash. `verify` (or `sha256sum -c MANIFEST.sha256`) checks it at any time.

## Known limits

- The code was tested end to end with the offline mock model. The first real API run should be the controls-only pilot, to catch provider quirks. Two switches exist for these: `system_role: false` and `send_seed: false`, per model.
- `scripts/find_osf_candidates.py` could not be tested from the build environment (OSF blocked it). It uses the public OSF API v2.
- Free-tier limits change often; `budget` uses the numbers in `models.yaml`, which you should check.

## How to cite

PATEL, K. S. (2026). *The Replication Oracle: prospective silicon-sample forecasts
of replication outcomes* (Version 1.2.0) [Computer software].
ORCID: https://orcid.org/0009-0008-5261-043X

BibTeX:

    @software{patel_2026_replication_oracle,
      author  = {PATEL, KEYUR SHAILESHKUMAR},
      title   = {The Replication Oracle: prospective silicon-sample forecasts of replication outcomes},
      year    = {2026},
      version = {1.8.0},
      note    = {ORCID: 0009-0008-5261-043X. Conducted independently; not an official Brunel University London project.}
    }

Machine-readable citation: `CITATION.cff`. When the OSF registration and DOI
exist, cite those too.

## Licence

- **Code, version 1.3.0 and later:** GNU AGPL-3.0-only. Free for research, teaching and open-source use. If you run a changed version as an online service, you must share your changed source code with its users.
- **Paid option:** a commercial licence for closed products or paid services, from the author. See `COMMERCIAL.md`.
- **Documents, target materials, forecasts, benchmarks and data outputs:** CC BY 4.0.
- **Earlier copies stay MIT.** Any copy of version 1.2.0 or earlier shared under MIT stays MIT. Version 1.2.0 zip SHA-256: `21efc53d8f231970b15134847c97d38e4a90ca57359bf157a3353788c58b7c19`.
