# Amendment 1 to the registered plan

**Author:** KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID https://orcid.org/0009-0008-5261-043X

**Amends:** the plan registered on 18 December 2026, https://osf.io/dzwgq/ (DOI 10.17605/OSF.IO/DZWGQ, plan root hash `1ad976f6…`)

**Status:** **proposed on 22 December 2026, waiting for the author's decision.** Until then the plan registered on 18 December stands.

> **In easy words**
> - Before the real run, the biggest of the four main AI models (Llama 3.3 70B) was tried out on the ten *control* studies only, whose true answers are already known.
> - That practice run found a weak spot. The plan checks each model on its controls before trusting it, and the check needs ten usable controls. The plan has exactly ten, so losing even one means the check cannot run, and the program then let the unchecked model through.
> - This amendment adds ten more control studies, makes "could not be checked" count as "not passed", fixes one hosting company for each rented model, moves three newer models away from free services that are too small for them, and corrects a few smaller things.
> - It was written **before any model was asked about any of the 19 real studies** and before any real result was looked at. The questions, the hypotheses, the 19 studies, the prompts and the pass mark of the check are unchanged.

## 1. What was known when this was written

| | |
|---|---|
| Models asked about a target study | none |
| Replication outcomes opened or entered | none |
| Models asked about the ten **new** controls | none: they will be asked for the first time in the real run |
| Seen before writing | Llama 3.3 70B's answers to the ten **registered** controls, a small timing run of the other three primary models on the same ten (section 3), and short host tests of the five robustness models on two of the ten (section 5), read only for refusals, readability, length and price |
| Finished but **not opened** | the full pilot of those three models on the ten registered controls (60 simulated people per control and prompt style, Kaggle, 21 and 22 December). Its answers are opened only after the amended plan is locked and are then published in `docs/pilot/`. Until then only its running time is read, because the full run has to be scheduled |

So the changes to the check were made after seeing how one model did on the old controls. That is why the pass mark is left exactly as registered, why the new controls were chosen by a written rule without looking at their size, and why no model has seen them.

## 2. The changes

| # | In the registered plan | Now | Why | Effect on the results |
|---|---|---|---|---|
| 1 | Ten known-answer controls (the text says twelve, with at least three that failed to replicate; ten were ready, with one true zero) | Twenty: ten added from Many Labs 2 | The check needs ten usable controls. A control becomes unusable for a model when nearly every simulated person gives the same answer. With exactly ten, one loss stops the check | The check can run. The pass mark is unchanged (Spearman ρ > 0, one-sided p < .05, at least 10 usable). Three of the new ten did not replicate, as the plan's text promised. The calibration factor (secondary forecast only) uses seven more positive controls |
| 2 | Text: a model passes with "at least 10 usable controls". Code: with fewer, it printed a warning and kept the model | A model with fewer than ten usable controls has **not passed** and is left out of the primary forecast | The code did not do what the text says | Stricter than the registered code, the same as the registered text |
| 3 | If no model passed, there would be no forecast to score | A second forecast set, **"ungated"**, keeps every model whether or not it passed. Always labelled secondary; it never replaces the primary forecast | Without it, a full failure of the check would leave nothing to test and hide what the check does | One more registered secondary analysis |
| 4 | OpenRouter chooses the hosting company for each request | One fixed host per model, no automatic switch, and the host's name stored with every reply | Seven companies host Llama 3.3 70B. They charge different prices and give different answers to the same seeded question (section 4). The plan says not to change host during a run, but nothing enforced it | Reproducible routing. Llama 3.3 70B: Parasail; Qwen 2.5 72B and Mistral Nemo: DeepInfra |
| 5 | Three of the five newer models (the robustness set) run on free services: Qwen 3.8 27B and gpt-oss-120b on Groq, Gemma 4 31B on Google AI Studio | All three run on OpenRouter, each on one fixed host | The free services cannot carry the run (section 5): Groq allows this account 100 questions a day per model, and Google took 69 seconds for one answer | The same models and pinned versions on another host. Gemma 4 now answers directly; Google's service made it write a thinking text first. The primary set is not affected |
| 6 | Every model answers three times: the main questions, the rerun at temperature 0.7 and the rerun with disguised texts | The four primary models still do. The five robustness models answer the main questions **once** | The newer models only check the primary result. Their two reruns would add about 17 USD (37 instead of 20) for a side analysis of a side analysis | The two reruns are reported for the primary models only. The main test, the memorisation check and the robustness set's own forecast stay |
| 7 | Effect sizes are capped at ±10 when the spread of answers is exactly zero | The same cap also applies when the spread is almost zero | In the pilot, cells in which nearly everyone gave the same number came out at d = 391 and d = 722 | Only cells with almost no spread |
| 8 | `oracle.py budget` left out the disguised rerun and assumed 380 tokens a call; the plan quotes about 20 USD for Llama 3.3 70B | Counts each model's passes and measures the real prompts | The estimate was wrong | None on results. New estimate: 11.74 USD for the 147,884 calls of Llama 3.3 70B, 20.16 USD for all six paid models |
| 9 | Three program faults: (a) a failed call (a network or service error) was followed at once by a try with the next seed, and an error message inside a normal reply counted as an unreadable answer; (b) the memorisation probe allowed 150 tokens per answer; (c) `score` wrote a line into the log of the frozen run and then refused that run as changed | (a) A failed call is asked again later with the same seed, an error message is never counted as an answer, and a run stops by itself after 20 errors in a row; (b) 1,024 tokens, as for the main questions; (c) whatever happens after a freeze is logged beside the frozen files | (a) A hosting company's failures could have entered the data as missing answers; (b) gpt-oss-120b thinks first and gave no answer within 150 tokens (tried on two registered controls); (c) found in a rehearsal with fake models: no locked forecast could have been scored without overriding the lock check | (a) None expected: every pilot answer was readable; (b) the probe works for all nine models; (c) none |
| 10 | "Nobody has tested…", "the first prospective test" | "To our knowledge…", and recent related work is cited | A search on 21 December 2026 found close work from 2026 (Love; Vivalt; Bauer et al.; Bafna et al.; Ashokkumar et al.) | None on results |

