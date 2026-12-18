# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Simulation-based power analysis for H1 (silicon Brier < p+N baseline Brier).

Generative model (per target i):
  latent replication propensity  z_i ~ N(0, 1);  P(success) = logistic(mu + z_i)
  baseline forecast   = logistic(mu + r_b * z_i + sqrt(1 - r_b^2) * e_bi)
  silicon forecast    = logistic(mu + r_s * z_i + sqrt(1 - r_s^2) * e_si)
  corr(e_b, e_s) = rho  (both forecasters see some of the same signal)

r_b and r_s set how much true signal each forecaster has; their AUCs are
reported, so assumptions can be stated as 'baseline AUC ~0.62, silicon
AUC ~0.70'. Three tests are simulated:
  brier_beats_pN        one-sided paired test of per-target Brier differences
  adds_info_beyond_pN   logistic y ~ logit(baseline) + logit(silicon), LR test
  auc_above_chance      Mann-Whitney test of silicon forecasts
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import stats as st

from . import stats as S


def simulate_power(n_targets: list[int], r_silicon: list[float], r_baseline: float = 0.45,
                   rho: float = 0.3, mu: float = 0.0, sims: int = 2000, alpha: float = 0.05,
                   seed: int = 1, predictability: float = 1.0) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    rows = []
    for rs in r_silicon:
        aucs_s, aucs_b = [], []
        for n in n_targets:
            hits = hits_inc = hits_auc = 0
            k = predictability
            for _ in range(sims):
                z = rng.standard_normal(n)
                y = (rng.random(n) < 1 / (1 + np.exp(-(mu + k * z)))).astype(float)
                e = rng.multivariate_normal([0, 0], [[1, rho], [rho, 1]], size=n)
                pb = 1 / (1 + np.exp(-(mu + k * (r_baseline * z + np.sqrt(1 - r_baseline ** 2) * e[:, 0]))))
                ps = 1 / (1 + np.exp(-(mu + k * (rs * z + np.sqrt(1 - rs ** 2) * e[:, 1]))))
                d = (ps - y) ** 2 - (pb - y) ** 2
                t = d.mean() / (d.std(ddof=1) / np.sqrt(n)) if d.std(ddof=1) > 0 else 0
                hits += st.t.cdf(t, n - 1) < alpha
                if len(np.unique(y)) == 2:
                    hits_inc += S.incremental_validity(ps, pb, y)["p_one_sided"] < alpha
                    hits_auc += st.mannwhitneyu(ps[y == 1], ps[y == 0], alternative="greater").pvalue < alpha
                if n == n_targets[-1] and len(aucs_s) < 300:
                    aucs_s.append(S.auc(ps, y))
                    aucs_b.append(S.auc(pb, y))
            rows.append({"n_targets": n, "silicon_signal_r": rs, "baseline_signal_r": r_baseline,
                         "predictability": k,
                         "power_brier_beats_pN": hits / sims,
                         "power_adds_info_beyond_pN": hits_inc / sims,
                         "power_auc_above_chance": hits_auc / sims})
        for r in rows:
            if r["silicon_signal_r"] == rs:
                r["approx_auc_silicon"] = float(np.nanmean(aucs_s))
                r["approx_auc_baseline"] = float(np.nanmean(aucs_b))
    return pd.DataFrame(rows)
