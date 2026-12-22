# Introducing the Replication Oracle: a guided tour in three layers

**Author:** KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID https://orcid.org/0009-0008-5261-043X
**Affiliations:** 1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; 2) Independent researcher
*Conducted independently; not an official Brunel University London project.*
*Use of AI: the idea, questions and design are the author's; an AI assistant (Claude, by Anthropic) helped write code and drafts under the author's direction, and the author checked all of it.*

---

This introduction has three layers. Read only as far as you need.

| Layer | For whom | Reading time |
|---|---|---|
| 1. Easy words | Anyone. No background needed | 5 minutes |
| 2. Using it | Students, journalists, funders, editors, non-specialists | 10 minutes |
| 3. Under the hood | Researchers, statisticians, reviewers | 15 minutes |

> **Status, in one line:** the plan is locked and being registered on OSF. **No model has been run on any target yet, and no replication outcome has been entered.** Every number in this document describes the plan, not a result.

## Layer 1. For everyone (easy words)

> **In easy words: the idea**
> Many famous psychology findings do not hold up when other scientists repeat the study. Repeating a study costs months and a lot of money. This project asks: **can a computer, playing the part of the people in the study, guess beforehand which findings will hold up?** And it proves its answer in public, with every guess locked before the real answer exists.

### A short story

A research team reads an old study: people who *won* money spend it more freely than people who *earned* the same money. Many teams want to know if that is really true, so one team repeats the study with hundreds of new people. That takes a year.

Now imagine that, before the team finished, a computer had already "run" the study by playing many different imaginary people, and had said: *"I think this one will hold up, about 70% sure."* If such guesses turn out to be right often enough, scientists could pick which old findings to re-check first, and save time and money. **That guess is what this project makes, and tests honestly.**

### How it works, in one picture

![How the Replication Oracle works, from a published study to a public score. The models never see the answer: they forecast before the human result exists.](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/how_it_works.png)

### What is a "silicon sample"?