**Not changed:** H1 to H3, the success rule, the 19 targets and their materials, the disguises, the nine models and their pinned versions, prompts, personas, seeds, temperatures, sample sizes, the forecast formula, the baselines, the stopping rule and the main test.

## 3. What the pilot on the ten registered controls showed

Llama 3.3 70B, 60 simulated people per control and prompt style, 1,800 answers per hosting company, 21 December 2026.

| | CoreWeave | Parasail | AkashML |
|---|---|---|---|
| Readable answers | 100% | 100% | 100% |
| Cells dropped because nearly everyone gave the same answer, of 30 | 12 | 12 | 15 |
| **Usable controls, of ten** | **8** | **7** | **8** |
| Order of the usable controls against people (Spearman ρ) | 0.45 | 0.46 | 0.33 |
| One-sided p of that order | .130 | .147 | .210 |
| Right direction, among usable controls with a true effect above d = 0.2 | 5 of 6 | 4 of 5 | 5 of 6 |
| ρ (p) if the same-answer cells were kept | 0.21 (.278) | 0.21 (.278) | 0.21 (.278) |

![Usable control studies for Llama 3.3 70B on three hosting companies, against the ten that the check needs](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/pilot_usable_controls.png)

- **The check could not run on any host.** A big model tends to give the same answer whoever it plays, so three (Parasail) or two (CoreWeave, AkashML) of the ten controls carried no usable difference.
- **What it did show is weak.** The order of its usable controls agrees with people only loosely, and not beyond chance (ρ = 0.33 to 0.46). With twenty controls this model may pass or fail. This amendment does not try to change which: the pass mark stays as registered.
- **The other three primary models** (Llama 3.1 8B, OLMo 2 13B, Phi-3 medium) answered the same ten controls in a timing run on 19 December, with only four simulated people per control and prompt style. They had 7, 6 and 9 usable controls. Four answers are often equal by chance, so this is a hint, not a result.

**What this can lead to.** If no model passes the check in the real run, the primary forecast stays empty and is reported as such, and only the labelled "ungated" set (change 3) is scored.

Every number in this section and the next is rebuilt from the stored raw answers in `docs/pilot/2026-12-21/` by `python scripts/pilot_tables.py`.

## 4. The three hosts compared for Llama 3.3 70B

The same 1,800 control questions, with the same seeds, were sent to three companies.

| | CoreWeave | Parasail | AkashML |
|---|---|---|---|
| Number format | fp16 | fp8 | fp8 |
| Readable answers | 100% | 100% | 100% |
| Cost of the test (USD) | 0.27 | 0.07 | 0.07 |
| Usable controls, of ten | 8 | 7 | 8 |
| Same answer when the same host is asked again with the same seed (120 questions) | not tested | 95.8% | 99.2% |
| Prompt tokens for the 1,800 questions | 353,794 | 355,594 | 389,794 |

Two different hosts gave the same answer to the same question less often: CoreWeave and Parasail 82.1%, CoreWeave and AkashML 86.6%, Parasail and AkashML 82.6%. So part of the answer depends on the host, and one host has to be fixed. The two fp8 hosts differ from each other as much as from the fp16 host, so the number format is not what separates them.

