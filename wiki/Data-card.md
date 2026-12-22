# Data card: Replication Oracle

**Author:** KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID https://orcid.org/0009-0008-5261-043X
**Affiliations:** 1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; 2) Independent researcher
*Conducted independently; not an official Brunel University London project.*
**Licence:** CC BY 4.0 · **Version:** 1.8.0 (Amendment 1, 2026-12-22; plan first locked 2026-12-18)

> **In easy words**
> - The study makes **simulated** answers: AI models play pretend participants. No real person takes part and no personal data are used.
> - So far, only the plan, the targets and their materials exist. **No model has been run on any target and no replication outcome has been entered.**
> - Every file gets a SHA-256 fingerprint, so anyone can check that nothing changed after it was registered.

![The 19 Wave 0 targets and the size of each ORIGINAL effect. No replication outcome is shown: none has been entered.](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/targets_original_effects.png)

## What exists now (step 1, plan lock)
- 19 target specs (`targets/specs/`): verbatim materials, original statistics with their source and conversion, replication plan and dates, ten coded study features, `evidence:` quotes and file hashes, and the PI's sign-off.
- 19 approved disguises (`targets/disguises/`), 20 active known-answer controls plus 2 proposed (`targets/controls/`).
- Screening registers (`screening/`): every candidate considered, with the reason for inclusion or exclusion, and the second screener's report.
- The plan lock (`registry/PLAN-*/`): manifest of SHA-256 fingerprints, root hash, plan summary and a bundle of every locked file.
- Exploratory material made before the plan was final, labelled as such: a synthetic validation (`docs/validation_results.json`, `docs/figures/`) and one pilot on the controls (`docs/pilot/`).

## What the full run will make (step 2)

- Raw silicon-participant replies (JSONL), one per simulated participant, with persona,
  condition, seed, prompt hash, and the provider-reported model id and fingerprint.
- Memorisation-probe replies per model and target.
- Per-cell effect sizes, per-target forecasts and baselines (CSV).
- Replication outcomes coded from published reports (CSV, with source URL per row).
- Benchmark target pack (materials and original statistics; no outcomes).

## What the data are NOT
- No human participants were recruited; no personal data. Personas are synthetic.
- Simulated replies are not human responses and must not be reported as such.

## Collection
Open-weight language models: three local models (Llama 3.1 8B, OLMo 2 13B and Phi-3 medium
via Ollama, pinned by registry manifest digest) and hosted models (OpenRouter, one fixed host per model,
pinned by Hugging Face weights commit); see `docs/MODEL_CARD.md`; settings in config/study.yaml and
config/models.yaml; one master seed; full provenance in run.json. Every prompt must pass a
leak scan before it is sent. Forecast sets: primary (temperature 1.0), t07
(temperature 0.7) and disg (disguised materials). Drift re-ask results in drift/.

## Integrity
Every file is listed with its SHA-256 in MANIFEST.sha256; the root hash is in the
OSF registration. Verify with `python oracle.py verify registry/<freeze_id>`.
Triple verification results (provenance, independent recomputation, re-execution)
are in verification/ and repeat with `python oracle.py verify-run --run <run>`.
Exact environment: requirements.lock and Dockerfile.

## Known limitations
Hosted APIs may not honour seeds exactly (the stored replies are the record); model
training cutoffs are as stated by providers; target materials are transcribed from
public protocols. Quality rules may drop cells or whole models (parse failures,
answer collapse, positive controls, known-answer gate); dropped models are listed and
labelled uninformative, never replaced.

## How to cite
See README "How to cite" and CITATION.cff.

---
*This page is copied from [docs/DATA_CARD.md](https://github.com/keyur140/Replication-Oracle/blob/main/docs/DATA_CARD.md) in the repository; the repository copy is the reference.*

KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
