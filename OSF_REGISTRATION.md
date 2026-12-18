# OSF registration

**Author:** KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID https://orcid.org/0009-0008-5261-043X
**Affiliations:** 1) MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; 2) Independent researcher
*Conducted independently; not an official Brunel University London project.*

> **In easy words:** the plan of the Replication Oracle was locked and registered in public on 18 December 2026, **before any language model was run on any target and before any replication outcome was entered.** Anyone can check that the code, settings, targets and documents below are the ones that were registered.

| What | Value |
|---|---|
| Registration | https://osf.io/dzwgq/ |
| DOI | [10.17605/OSF.IO/DZWGQ](https://doi.org/10.17605/OSF.IO/DZWGQ) |
| Registered | 2026-12-18 15:43 UTC (approved by the author and public the same day) |
| Template | OSF Preregistration (all 23 answers filled) |
| Step | Wave 0, step 1 of two (plan). Step 2, the forecast lock, will be a second, linked registration before any outcome is entered |
| Plan lock | `registry/PLAN-20261218T153402Z` |
| Plan root hash (158 files) | `1ad976f6e57514103912ef781518deb89a091743ac4cdc8c8e688bb646d78b3f` |
| Release zip on OSF | `replication-oracle-v1.7.0.zip` (228 files), SHA-256 `7c2225a55aa6cafe280dddc145afbe5ec2f387b762548aa01fc2467c516e3b2f` |
| GitHub | https://github.com/keyur140/Replication-Oracle |
| Licence | CC BY 4.0 (documents, materials, forecasts); code AGPL-3.0-only or a commercial licence (NOTICE.md) |

## What is on OSF

The registration holds 251 files in three folders:

| Folder | Content |
|---|---|
| `project_files/` | The release zip and its `.sha256`, and every file of the package unpacked (226 files: code, settings, the 19 targets, the approved disguises, controls, screening registers, documents, pictures, PDFs, tests, tools, wiki pages). The two empty `.keep` placeholders cannot be stored on OSF |
| `PLAN-20261218T153402Z/` | The registered plan lock: `MANIFEST.sha256`, `ROOT_HASH.txt`, `plan.json`, `bundle.tar.gz`, and the filled form `PREREGISTRATION_FILLED.md` |
| `pdf/` | 13 colourful PDFs: Introduction, Project Brief, Impact, Model Card, Data Card, Protocol, Decisions, Reproduce, Read Me First, Exploratory Validation, Deviations, Issues, and the filled preregistration |

Every file was checked against the local copy by SHA-256 when it was uploaded, and again **while signed out after the registration became public: 246 of 246 matched; all 23 answers matched word for word.**

One extra folder, `project_files/replication-oracle/registry/PLAN-20261218T141015Z/` (5 files), is an earlier lock of the same plan made at 14:10 before the illustrated documents were added. It was uploaded to the draft before the final lock and OSF does not allow removing files after submission. **It is not the registered plan** (ISSUES #12).

## Check it yourself

```bash
sha256sum -c replication-oracle-v1.7.0.zip.sha256      # the zip from OSF
unzip replication-oracle-v1.7.0.zip && cd replication-oracle
sha256sum -c SHA256SUMS.txt                            # every file
python oracle.py status                                # prints MATCHES_PLAN_LOCK PLAN-20261218T153402Z
```

## What happens next

1. **Pilot** on the known-answer controls on free GPU notebooks (exploratory, labelled).
2. **Silicon run** of Wave 0 with the pinned models; `freeze` refuses if any locked file changed.
3. **Forecast lock** (step 2), registered on OSF as a linked registration **before** any outcome is entered.
4. New targets join in rolling locked waves; the main test runs at 60 targets or on 2028-12-31.

Any change after registration is recorded in `docs/DEVIATIONS.md`; every problem in `ISSUES.md`.

## Use of AI tools

The research idea, questions, hypotheses and design choices are the author's. The code, documents and plan were written with help from an AI assistant (Claude, by Anthropic) under the author's direction and reviewed by the author, who takes full responsibility.
