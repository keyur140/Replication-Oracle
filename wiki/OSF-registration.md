# OSF registration

> **In easy words:** the whole plan was locked and put on OSF, a public research archive, on 18 December 2026, **before any AI model was run on any study and before any real result was looked at.** OSF keeps a permanent, time-stamped copy that nobody can change, not even the author.

![Two locks, both before any outcome](https://raw.githubusercontent.com/keyur140/Replication-Oracle/main/docs/img/two_locks.png)

| What | Value |
|---|---|
| Registration | https://osf.io/dzwgq/ |
| DOI | [10.17605/OSF.IO/DZWGQ](https://doi.org/10.17605/OSF.IO/DZWGQ) |
| Registered | 2026-12-18 15:43 UTC, public the same day |
| Template | OSF Preregistration (all 23 answers filled) |
| Plan lock | `PLAN-20261218T153402Z` (158 files) |
| Root hash | `1ad976f6e57514103912ef781518deb89a091743ac4cdc8c8e688bb646d78b3f` |
| Release zip | `replication-oracle-v1.7.0.zip`, SHA-256 `7c2225a55aa6cafe280dddc145afbe5ec2f387b762548aa01fc2467c516e3b2f` |

**What is on OSF:** 251 files. The full package unpacked (226 files) plus the release zip, the plan lock folder, and 13 colourful PDFs. Every file was checked by SHA-256 when uploaded and again while signed out after the registration became public: **246 of 246 matched, and 23 of 23 answers matched word for word.** One extra folder holds an earlier, unregistered lock of the same plan (see [ISSUES #12](https://github.com/keyur140/Replication-Oracle/blob/main/ISSUES.md)).

## Check it yourself

```bash
sha256sum -c replication-oracle-v1.7.0.zip.sha256
unzip replication-oracle-v1.7.0.zip && cd replication-oracle
sha256sum -c SHA256SUMS.txt
python oracle.py status        # MATCHES_PLAN_LOCK PLAN-20261218T153402Z
```

Full record: [OSF_REGISTRATION.md](https://github.com/keyur140/Replication-Oracle/blob/main/OSF_REGISTRATION.md).

---
KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID [0009-0008-5261-043X](https://orcid.org/0009-0008-5261-043X)

