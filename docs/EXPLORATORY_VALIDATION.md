# Exploratory validation of the pipeline (synthetic data)

KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent) · ORCID https://orcid.org/0009-0008-5261-043X
MSc Artificial Intelligence student, Department of Computer Science, Brunel University London, UK; Independent researcher.
*Conducted independently; not an official Brunel University London project.*

First run 2026-11-03 (8 controls). **Re-run 2026-11-14 with the registered design: 12 known-answer
controls (D16), the Firth fallback for H1 (Q21), and a τ floor sensitivity analysis (Q2).** Command:
`python scripts/exploratory_validation.py --targets 90 --max-n 150 --mc-sims 2000` (seed 20261103).
Every number below is from the 2026-11-14 run and is in `docs/validation_results.json`; figures in
`docs/figures/`. Where the first run differed, it is noted.

> **What this is.** An exploratory check, done before registration, that the software does what the
> protocol says. Fake participants follow simple rules; **no language model was called**. Nothing here
> says whether real silicon samples work. It tells us the machinery is sound, the guards fire, and
> the primary test is honest and adequately powered.

## 1. Design

Three synthetic worlds of 90 findings each, run through the real pipeline: simulate → analyze →
triple verification → dry-run freeze → hash verification → scoring → independent recomputation.

- **Truth.** 45% of findings are true nulls; the rest have δ ~ N(0.35, 0.15). Originals (n ≈ 40 per
  condition) are published only if significant, so they are inflated. Replications use 2.5× the
  original n (50–400). Half yes/no choice, half 0–100 rating. Twelve known-effect controls
  (0, 0, 0, 0.10, 0.20, 0.25, 0.40, 0.50, 0.60, 0.90, 1.05, 1.20), as registered (D16). The first
  run used eight (0, 0, 0.10, 0.25, 0.40, 0.60, 0.90, 1.20).
- **W1 informative:** silicon signal = δ + N(0, 0.20). **W2 null:** silicon signal = 0.6 × d_original +
  N(0, 0.20) (no information beyond p and N). **W3 memorisation:** as W1, but one model copies the
  published replication result for 35% "famous" findings; a disguised rerun removes the cue.
- **Mock models:** sil_good (fidelity 1.0, error 0.15), sil_weak (0.6, bias +0.10, error 0.25),
  sil_noise (random answers), sil_collapse (identical answers); W3 adds sil_memo.
- Silicon N matched the replication but was capped at 150 per condition (the real study caps at 400).

## 2. Results

### 2.1 The pipeline recovers what was put in

| World | Findings forecast | r(pooled silicon d, injected signal) | r(pooled silicon d, true δ) | Replication rate |
|---|---|---|---|---|
| W1 informative | 90 / 90 | 0.89 | 0.72 | 40% |
| W2 null | 90 / 90 | 0.81 | 0.30 | 30% |
| W3 memorisation | 90 / 90 | 0.92 | 0.71 | 39% |

Per model (W1): sil_good tracked the true effect at r = 0.71 with no bias (−0.004); sil_weak at
r = 0.58; the noise and collapse models carried no signal (r = 0.11 and −0.09).

### 2.2 Every guard fired as intended

| Guard | W1 | W2 | W3 | Expected |
|---|---|---|---|---|
| Answer collapse drops sil_collapse | yes (all 306 cells) | yes | yes | yes |
| sil_noise removed by the gate | yes (ρ = −0.26) | yes (ρ = −0.25) | yes (ρ = −0.57) | yes |
| sil_good passes the gate | yes (ρ = 0.89) | yes (ρ = 0.92) | yes (ρ = 0.99) | yes |
| sil_weak passes the gate | **yes** (ρ = 0.85, p = .0003) | **yes** (ρ = 0.62, p = .016) | yes (ρ = 0.83) | ideally yes |
| sil_memo passes the gate (W3) | | | yes (ρ = 0.97) | yes: the gate cannot see memorisation; the disguise must |
| Leak scan (6 planted cases) | 6/6 correct: "replication", "Many Labs", author surname, OSF link flagged; clean text and a surname inside another word not flagged | | | 6/6 |
| Triple verification (5 checks) | passed | passed | passed | pass |
| Freeze hash verification | 1,274 files OK | 1,274 files OK | 3,118 files OK | pass |
| Scores recomputed with other code (Brier, AUC, H1 LR) | 3/3 match | 3/3 | 3/3 | match |