![The study's real question goes in; many simulated people answer it; the difference between the two groups becomes a forecast. This picture holds no results.](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/silicon_sample.png)

> **In easy words:** "silicon" means computer. A silicon sample is a crowd of pretend participants played by an AI model. Each pretend person gets an age, a gender and a country, sees one version of the story, and answers the same question the real people answered.

### Why you can trust the score

![The plan is sealed first (step 1), the forecasts second (step 2), and only then are the real results entered and scored.](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/two_locks.png)

> **In easy words:** it is like sealing your exam answers in an envelope **before** the questions are marked. Every file gets a digital fingerprint (SHA-256). Changing even one letter afterwards would change the fingerprint, and anyone could see it.

### Why the computer cannot just "remember" the answer

AI models learn from text on the internet up to a certain date (their *training cutoff*). This project only asks a model about a repeated study whose result became public **after** that model's cutoff, or about studies that are still running. It also rewrites every story with new names and places, so a model cannot recognise the original paper.

![Timeline: the main models stopped learning by the end of 2023; every result they are asked about went public later.](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/timeline.png)

### What it is not

- It is **not a replacement** for repeating a study with real people. It can only help decide which study to repeat first.
- It is **not proven yet**. It may fail. If it fails, that is reported just as loudly as a success.
- It does **not** use any real person's data. All "participants" are simulated.

## Layer 2. Using it (for non-specialists)

![The project in eight numbers, read from the package files.](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/key_numbers.png)

### What is being tested

| Question | In plain words |
|---|---|
| **H1 (main)** | Do the computer's forecasts tell us something extra about which findings will hold up, beyond the simplest clue (how strong the original evidence was: its p-value and sample size)? |
| H1-Brier | Are the forecasts more accurate overall than that simple clue? |
| H1b | Are the forecasts better than a coin toss at telling findings that hold up from findings that do not? |
| H2 | When the computer sees a bigger effect, is the real repeated effect bigger too? |
| H3 | When the computer **disagrees** with the original study, is the finding less likely to hold up? |

### Which studies (the "targets")

![The 19 Wave 0 targets with the size of the ORIGINAL effect. Replication outcomes are not shown: none has been entered.](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/targets_original_effects.png)

- **Live targets (2):** repeat studies that are running now. Nobody knows the answer yet, including us.
- **Post-cutoff targets (17):** repeat studies whose results came out **after** the models' training cutoff.
- New targets join in **rolling locked waves**: each new batch is locked and registered before its answers are known. The main test runs once, when 60 targets can be scored, or on 31 December 2028 at the latest.

### Which computers (the "models")

Only **open-weight** models are used (their files are public, so anyone can re-run them). Each is pinned to an exact file fingerprint or published version.

- **Primary set (4):** Llama 3.1 8B, Llama 3.3 70B, OLMo 2 13B, Phi-3 medium 14B. All stopped learning by 31 December 2023. These decide the main test.
- **Robustness set (5):** newer models (Qwen 2.5, Mistral Nemo, Gemma 4, Qwen 3.8, gpt-oss-120b). Reported separately, as a check.

![Who may forecast what. A newer model is never asked about a result that was public before its training cutoff.](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/date_rule_matrix.png)

### How big must the test be?

![Planned power: the chance that the main test detects a real signal, by number of targets. Simulated before any data.](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/power_by_targets.png)

> **In easy words:** with only 19 targets, even a good forecaster would often look no better than chance. That is why the study keeps adding targets in locked waves until there are 60, and reports honestly how strong the evidence is.

### Where to find everything

| You want | Open |
|---|---|
| A one-page summary | `docs/Project_Brief.pdf` |
| Why it matters | `docs/Impact.pdf` |
| The full rules | `docs/Protocol.pdf` and the OSF registration |
| Every decision and who made it | `docs/Decisions.pdf` |
| The models | `docs/Model_Card.pdf` |
| What data the study makes | `docs/Data_Card.pdf` |
| How to re-run it | `REPRODUCE.md` |

## Layer 3. Under the hood (for researchers)

### Design

| Item | Value |
|---|---|
| Unit | One replication target: an original two-condition contrast (between, within or one-sample) with a replication that is live or reported after the primary set's latest training cutoff (2023-12-31) |
| Silicon N | Matches the replication's planned N per condition (minimum 50) |
| Personas | Age, gender, country, education and student status drawn from the replication's described population; seed = SHA-256(master seed, "persona", target, i); identical across models and prompts (paired) |
| Prompt styles | 3: first-person persona, interview profile, minimal (no persona) |
| Generation | Temperature 1.0 (primary), 0.7 rerun (robustness); top_p 1.0; up to 1,024 tokens; per-call seed; strict JSON answer |
| Quality rules | Cell dropped if more than 20% unparseable or answer collapse (more than 95% identical in every condition); model dropped if it fails all positive controls or the known-answer gate (Spearman ρ with the known human effects of 20 controls, one-sided p < .05, at least 10 of them usable) |
| Pooling | DerSimonian–Laird random effects over surviving cells; τ floor 0.20 d |
| Forecast | Assurance: P(replication significant in the original direction) at the replication's planned N |
| Outcome | Primary: same direction and p < .05 two-sided. Secondary: small telescopes; original inside the replication's 95% prediction interval |
| Baselines | B1 p-value + N (primary comparator); B2 historical logistic (optional); B3 constant 0.5; B4 human forecasts where they exist |

### Guardrails, each enforced in code and checked by a test

| Guardrail | How it works |
|---|---|
| Plan lock | `oracle.py lock-plan` fingerprints every code, settings, target, disguise, screening and document file into one root hash; `freeze` refuses if anything changed since |
| Date rule (D27) | A model is never asked about, or scored on, a post-cutoff target whose results were public on or before its own cutoff |
| Leak scan | Every prompt is scanned for words such as "replication", the project's name or the original first author; a hit stops the run |
| Disguised materials | New names, places and wording with the same manipulation and numbers; approved by the PI; a separate rerun estimates memorisation per model |
| Pinned models | Local models by the SHA-256 of their registry manifest; hosted models by the Hugging Face commit of their weights |
| Second screener | KP26 dual route: code re-downloads and hashes every cited file and re-computes every statistic; a blind human route checks key facts |
| No peeking | No results file, thesis or Stage 2 report of a target is opened before its forecast is locked |
| Rolling waves | The first wave that froze a target owns it; the main test uses only targets counted from the later of their lock date and their outcome date |

### Exploratory pilot (not a result)

![EXPLORATORY pilot on the known-answer controls with one robustness model (Gemma 4), 60 per cell, run 2026-11-21 before the plan was final. Not registered; shown only so readers can see what the pipeline produces.](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/pilot_controls_exploratory.png)

### Where the numbers come from

Every picture is drawn by `tools/make_visuals.py` from the package files (targets, settings, power table, pilot file), so it can be redrawn and checked. Full methods: `docs/PROTOCOL.md`; every decision: `docs/DECISIONS.md`; every deviation after registration: `docs/DEVIATIONS.md`.

---
*This page is copied from [docs/INTRODUCTION.md](https://github.com/keyur140/Replication-Oracle/blob/main/docs/INTRODUCTION.md) in the repository; the repository copy is the reference.*

KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
