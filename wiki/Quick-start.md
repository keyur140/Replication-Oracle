# Quick start

```bash
pip install -r requirements.txt
python -m pytest -q                 # all tests
python oracle.py demo               # offline rehearsal with a fake model: simulate, analyse, freeze, score
python oracle.py status             # MATCHES_PLAN_LOCK, or the files changed since the registered plan
python oracle.py validate           # targets, eligibility per model, leak scan, disguise checks
python oracle.py readiness          # everything still missing before the forecast freeze
```

Full commands, pinned models and seeds: `REPRODUCE.md`.

---
KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
