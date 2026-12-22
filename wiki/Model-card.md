# Model card: the language models of the Replication Oracle

**Author:** KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID https://orcid.org/0009-0008-5261-043X
**Affiliations:** 1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; 2) Independent researcher
*Conducted independently; not an official Brunel University London project.*
*Use of AI: the idea, questions and design are the author's; an AI assistant (Claude, by Anthropic) helped write code and drafts under the author's direction, and the author checked all of it.*

---

> **In easy words**
> - The study does not train any model. It **uses** nine existing open-weight language models as simulated participants.
> - Four older models (the **primary set**) decide the main test. Five newer ones (the **robustness set**) are a separate check.
> - Each model is pinned to an exact file fingerprint or published version, so anyone can run the very same model again.
> - A model is never asked about a result that was public before it stopped learning (its training cutoff).

![What a silicon sample is: the study's question goes in, many simulated people answer, and the difference becomes a forecast.](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/silicon_sample.png)

## The nine models

| Set | Model | Developer | Training cutoff used | Runs on | Pinned to | Weights licence |
|---|---|---|---|---|---|---|
| Primary | Llama 3.1 8B Instruct (q8_0) | Meta | 2023-12-31 | Ollama on a free GPU notebook | `sha256:b158ded7…` (registry manifest) | Llama 3.1 |
| Primary | Llama 3.3 70B Instruct | Meta | 2023-12-31 | OpenRouter, fixed host Parasail (fp8) | Hugging Face commit `6f6073b4…` | Llama 3.3 |
| Primary | OLMo 2 13B Instruct (q8_0) | Allen Institute for AI | 2023-12-31 | Ollama on a free GPU notebook | `sha256:54d0ec72…` (registry manifest) | Apache-2.0 |
| Primary | Phi-3 medium 14B 4k Instruct (q8_0) | Microsoft | 2023-10-31 | Ollama on a free GPU notebook | `sha256:87e27f01…` (registry manifest) | MIT |
| Robustness | Qwen 2.5 72B Instruct | Alibaba Qwen | 2024-09-19 (release date; no cutoff stated) | OpenRouter, fixed host DeepInfra (fp8) | Hugging Face commit `495f3936…` | Qwen licence |
| Robustness | Mistral Nemo 12B Instruct | Mistral AI | 2024-07-18 (release date; no cutoff stated) | OpenRouter, fixed host DeepInfra (fp8) | Hugging Face commit `04d8a905…` | Apache-2.0 |
| Robustness | Gemma 4 31B it | Google | 2025-01-31 | OpenRouter, fixed host Parasail (fp8), thinking off | Hugging Face commit `842da379…` | Apache-2.0 |
| Robustness | Qwen 3.8 27B | Alibaba Qwen | 2026-08-14 (release date; no cutoff stated) | OpenRouter, fixed host NEAR AI (fp8), thinking off | Hugging Face commit `37561816…` | Apache-2.0 |
| Robustness | gpt-oss-120b | OpenAI | 2024-06-30 | OpenRouter, fixed host CoreWeave (fp4, the released format), thinks before answering | Hugging Face commit `b5c939de…` | Apache-2.0 |

Full hashes, the exact provider model names and the source of every cutoff are in `config/models.yaml` and `REPRODUCE.md`. Rule (D23): a model whose card states no training cutoff is given its weights release date, which is the latest date its training data could reach.

![Training cutoff of each model and the dates the post-cutoff results first went public.](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/models_and_cutoffs.png)

## Who may forecast what

![Primary models may forecast all 19 Wave 0 targets. Newer models skip targets whose results were public before their cutoff (rule D27).](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/date_rule_matrix.png)

## How the models are used

| Item | Value |
|---|---|
| Task | Answer a study's question as a simulated participant with a given age, gender, country, education and student status |
| Prompt styles | First-person persona, interview profile, minimal (no persona) |
| Settings | Temperature 1.0 (primary), 0.7 (robustness rerun, primary models only); top_p 1.0; up to 1,024 tokens; a per-call seed where the provider accepts one |
| Answer format | Strict JSON; up to two retries with new seeds; still invalid means recorded and excluded |
| Quality gates | Cell dropped if more than 20% unparseable or answers collapse; model dropped if it fails every positive control or the known-answer gate; a dropped model is reported as uninformative and never replaced |
| Memorisation checks | Per-model date rule, disguised materials (separate rerun, primary models only), leak scan of every prompt, memorisation probe at temperature 0 |

## Not in the model sets

- **Claude (Anthropic)** may be run only as a clearly labelled, closed-model extra on the 2 live targets and the known-answer controls (D29). Its weights are closed and its training data may include the post-cutoff results, so it is never part of the primary or robustness sets and never enters a confirmatory test.
- Llama 3.1 8B on Groq was dropped by the provider on 2026-12-14 and stays disabled.

## Known limits

- OpenRouter passes a request to one of several host companies. Since Amendment 1 each model has one fixed host and its name is stored with every reply; in a test on the controls two hosts gave a different answer to the same seeded question about one time in six, the same host asked twice 1 to 4 times in a hundred (`docs/AMENDMENT_1.md`).
- Hosted providers cannot prove which weights they serve; the pinned commit records which weights were requested, and a drift check re-asks a fixed sample at the end.
- Some providers do not honour seeds exactly; the stored replies are the record.
- gpt-oss-120b's own chat template writes the current date into every prompt, so its prompts are not exactly the same from one day to the next (robustness set only).
- Quantised local models (q8_0) can answer slightly differently from full-precision copies.
- Simulated participants are not people, and their answers must never be reported as human data.

---
*This page is copied from [docs/MODEL_CARD.md](https://github.com/keyur140/Replication-Oracle/blob/main/docs/MODEL_CARD.md) in the repository; the repository copy is the reference.*

KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
