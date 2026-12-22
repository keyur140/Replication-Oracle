# Known-answer controls from Many Labs 2: how the ten were chosen

Added by Amendment 1 (`docs/AMENDMENT_1.md`), 2026-12-21, before any model was asked any of them.

**Source.** Klein, R. A., et al. (2018). Many Labs 2: Investigating variation in replicability across samples
and settings. *Advances in Methods and Practices in Psychological Science, 1*(4), 443-490.
Effect sizes: global effects in Table 2 (https://osf.io/ux3eh, "Table 2.pdf"). Wording: the study's own US
English survey files (https://osf.io/iumfx, slates 1 and 2). Primary outcome of each effect: the project's
codebook for primary analyses (https://osf.io/iumfx).

**Rule, applied to all 28 effects in the order of the codebook.** An effect is used if (1) Table 2 gives it as
Cohen's d, (2) it is a comparison of two randomly assigned groups, (3) people only read text, (4) the primary
outcome is the answer to one question, and (5) it does not come from the same paper as a target of this study.
Nothing was chosen or left out because of its size. No model had been asked any of the 28 effects.

| # | Effect | d [95% CI] | Used? | Reason |
|---|---|---|---|---|
| 1 | Direction and SES (Huang et al., 2014) | 0.55 / 0.03 | no | answer is a click on a map (rule 3) |
| 2 | Structure and goal pursuit (Kay et al., 2014) | −0.02 | no | outcome is a mean of three items (rule 4) |
| 3 | Incidental disfluency (Alter et al., 2007) | −0.03 | no | manipulation is a hard-to-read font (rule 3) |
| 4 | Moral foundations (Graham et al., 2009) | 0.29 | no | relation with measured politics, no random groups (rule 2) |
| 5 | **Affect and risk** (Rottenstreich & Hsee, 2001) | −0.08 [−0.13, −0.03] | **yes** | `CTRL_NEG_ml2_affect_risk` |
| 6 | **Priming consumerism** (Bauer et al., 2012) | 0.12 [0.07, 0.17] | **yes** | `CTRL_POS_ml2_consumer_label` |
| 7 | Correspondence bias (Miyamoto & Kitayama, 2002) | 1.81 / 1.84 | no | several items and a covariate (rule 4) |
| 8 | Disgust and homophobia (Inbar et al., 2009) | q = 0.05 | no | Cohen's q (rule 1) |
| 9 | **Incidental anchors** (Critcher & Gilovich, 2008) | 0.04 [−0.01, 0.09] | **yes** | `CTRL_NEG_ml2_incidental_anchor` |
| 10 | Social value orientation (Van Lange et al., 1997) | −0.03 | no | relation with number of siblings, no random groups (rule 2) |
| 11 | **Trolley dilemma 1** (Hauser et al., 2007) | 1.35 [1.28, 1.41] | **yes** | `CTRL_POS_ml2_trolley_switch_push` |
| 12 | Status and well-being (Anderson et al., 2012) | −0.04 | no | writing task and three scales (rule 4) |
| 13 | False consensus 1 (Ross et al., 1977) | 1.18 | no | groups formed by the person's own choice (rule 2) |
| 14 | False consensus 2 (Ross et al., 1977) | 0.95 | no | groups formed by the person's own choice (rule 2) |
| 15 | Position and power (Giessner & Schubert, 2007) | 0.03 | no | manipulation is a picture (rule 3) |
| 16 | **Framing** (Tversky & Kahneman, 1981) | 0.40 [0.35, 0.45] | **yes** | `CTRL_POS_ml2_price_framing` |
| 17 | **Trolley dilemma 2** (Hauser et al., 2007) | 0.25 [0.20, 0.30] | **yes** | `CTRL_POS_ml2_trolley_side_means` (its diagram only repeats the text) |
| 18 | **Tempting fate** (Risen & Gilovich, 2008) | 0.18 [0.14, 0.22] | **yes** | `CTRL_POS_ml2_tempting_fate` |
| 19 | Actions are choices (Savani et al., 2010) | −0.21 / −0.12 | no | many actions per person, each rated for choice and importance (rule 4) |
| 20 | Intuitive reasoning (Norenzayan et al., 2002) | 0.95 / 0.56 | no | sorts pictures (rule 3) |
| 21 | **Less is better** (Hsee, 1998) | 0.78 [0.74, 0.83] | **yes** | `CTRL_POS_ml2_less_is_better` |
| 22 | Moral typecasting (Gray & Wegner, 2009) | 0.95 | no | same paper as the two live targets (rule 5) |
| 23 | Moral cleansing (Zhong & Liljenquist, 2006) | 0.00 | no | typing out a story, then rating ten products (rule 4) |
| 24 | Assimilation and contrast (Schwarz et al., 1991) | q = −0.07 | no | Cohen's q (rule 1) |
| 25 | **Choosing or rejecting** (Shafir, 1993) | −0.13 [−0.18, −0.09] | **yes** | `CTRL_NEG_ml2_choose_reject` |
| 26 | Priming warmth (Zaval et al., 2014) | −0.03 | no | sentence-unscrambling task before the outcome (rule 4) |
| 27 | **Intentional side effects** (Knobe, 2003) | 1.75 [1.70, 1.80] | **yes** | `CTRL_POS_ml2_side_effect` |
| 28 | Direction and similarity (Tversky & Gati, 1978) | 0.01 | no | many country pairs per person (rule 4) |

Two values with a slash are Table 2's separate figures for WEIRD and less WEIRD samples. The files named
`CTRL_POS` replicated in Many Labs 2 (global effect in the original direction, interval above zero); the three
named `CTRL_NEG` did not. A positive d always means the direction the original paper claimed.

Any change to the wording is listed in each file under `materials_adaptations`: one phrase about a diagram that is
not shown (trolley 2), a table written as lines of text and one of five items asked (consumer label), a product
picture left out (incidental anchor), a click instruction left out (affect and risk). Every sentence was compared
with the survey files by `scripts/check_verbatim.py`.
