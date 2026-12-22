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
| 11 | 2026-12-18 | The OSF token was refused (401) partway through the first upload to the draft registration, then accepted again about an hour later | Upload resumed into the same draft; files already on OSF with the same SHA-256 were skipped (`tools/osf_upload.py`) |
| 12 | 2026-12-18 | The plan was locked three times on 2026-12-18 before registration: at 14:10 (before the illustrated documents were added), at 15:32 (before the GitHub repository was renamed) and at 15:34 (final). Only the 15:34 lock, PLAN-20261218T153402Z, was registered. The 14:10 lock folder had already been uploaded to the draft and OSF does not allow files to be removed after submission, so the registration also holds `project_files/replication-oracle/registry/PLAN-20261218T141015Z/` (5 files) | Recorded here and in `OSF_REGISTRATION.md`. That folder is an earlier snapshot of the same plan and is not the registered plan; the registered root hash is `1ad976f6e57514103912ef781518deb89a091743ac4cdc8c8e688bb646d78b3f` |
| 13 | 2026-12-21 | Entry 12 says the plan was locked three times on 2026-12-18. The lock records show four: 14:10:15, 15:31:44, 15:32:28 and 15:34:02 UTC (the final one) | Corrected here; entry 12 stays as written. Only the 15:34 lock was registered |
| 14 | 2026-12-21 | The first Kaggle run (360 answers on the controls) worked, but each program keeps to the registered limit of 30 calls a minute, far below what the GPU can do | One program per study, side by side, each within the limit (`kaggle/pilot/`) |
| 15 | 2026-12-21 | The cost quoted for Llama 3.3 70B (about 20 USD) was wrong: `oracle.py budget` left out the disguised rerun, and OpenRouter moves requests between seven hosts that charge from 0.10 to 0.72 USD per million prompt tokens | Three hosts compared on 1,800 control questions each; one fixed host per model and a corrected budget (Amendment 1) |
| 16 | 2026-12-21 | The known-answer check needs ten usable controls and the plan has exactly ten. In the pilot Llama 3.3 70B had only 7 or 8, because nearly every simulated person gave the same answer, and the code then kept the unchecked model although the protocol text says it has not passed | Ten more controls, and "could not be checked" counts as not passed (Amendment 1) |
| 17 | 2026-12-21 | "Nobody has tested…" and "the first prospective test" were too strong: a search found close work from 2026 | Wording corrected and the work cited (Amendment 1) |
| 18 | 2026-12-22 | The free services planned for three robustness models cannot carry the run: Groq allows this account 100 questions a day per model, and Google AI Studio took 69 seconds for one Gemma 4 answer | Moved to OpenRouter, one fixed host each; to keep the cost near 20 USD the five robustness models answer the main questions once (Amendment 1) |
| 19 | 2026-12-22 | A service error could have entered the data: a failed call was followed at once by a try with the next seed, and an error message inside a normal reply counted as an unreadable answer. Every pilot answer was readable, so nothing was affected | Failed calls are asked again later with the same seed, and a run stops by itself after 20 errors in a row (Amendment 1) |
