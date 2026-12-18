# Post-cutoff arm: first drafts and screening log (2026-12-14)

KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID https://orcid.org/0009-0008-5261-043X

Status: drafts for PI review. Nothing here is in `targets/specs/`, nothing is frozen, and no
replication outcome is recorded anywhere in this folder.

## Method

Same rules as the live arm (`docs/TARGET_SEARCH_PROTOCOL.md`), with one difference: these
replications have already reported, so they can only serve models whose training ended before the
results became public. For each study:

1. Materials were copied word for word from the replication's own Stage 1 questionnaire export on
   OSF and checked by `scripts/check_verbatim.py`.
2. Original statistics come from the Stage 1 manuscript and supplementary, with the conversion to
   d written out in each spec.
3. `first_public_date` is the OSF date of the first file whose NAME suggests results (real data,
   Stage 2, results preprint). File names and dates only; no results file was opened, so the
   person who typed the materials did not know the outcome.
4. Outcomes are entered later, by the PI, from the Stage 2 report, only after the freeze.

Latest training cutoff in the primary model set: 2024-09-30. All drafts below became public after it.
None is eligible for the robustness set while its cutoffs are placeholders (2026-06-30).

## Five studies screened

| Replication | Registration | Decision | Reason |
|---|---|---|---|
| McKenzie et al. (2006), policy defaults | https://osf.io/p9qb4 | 7 draft specs | Experiments 2 and 3 are two-condition text vignettes with a three-way choice. Experiment 1 is correlational (no manipulation): excluded. |
| Arkes et al. (1994), windfall gains | https://osf.io/x78wh | 2 draft specs | Studies 1 and 2 drafted. Study 3 was a null result in the original and the replication team left it out of its own success criteria: excluded. |
| Anderson et al. (2012) Study 5, status and overconfidence | https://osf.io/4pnyz | excluded | Correlational (trait desire for status predicting overconfidence on a knowledge test). No condition contrast. The replication's Study 2 is a new extension, not a replication. |
| Wolsko et al. (2016), moral framing | https://osf.io/nhpj8 | excluded | The hypothesis is an interaction between measured political orientation and framing, and each message is paired with photographs. |
| Newman et al. (2011), celebrity contagion | https://osf.io/gnrhf | excluded for now | Participants name their own celebrity, outcomes are multi-item composites over three objects, and the key tests are factorial main effects and interactions. Would need a pipeline extension. |

## Draft specs (9)

| File | Original test | d (converted) | Planned n per condition | First public |
|---|---|---|---|---|
| PC_CORE_McKenzie2006_S2_willing | chi2(2, N = 103) = 51.4 | 2.502 | 300 | 2025-12-17 |
| PC_CORE_McKenzie2006_S2_ought | chi2(2, N = 103) = 62.2 | 2.249 | 300 | 2025-12-17 |
| PC_CORE_McKenzie2006_S3_more_enrolled | chi2(2, N = 70) = 52.6 | 2.932 | 200 | 2025-12-17 |
| PC_CORE_McKenzie2006_S3_self_enrolled | chi2(2, N = 70) = 29.3 | 1.493 | 200 | 2025-12-17 |
| PC_CORE_McKenzie2006_S3_hr_enrolled | chi2(2, N = 70) = 6.1 | 0.664 | 200 | 2025-12-17 |
| PC_CORE_McKenzie2006_S3_hr_ought | chi2(2, N = 70) = 48.2 | 2.675 | 200 | 2025-12-17 |
| PC_CORE_McKenzie2006_S3_hr_want | chi2(2, N = 70) = 39.7 | 1.893 | 200 | 2025-12-17 |
| PC_CORE_Arkes1994_S1_spend_preference | t(91) = 2.97 | 0.623 | 350 | 2025-09-29 |
| PC_CORE_Arkes1994_S2_invest | chi2(1, N = 92) = 5.00 | 0.552 | 350 | 2025-09-29 |

All nine pass the spec checker and the verbatim check.

## Things the PI should know

- **Clustering.** Nine specs come from two papers. The seven McKenzie specs share two scenarios and
  one sample, so they are far from independent. The analysis must cluster by paper, or the PI may
  keep one spec per study. This also means the count of specs overstates the amount of evidence.
- **Very large original effects.** Six of the McKenzie effects have d above 1.4. Such targets are
  easy to forecast and add little to discrimination. Worth deciding whether to cap or stratify.
- **Chi-square mismatch (Arkes Study 2).** The Stage 1 gives 5.00 in one place and 4.07 in another.
  They are the uncorrected and continuity-corrected tests on the same counts.
- **Yield.** Two of five reported replications produced usable contrasts. The same rate over the
  other reported CORE replications (Arkes 1996, Read et al. 1999, Tsang 2006, Fox and Rottenstreich
  2003, Thaler 1999, Baron and Szymanska 2011, Norton et al. 2007, Bown et al. 2003) needs each
  one's results date checked first: their PCI RR recommendations in OpenAlex are dated from
  2024-02 to 2025-05, the index does not say which stage each one is, and any whose results were
  public by 2024-09-30 is ineligible for the primary set.

## Update 2026-12-15: wider screen

Register of every reported replication screened so far: `post_cutoff_screening_2026-12-15.csv` (32 rows).
Method for the date check: list the file names and dates of each OSF project (no file opened) and
look up PCI RR recommendations in OpenAlex. A student thesis posted after data collection is treated
as public results, without opening it.