**Finding that changed the design.** In the first run, with 8 controls, the gate wrongly dropped the
weak but informative model in 2 of 3 worlds (W1 ρ = 0.54, p = .08; W2 ρ = 0.35) and let the noise
model through once by chance (W1 ρ = 0.65, p = .04; the positive-control rule then removed it).
With 12 controls (re-run above) the weak model passes in all three worlds and the noise model fails
the gate in all three. A 4,000-run simulation of the gate (2026-11-14 run; the first run gave the
same picture, e.g. weak model 66% → 85%):

| Model | 8 controls, α .05 | 8 controls, α .20 | 12 controls, α .05 | 12 controls, α .20 |
|---|---|---|---|---|
| Good (fidelity 1.0) | 99.4% pass | 100% | 100% | 100% |
| Weak (fidelity 0.6, bias 0.1, error 0.25) | 65% | 92% | 84% | 97% |
| Very weak (fidelity 0.3) | 30% | 62% | 39% | 73% |
| No signal | 5.0% | 18.8% | 4.9% | 18.5% |

The PI therefore raised the gate to **12 controls at α = .05** (decision D16).

### 2.3 Forecast accuracy and the hypotheses

Primary rule (same direction, p < .05), 90 findings per world.

| World | Forecaster | Brier | AUC | Calibration slope |
|---|---|---|---|---|
| W1 informative | Silicon | 0.206 | 0.73 | 0.47 |
| | p-value + N | 0.420 | 0.70 | 0.57 |
| | Base rate 0.5 | 0.250 | 0.50 | — |
| W2 null | Silicon | 0.308 | 0.62 | 0.38 |
| | p-value + N | 0.474 | 0.73 | 1.00 |
| | Base rate 0.5 | 0.250 | 0.50 | — |
| W3 memorisation | Silicon | 0.158 | 0.83 | 0.83 |
| | p-value + N | 0.425 | 0.68 | 0.76 |
| | Base rate 0.5 | 0.250 | 0.50 | — |

| Hypothesis | W1 informative | W2 null | W3 memorisation |
|---|---|---|---|
| **H1** adds information beyond p and N (LR test) | **supported**, p = .0004, coef 0.42 [0.17, 0.81] | **not supported**, p = .26 | supported, p < .0001, coef 0.81 [0.46, 1.57] |
| H1-Brier beats p + N | yes, Δ = −0.21 [−0.31, −0.11] | **yes, Δ = −0.17 [−0.23, −0.10]** (see below) | yes, Δ = −0.27 |
| H3 disagreement predicts failure | supported, coef −0.90 [−1.67, −0.39] | not supported, −0.39 [−1.34, 0.55] | supported, −1.50 [−2.70, −0.87] |

No fit showed separation, so H1 used plain maximum likelihood in every world (the Firth fallback is
tested separately in `tests/`). First run (8 controls): W1 p = .0009, W2 p = .19, same conclusions.

**Why H1 is incremental validity and not a Brier win.** In the null world, silicon beat p + N on
Brier score (p = .0001) even though it carried no information beyond p and N. The reason: p + N
forecasts from inflated originals are badly overconfident (mean forecast 0.84 vs 30% observed), so
almost anything beats them on Brier. The incremental-validity test correctly stayed silent
(p = .26). This confirms decision D10.

**Calibration.** Silicon forecasts were too extreme in W1 and W2 (slope 0.47 and 0.38; 1 is
perfect). In these worlds silicon error was 0.20 by construction, larger than the τ floor of 0.10.
This affects Brier and calibration, not H1 (which re-fits the scale). See 2.6 for the τ floor test.

### 2.4 Memorisation and the disguised run (W3)

Mean absolute error against the published replication effect:

| Model | Famous, original | Famous, disguised | Other, original | Other, disguised |
|---|---|---|---|---|
| sil_memo (memorises) | **0.113** | 0.183 | 0.250 | 0.221 |
| sil_good (honest) | 0.177 | 0.196 | 0.244 | 0.216 |
| sil_weak | 0.191 | 0.174 | 0.236 | 0.234 |

