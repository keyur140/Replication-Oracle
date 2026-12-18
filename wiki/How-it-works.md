# How it works

![How it works](https://raw.githubusercontent.com/keyur140/Replication-Oracle-/main/docs/img/how_it_works.png)

![What a silicon sample is](https://raw.githubusercontent.com/keyur140/Replication-Oracle-/main/docs/img/silicon_sample.png)

![Two locks](https://raw.githubusercontent.com/keyur140/Replication-Oracle-/main/docs/img/two_locks.png)


1. **Targets.** Preregistered direct replications whose results were not public at the time of the forecast (live arm), or first became public after every main model's training cutoff (post-cutoff arm). Verbatim materials come from the replication's Stage 1 files; results files are never opened.
2. **Silicon participants.** Each model answers the original materials as many simulated participants as the replication plans, in three prompt styles, with every random choice derived from one master seed.
3. **Forecast.** Per target, the silicon effect is pooled across models and prompts and turned into a probability that the human replication succeeds.
4. **Lock.** Step 1 locks the plan, code, targets and documents (`lock-plan`); step 2 locks the forecasts and every raw reply (`freeze`). Each lock is registered on OSF.
5. **Score.** When outcomes arrive, forecasts are compared with a p-value + N baseline, a base rate and public human forecasts: Brier score, AUC, calibration and the registered tests H1 to H3.

Safeguards: known-answer controls with a gate, a placebo control, a leak scan, disguised materials, a memorisation probe, a per-model date rule (D27) and a drift re-ask check.

---
KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