| Outcome | Count |
|---|---|
| Drafted | 3 replications, 10 specs (McKenzie 7, Arkes 1994 2, Norton 2007 1) |
| Excluded: results public before 2024-09-30 | 21 |
| Excluded: design does not fit the pipeline | 4 |
| Needs a PI decision | 3 (effort moralization, 21-country mental accounting, KKT fairness) |
| Possible live target, not post-cutoff | 1 (Hsee & Kunreuther 2000: Stage 1 accepted 2023-06, no results found) |

New draft: `PC_CORE_Norton2007_S1b_know_more.yaml`. It is a one-sample test of a choice answer
against 50%, which the pipeline now supports (v1.5.0).

**Main finding.** The CORE pipeline reports fast. Most of its replications had public results
before the primary set's latest cutoff (2024-09-30, Qwen 2.5), so they cannot serve as post-cutoff
targets. Only replications whose Stage 1 was accepted from about mid-2024 onward qualify. Two ways to
grow the arm:
1. Drop Qwen 2.5 from the primary set or treat it separately. The latest cutoff would then be
   2024-04-30 (Mistral, as set in config/models.yaml) and nine more replications whose first
   results evidence falls between May and September 2024 become eligible: Tsang 2006 (2024-05-16),
   Arkes 1996 (2024-06-04), Read 1999 (2024-06-12), Weiner 1988 (2024-06-30), Fox & Rottenstreich
   2003 (2024-07-02), and Bown 2003, Kahneman & Tversky 1973, Barasch 2014 and Olivola & Shafir 2013
   (theses 2024-05-02/03). Each still needs its design screened. This changes the model line-up,
   so it is the PI's call; the Mistral cutoff must also be confirmed on its model card (Q7).
2. Screen non-CORE sources (Many Labs follow-ups, AMPPS RRRs, journal Registered Reports) from
   2025-2026, which needs the same date and design checks.

**Blinding note.** On 2026-12-15 a web search summary showed the screener the headline result of
the 21-country mental accounting study while checking its date. That study is not drafted; if the
PI accepts it, the person who types its specs should be someone who has not seen that summary.

## Update 2026-12-15, part 2 (after D20, D22 and D23)

The PI moved Qwen 2.5 to the robustness set (D20) and OLMo 2 13B replaced Mistral Nemo in the
primary set (D23), so the primary set's latest training cutoff is now **2023-12-31** (model cards).
Thirteen reported replications became eligible on date and were screened on design and sources.
Dates are OSF `date_created` of the project's files (name and folder only; no results file opened).

| Replication | Decision | Why |
|---|---|---|
| Arkes 1996 (Studies 2, 3) | 2 targets approved | first results 2024-06-04 |
| Tsang 2006 (Study 3) | 1 target approved | composite gratitude rating; real data 2024-05-16 |
| Read, Loewenstein & Rabin 1999 (Study 5) | 1 target approved | thesis 2024-05-02 (earlier than first thought; found by the code route) |
| Fox & Rottenstreich 2003 (Studies 1b, 4) | 2 targets approved | first results 2024-06-29 |
| Olivola & Shafir 2013 (Experiment 4) | 1 target approved | thesis 2024-05-03 |
| Weiner 1988; Bown 2003 | excluded (design) | see register |
| Kahneman & Tversky 1973 | excluded (design) | S3: each participant rates one of six descriptions (2 x 6 ANOVA) while the original averaged five per person; S6: two answers per scenario (GPA, then confidence); S5: no test statistic; others null, correlational or descriptive |
| Barasch et al. 2014 | excluded (design) | original reports only factorial F tests, not the two-condition contrasts the hypotheses name |
| Monin & Miller 2001 | excluded (design) | credential earned by choosing among applicants shown in photos; outcome pools two scenarios |
| Bastian et al. 2012 | excluded (date) | real data and Stage 2 on OSF 2023-08-10 |
| Lerner & Keltner 2001 | excluded (date) | thesis on OSF 2023-09-11 |
| Baron & Szymanska 2011 | excluded (date) | real data on OSF 2023-08-03 |

The three "needs PI" rows were closed under the blanket sign-off (D22) with the recommended default,
exclusion: effort moralization (original N and p not sourced), 21-country mental accounting
(screener saw the outcome; original statistics not in the replication files), KKT fairness (no
protocol). Hsee & Kunreuther 2000 stays a possible live target pending the team's answer.

**Lesson.** The PCI RR recommendation date is not the first public date. The project's own files
(real data, Stage 2 drafts, theses) often appear months earlier, so the file list must always be read.

**Count.** 19 approved targets (2 live, 17 post-cutoff from 8 replications), all second-screened
with no FAIL (`screening/second_screen_2026-12-15.csv`). The 60-target minimum needs a wider search:
CORE projects whose first results appeared in 2024 or later but which never went through PCI RR,
and non-CORE Registered Reports from 2024 to 2026.

**Wider sweep, 2026-12-15 (part 3).** All public OSF projects since 2022-06 where the CORE lead is a
contributor (153 nodes, 30 replication projects) were compared with the register; 10 new replication
projects plus one Registered Report from the live register were screened by file names and dates.
None qualifies (register rows dated 2026-12-15): pictures (Västfjäll 2014), class replications with no
preregistration (McKenna 1993, Pronin 2001, Fischhoff 1977), results before the cutoff (Pronin & Kugler
2010, Tversky & Kahneman 1971), measured groups or correlational designs (Rozin 1997, Kasser & Ryan
1993), graphics (Galesic 2009), no public files (Hardisty & Weber 2009), not a replication (hg7p9).
The CORE and PCI RR sources are exhausted at the 2023-12-31 cutoff; the target count goes to the PI (Q28).