**Parasail was chosen** because it answered everything, costs about a quarter of CoreWeave, and counts almost the same prompt length as CoreWeave. AkashML costs the same but adds 19 tokens to every prompt; that is the length of the two date lines in Meta's own chat template, so it is probably those lines, but the company does not say, and a date line would make the prompt change from day to day. DeepInfra's cheaper copy refused 40 of 40 quick requests.

## 5. New hosts for three newer models

The plan put these three on free services. Checked on 22 December 2026:

- **Groq** (Qwen 3.8 27B, gpt-oss-120b): its replies state a limit of 100 questions a day per model for this account. One pass needs about 20,600 and 36,300.
- **Google AI Studio** (Gemma 4 31B): one answer took 69 seconds, because the model writes a long thinking text first. One pass needs about 35,100.

All five robustness models were then asked 240 questions from two **registered** controls (never a target) on OpenRouter, 32 at a time, with the study's own prompts and settings:

| Model | Host (number format) | Thinks first | Answered, of 240 | Readable | Mean answer length (tokens) | USD per 1,000 questions | Chosen |
|---|---|---|---|---|---|---|---|
| gpt-oss-120b | CoreWeave (fp4) | always | 240 | 236 | 162 | 0.036 | **yes** |
| gpt-oss-120b | AkashML (fp4) | always | 240 | 237 | 175 | 0.041 | no |
| gpt-oss-120b | NEAR AI (fp4) | always | 240 | 236 | 164 | 0.030 | no |
| gpt-oss-120b | DeepInfra (bf16) | always | 240 | 238 | 171 | 0.036 | no |
| Qwen 3.8 27B | NEAR AI (fp8) | off | 240 | 240 | 11 | 0.022 | **yes** |
| Qwen 3.8 27B | CoreWeave (fp8) | off | 240 | 239 | 9 | 0.057 | no |
| Gemma 4 31B | Parasail (fp8) | off | 240 | 240 | 8 | 0.034 | **yes** |
| Gemma 4 31B | Parasail (fp8) | on | 240 | 227 | 494 | 0.229 | no |
| Qwen 2.5 72B | DeepInfra (fp8) | not a thinking model | 240 | 240 | 8 | 0.082 | **yes** |
| Mistral Nemo | DeepInfra (fp8) | not a thinking model | 240 | 239 | 8 | 0.006 | **yes** |

- **Rule:** no refused question, the number format the model was released in or fp8, then the lower price.
- **gpt-oss-120b:** OpenAI released it with 4-bit weights, so fp4 is its own format. NEAR AI and DeepInfra cost about the same or less, but in a first test a few minutes earlier they refused 3 and 41 of 240 questions; CoreWeave and AkashML refused none, and CoreWeave is the cheaper of the two.
- **Gemma 4 31B with thinking off:** with thinking on, 13 of 240 answers were unreadable and each question cost about seven times as much. With it off the model answers directly, as the four primary models do.

The numbers are in `docs/pilot/2026-12-22/host_load_test.json`, written by `python scripts/host_load_test.py`.

## 6. Why twenty controls, and what that does to the check

Simulation only, no language model (`scripts/gate_with_20_controls.py`, 4,000 runs, the real effect sizes of the controls):

| | 10 registered | 20 |
|---|---|---|
| Check can run if each control has a 5% chance of being unusable | 59.9% | 100% |
| … a 20% chance | 10.7% | 99.9% |
| … a 30% chance | 2.8% | 98.3% |
| A weak but informative model passes (no control lost) | 82.5% | 99.9% |
| The same model passes (each control has a 20% chance of being unusable) | 8.6% | 96.7% |
| A model that answers at random passes | 5.2% | 4.8% |

Adding controls therefore does not make it easier for a useless model to pass: that chance stays at the registered 5%. It makes it less likely that a useful model is thrown out or that the check cannot run. All twenty are published studies, so a model may also remember them: passing is a minimum requirement, not proof that a model can forecast.

![The 20 control studies and their known effects in people](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/controls_known_effects.png)

How the ten were chosen, and why the other 18 Many Labs 2 effects were not, is in `targets/controls/ML2_SELECTION.md`.

## 7. How this amendment is recorded

`docs/DEVIATIONS.md` lists it. The amended plan is locked again (`oracle.py lock-plan`) under a new fingerprint before any model is asked about a target; the first lock stays in `registry/` and on OSF, unchanged. The change is public on GitHub with its history and is added to the OSF registration as an update. The forecast lock records the fingerprint of the amended plan.

---
*This page is copied from [docs/AMENDMENT_1.md](https://github.com/keyur140/Replication-Oracle/blob/main/docs/AMENDMENT_1.md) in the repository; the repository copy is the reference.*

KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
