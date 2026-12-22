# Deviations from the registered plan

Any change after the plan lock (`registry/PLAN-*`, registered on OSF) is listed here with its date, reason and
effect, before the affected step is run. The forecast freeze records the plan root hash, and `python oracle.py
status` shows any file that changed. KEYUR SHAILESHKUMAR PATEL · ORCID 0009-0008-5261-043X

| # | Date | What changed | Why | Effect on the results |
|---|---|---|---|---|
| 1 | 2026-12-21 | **Ten known-answer controls added** (from Many Labs 2; 20 in total). The pass mark of the check is unchanged | The check needs 10 usable controls and the plan had exactly 10; in a pilot of Llama 3.3 70B two or three of them became unusable, so the check could not run | The check can run. No target, forecast rule or hypothesis changes |
| 2 | 2026-12-21 | A model with fewer than 10 usable controls **has not passed** and is left out of the primary forecast | The registered text says so (PROTOCOL 7.2d); the code only warned and kept the model | Stricter than the registered code, equal to the registered text |
| 3 | 2026-12-21 | A labelled secondary forecast set, **"ungated"**, keeps every model whether or not it passed | If no model passed, there would be no registered forecast to score | One more secondary analysis; it never replaces the primary forecast |
| 4 | 2026-12-21 | One fixed host per OpenRouter model; the host's name is stored with every reply and checked by `verify-run` | OpenRouter moves requests between companies, and different hosts gave different answers to about 1 seeded question in 6 | Repeatable routing (Llama 3.3 70B: Parasail; Qwen 2.5 72B and Mistral Nemo: DeepInfra) |
| 5 | 2026-12-21 | The cap of ±10 on an effect size also applies when the spread of answers is almost zero | In the pilot, cells in which nearly everyone gave the same number came out at d = 391 and d = 722 | Only cells with almost no spread |
| 6 | 2026-12-21 | `oracle.py budget` counts all three passes and measures the real prompts | It left out the disguised rerun, so the cost quoted for Llama 3.3 70B was wrong | None on results |
| 7 | 2026-12-21 | Novelty wording corrected and recent related work cited (Stage 1 draft, project brief) | "The first prospective test" was too strong; a search found close work from 2026 | None on results |

All seven were made **before any model was asked about a target** and before any outcome was opened. The full reasons, the pilot tables and the list of what did not change are in [`AMENDMENT_1.md`](AMENDMENT_1.md).

---
*This page is copied from [docs/DEVIATIONS.md](https://github.com/keyur140/Replication-Oracle/blob/main/docs/DEVIATIONS.md) in the repository; the repository copy is the reference.*

KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)
