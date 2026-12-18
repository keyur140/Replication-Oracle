## Guardrails (each enforced in code and checked by a test)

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

---
*This page is copied from [docs/INTRODUCTION.md](https://github.com/keyur140/Replication-Oracle-/blob/main/docs/INTRODUCTION.md) in the repository; the repository copy is the reference.*

KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
