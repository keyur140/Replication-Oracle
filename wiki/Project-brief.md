# The Replication Oracle: project brief

**Author:** KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID https://orcid.org/0009-0008-5261-043X
**Affiliations:** 1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; 2) Independent researcher
*Conducted independently; not an official Brunel University London project.*
*Use of AI: the idea, questions and design are the author's; an AI assistant (Claude, by Anthropic) helped write code and drafts under the author's direction, and the author checked all of it.*

---

> **In easy words**
> - Many psychology findings fail when they are repeated. Repeating them is slow and costly.
> - This project lets open AI models play the people in a study and forecasts, **before** the repeat study reports, whether the finding will hold up.
> - Every forecast is locked with a digital fingerprint and registered in public first, then scored against the real result, hits and misses alike.

![How the Replication Oracle works, in eight steps.](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/how_it_works.png)

## 1. Problem

Large replication projects (Many Labs, the Reproducibility Project: Psychology, SCORE, CORE) found that a large share of published findings do not replicate. Choosing which findings to re-test is itself expensive. Human prediction markets can forecast replication outcomes better than chance, but they need many experts per study. "Silicon samples", language models answering as simulated participants, are cheap and fast. To our knowledge (searches of 21 December 2026), nobody has yet registered such forecasts of replication outcomes **in advance** and tested whether they add to the simple strength of the original evidence.

## 2. Aim

Test whether silicon-sample forecasts from open-weight language models add information about replication success **beyond the original p-value and sample size** (H1), with forecasts locked before outcomes are public.

## 3. Approach

| Step | What happens |
|---|---|
| Targets | Two-condition contrasts from replications that are live, or that reported after the primary models' training cutoff (2023-12-31). Every field cites a source; a second screener re-checks every fact |
| Materials | The study's verbatim materials, plus a disguised version (new names, places and wording) approved by the PI |
| Silicon participants | 4 primary open-weight models × 3 prompt styles, with personas drawn from the replication's population, N matched to the replication |
| Forecast | Random-effects pooling of the cells; probability that the replication will be significant in the original direction |
| Locks | Step 1: the plan is locked and registered on OSF. Step 2: the forecasts are locked and registered before any outcome is entered |
| Score | Against the p-value + N baseline, a coin-toss baseline and human forecasts where they exist |

![Two locks, both before any outcome.](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/two_locks.png)

## 4. Status on 2026-12-18

![Key numbers, read from the package files.](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/key_numbers.png)

- **Done:** 19 targets approved and coded (Wave 0); disguises approved; all 9 models pinned; plan lock code, OSF and GitHub tooling; 82 automatic tests pass; readiness check shows 0 blockers.
- **Now:** step 1, the plan lock is registered on OSF.
- **Next:** a pilot on the known-answer controls on free GPU notebooks; then the full silicon run; then the forecast lock (step 2) on OSF before any outcome is entered.
- **Not done, by design:** no model has been run on any target; no replication outcome has been entered or looked at.

## 5. Timeline

![Timeline from the models' training cutoffs to the main test.](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/timeline.png)

## 6. Risks and how they are handled

| Risk | Handling |
|---|---|
| Too few targets for a strong test | Rolling locked waves until 60 targets count, or 2028-12-31; power is reported honestly at every stage |
| Models remember the published result | Training-cutoff date rule per model, disguised materials, leak scan, memorisation probe |
| Several targets from one paper | A one-target-per-study sensitivity analysis is pre-registered |
| Hosted models change silently | Weights pinned by commit; local models by file digest; drift check at the end |
| Researcher degrees of freedom | Every rule, seed and threshold is in the locked plan; every decision is logged in `docs/DECISIONS.md`; deviations in `docs/DEVIATIONS.md` |
| Cost | Local models on free GPU notebooks; hosted models on low-cost APIs through OpenRouter, each at one fixed host (estimate of 2026-12-22: about 20 USD in all, of which about 12 for Llama 3.3 70B and about 8 for the five robustness models) |

## 7. Outputs

OSF registration (plan, then forecasts), the GitHub repository with every file and its SHA-256, PDFs of every document, an open benchmark of the frozen targets (no outcomes) so other forecasters can compete on the same targets, and later a Stage 2 report with all results, positive or negative.

---
*This page is copied from [docs/PROJECT_BRIEF.md](https://github.com/keyur140/Replication-Oracle/blob/main/docs/PROJECT_BRIEF.md) in the repository; the repository copy is the reference.*

KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
