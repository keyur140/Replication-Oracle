# Models

![Training cutoffs](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/models_and_cutoffs.png)

![Who may forecast what](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/date_rule_matrix.png)


| Set | Model | How it runs | Pinned to |
|---|---|---|---|
| Main | Llama 3.1 8B | local (Ollama) | file digest |
| Main | Llama 3.3 70B | hosted API, one fixed host (Parasail) | Hugging Face weights commit |
| Main | OLMo 2 13B | local (Ollama) | file digest |
| Main | Phi-3 medium | local (Ollama) | file digest |
| Robustness | Qwen 2.5 72B, Mistral Nemo, Gemma 4 31B, Qwen 3.8 27B, gpt-oss-120b | hosted APIs, one fixed host each | Hugging Face weights commit |

A model never forecasts a target whose results were public on or before its own training cutoff (D27). Exact ids and hashes: `REPRODUCE.md`.

---
KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