The memorising model looked 36% better than the honest one on famous findings with the original
materials. With disguised materials its advantage disappeared (0.183 vs 0.196). Comparing
original against disguised error per model, on famous findings, is the registered memorisation
signature. Pooled across models, the disguised forecasts agreed with the primary ones
(Spearman 0.83; Brier 0.154 vs 0.158), so the dilution by honest models hides one memoriser in
the pooled forecast; the per-model comparison does not.

### 2.5 False positives and power of H1 (Monte Carlo, 2,000 studies per setting)

| Targets | H1 false-positive rate (no signal) | Brier-win false-positive rate | AUC > 0.5 false-positive rate |
|---|---|---|---|
| 60 | 2.2% | 0.3% | 4.9% |
| 90 | 2.3% | 0.2% | 5.8% |
| 120 | 2.0% | 0.2% | 5.8% |

H1 is conservative (below the nominal 5%). Power at 90 targets (baseline AUC ≈ 0.61):

| Silicon AUC | 0.56 | 0.57 | 0.60 | 0.63 | 0.65 | **0.68** | 0.70 |
|---|---|---|---|---|---|---|---|
| H1 power | 10% | 16% | 30% | 44% | 63% | **80%** | 91% |
| Brier-win power | 2% | 2% | 4% | 10% | 18% | 35% | 48% |

Minimum detectable effect at 80% power with 90 targets: **silicon AUC ≈ 0.68** against a p + N
baseline of about 0.61. (The 2026-11-14 re-run of this grid at 1,000 simulations per point gave 78%
at AUC 0.67 and 91% at 0.70, consistent with the earlier 80% at 0.68.)

### 2.6 τ floor sensitivity (Q2)

The same raw replies were re-analysed and re-scored with five τ floors. Simulation does not depend on
τ, so only the forecast step changes.

| τ floor | W1 Brier | W1 slope | W2 Brier | W2 slope | W3 Brier | W3 slope | H1 conclusion (W1 / W2 / W3) |
|---|---|---|---|---|---|---|---|
| 0.10 (registered default) | 0.206 | 0.47 | 0.308 | 0.38 | 0.158 | 0.83 | yes / no / yes |
| 0.15 | 0.205 | 0.49 | 0.301 | 0.45 | 0.157 | 0.86 | yes / no / yes |
| 0.20 | 0.205 | 0.52 | 0.292 | 0.51 | 0.158 | 0.92 | yes / no / yes |
| 0.25 | 0.204 | 0.60 | 0.282 | 0.59 | 0.159 | 1.02 | yes / no / yes |
| 0.30 | 0.204 | 0.67 | 0.275 | 0.66 | 0.161 | 1.16 | yes / no / yes |

A larger floor makes forecasts less extreme. Calibration improves in every world up to 0.25; at
0.30 the strong-signal world (W3) becomes under-confident (slope 1.16). Brier barely moves (it
improves in the null world, 0.308 → 0.275), and **the H1 conclusion is the same at every floor**,
because H1 re-fits the scale. Choosing τ from these synthetic worlds would be circular (their error
was set by hand), so this only shows the direction and size of the effect. **PI decision 2026-11-14 (D17): τ floor = 0.20.** The other results in this document were run at the earlier default of 0.10; the 0.20 row above shows the registered setting.

## 3. What this does not show

- Whether real language models carry any signal: the mock models were told the answer with noise.
- Real-world error structure: real silicon errors may be correlated across models, prompts and
  findings in ways the mock does not reproduce.
- Real parse failures, refusals, rate limits or provider drift.
- The synthetic worlds' numbers (45% nulls, error 0.20) are assumptions, not estimates.

## 4. Changes made because of this validation

1. Known-answer gate: 8 → 12 controls, at least 10 usable (D16).
2. Memorisation is judged per model (original vs disguised error on famous findings), not only
   from the pooled forecast.
3. Q2 (τ floor) and Q21 (Firth regression if separation appears; seen in a 12-target test run)
   added to the PI's open questions.
4. (2026-11-14) Firth fallback implemented and wired into scoring and triple verification; the
   validation re-run with the registered 12-control design; τ floor sensitivity added (2.6).
