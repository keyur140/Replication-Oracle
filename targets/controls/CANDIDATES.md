# Known-answer controls: verified values and proposed set (PI chooses the final 12)

Decided 2026-11-03 (PI, D16): 12 controls with known large-sample human
results, at least 10 usable, gate at alpha .05 (`quality_rules.known_answer_gate`).

## Source and how the values were read

Klein, R. A., et al. (2014). Investigating variation in replicability: A "Many Labs"
replication project. *Social Psychology, 45*(3), 142-152. https://doi.org/10.1027/1864-9335/a000178

All values below are the **weighted aggregate d** from **Table 2 (p. 148)**, 99% CI as
printed, read from the published PDF on 2026-11-14. **PI: confirm each value against
the table before freezing.** Note: the PDF text layer drops minus signs in the flag and
currency rows; their lower CI bounds are negative (inferred).

| Effect (ML1) | Weighted d | 99% CI | N | Text-only? | Status |
|---|---|---|---|---|---|
| Anchoring: babies born | 2.42 | [2.33, 2.51] | 5,609 | yes | **proposed** |
| Anchoring: Mt. Everest | 2.23 | [2.14, 2.32] | 5,627 | yes | alternative |
| Allowed / forbidden | 1.96 | [1.88, 2.04] | 6,292 | yes | **proposed** |
| Anchoring: Chicago | 1.79 | [1.71, 1.87] | 5,284 | yes | alternative |
| Anchoring: distance to NYC | 1.17 | [1.09, 1.25] | 5,362 | yes | alternative |
| Implicit/explicit math attitudes | 0.79 | [0.75, 0.83] | — | no (IAT) | excluded |
| Retrospective gambler's fallacy | 0.61 | [0.54, 0.68] | 5,942 | yes | **proposed** |
| Gain vs loss framing | 0.60 | [0.53, 0.67] | 6,271 | yes | **in use** |
| Sex differences, implicit math | 0.53 | [0.46, 0.60] | 5,842 | no (IAT) | excluded |
| Low vs high category scales | 0.49 | [0.40, 0.58] | 5,899 | yes | **proposed** |
| Quote attribution | 0.32 | [0.25, 0.39] | 6,325 | yes | **proposed** |
| Norm of reciprocity | 0.30 | [0.23, 0.37] | 6,276 | yes (order adapted) | **proposed** |
| Sunk costs | 0.27 | [0.20, 0.34] | 6,330 | yes | **in use** |
| Imagined contact | 0.13 | [0.07, 0.19] | 6,336 | yes | **proposed** (weak) |
| Flag priming (US) | 0.03 | [−0.04, 0.10] | 4,896 | image prime, adapted to text | **proposed** (failed) |
| Currency priming | 0.02 | near zero, CI includes 0 | 6,333 | image prime, adapted to text | **proposed** (failed) |
| Placebo (built in) | 0 | — | — | yes | **in use** |

Proposed 12 = 3 in use + 9 drafts in `proposed/`: spread from 0 to 2.42, with three
near zero (placebo, flag, currency) and one weak (imagined contact). Only one anchoring
item is used, because anchoring items share a mechanism and would dominate the ranking.

## What the PI still has to do

1. Confirm the 12 (or swap: e.g. Mt. Everest for babies, or a failed text-only effect
   from Many Labs 2/3 instead of the image-prime adaptations).
2. Replace the DRAFT materials in each `proposed/*.yaml` with the **verbatim** Many Labs 1
   materials (OSF https://osf.io/wx7ck/), then move the file up into `targets/controls/`.
3. Note on d for binary outcomes: ML1 reports all effects in d units; the pipeline converts
   binary outcomes with log-odds × √3/π. The gate uses rank order (Spearman), so the
   conversion does not change the gate result, but the calibrated shrinkage factor should
   be read with this in mind.

Rules: text-only procedure; large multi-lab estimate; spread of effects with at least three
near zero; verbatim materials; no control is also a target.

## Update 2026-12-14 (v1.4.0)

- All Table 2 weighted d values above were re-checked against the Many Labs 1 manuscript PDF on OSF (https://osf.io/wx7ck) and match.
- Verbatim Many Labs 1 materials (Measures_US_Version.docx, https://osf.io/xvpu3) are now in every active control, checked with `scripts/check_verbatim.py`. Wording added by the pipeline is listed in each file under `materials_adaptations`.
- Active (10 with a known human effect, plus the placebo): anchoring babies, allowed/forbidden, gambler's fallacy, gain/loss framing, category scales, quote attribution, reciprocity, sunk costs, imagined contact.
- Still in `proposed/`: flag priming and currency priming. Many Labs 1 used image primes, so no verbatim text version exists (DECISIONS Q24).
- Quote attribution uses the Many Labs 1 quote (George Washington vs Osama Bin Laden) and its scale (1 = strongly agree, 9 = strongly disagree), so the contrast is disliked minus liked.
- Reciprocity uses Many Labs 1's North Korea wording.
- Imagined contact asks the first of the four Many Labs 1 DV items only; the human d = 0.13 is for the four-item mean.

## Update 2026-12-21 (Amendment 1, v1.8.0)

- Ten controls from Many Labs 2 added, so 20 are active. How they were chosen, with the reason for each of the 28 effects, is in `ML2_SELECTION.md`; why they were needed is in `docs/AMENDMENT_1.md`.
- The gate still needs at least 10 usable controls at one-sided p < .05. A model with fewer has not passed.
- Flag and currency priming stay in `proposed/` (image primes, Q24).
