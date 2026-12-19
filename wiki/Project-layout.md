## Project layout

| Folder or file | What is in it |
|---|---|
| `oracle.py` | The command line: `readiness`, `validate`, `lock-plan`, `status`, `simulate`, `analyze`, `freeze`, `score`, `waves`, `budget`, `second-screen` and more |
| `src/oracle/` | The study code: targets, prompts, personas, model backends, analysis, scoring, waves, registry (locks), verification |
| `config/` | `study.yaml` (every setting, seed and threshold), `models.yaml` (the nine models and their pins), `features.yaml` |
| `targets/specs/` | The 19 approved Wave 0 targets, each with sources, evidence and sign-off |
| `targets/disguises/` | The approved disguised materials |
| `targets/controls/` | Known-answer controls |
| `screening/` | Screening registers, second-screener report, review pages |
| `registry/PLAN-*/` | The plan lock: manifest of SHA-256 fingerprints, root hash, plan summary, bundle |
| `docs/` | Protocol, decisions, deviations, introduction, brief, impact, model and data cards, pictures (`docs/img/`), PDFs (`docs/pdf/`) |
| `tests/` | Automatic tests (run on every push) |
| `tools/` | Pictures, PDFs, fingerprints, OSF upload and registration |
| `wiki/` | These wiki pages |
| `pages/` | Builds the public live ledger website (GitHub Pages) from the package files |
| `OSF_REGISTRATION.md` | Links, DOI and fingerprints of the OSF registration |
| `SHA256SUMS.txt` | A fingerprint for every file; check with `sha256sum -c SHA256SUMS.txt` |


---
*This page is copied from [README.md](https://github.com/keyur140/Replication-Oracle/blob/main/README.md) in the repository; the repository copy is the reference.*

KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
