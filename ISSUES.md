# Issues log

Every problem met while building and running the study, in the order it happened, with what was done.
Nothing is deleted from this log. KEYUR SHAILESHKUMAR PATEL · ORCID 0009-0008-5261-043X

| # | Date | Issue | What was done |
|---|---|---|---|
| 1 | 2026-11-21 | Google AI Studio no longer offers Gemma 3 27B; Gemma 4 always writes a thinking block and rejects seed and reasoning settings | Gemma 4 31B used in the robustness set with `send_seed: false` and a 1,024-token cap (REPRODUCE.md) |
| 2 | 2026-11-21 | Free tiers answered only 2 to 4 replies a minute; a full controls run took about 15 hours | Runs resume cleanly in chunks; budgets in `oracle.py budget` |
| 3 | 2026-11-27 | Readiness audit: no live targets, draft control wording, unpinned models | Publishing put on hold until cleared (publish/AUDIT_2026-11-27.md) |
| 4 | 2026-12-14 | Groq dropped Llama 3.1 8B | Hosted copy disabled; local digest-pinned copy kept (Q22) |
| 5 | 2026-12-14 | Truly live, text-only replications are scarce; most CORE replications report within days of registering | Post-cutoff arm carries power; rolling locked waves until 60 targets (D19, D25) |
| 6 | 2026-12-15 | The memorisation check counted only `finding_famous == 1` | Fixed to 1 or 2 (D24) |
| 7 | 2026-12-15 | Several sites (PCI RR, OpenAI, arXiv, Qwen blog) are blocked from the build machine | Facts taken from OSF, OpenAlex and Hugging Face APIs; the gpt-oss cutoff came through search only (DECISIONS Q7) |
| 8 | 2026-12-15 | With the newest robustness model's cutoff (2026-08-14), the robustness set could use only the 2 live targets | Date rule applied per model (D27): 12 of 19 targets usable |
| 9 | 2026-12-15 | The demo's fixed fake outcome date fell before the demo freeze, so the benchmark step stopped | Fake outcomes re-dated to the day after the demo freeze |
| 10 | 2026-12-18 | The author's laptop cannot run the local models; no extra spending wanted | Plan registered first, models run later on free GPU notebooks (D29) |
