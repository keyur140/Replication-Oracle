# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""How the known-answer gate behaves with the 10 registered controls and with
the 20 of Amendment 1. Simulation only: no language model is used.

Same model types and noise as `gate_operating_characteristics` in
scripts/exploratory_validation.py (decision D16), but with the real known
effects of the control files. Two questions:
  1. How often does the gate pass a good, a weak and an uninformative model?
  2. How often can the check run at all (at least 10 usable controls) when each
     control has some chance of being unusable for a model (answer collapse,
     refusals)?

Run:  python scripts/gate_with_20_controls.py
"""
import sys
from pathlib import Path

import numpy as np
from scipy import stats as st

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from oracle.targets import load_targets  # noqa: E402

SIMS, SEED, NEED, ALPHA = 4000, 20261221, 10, 0.05
KINDS = {"good (fidelity 1.0, error 0.15)": (1.0, 0.0, 0.15), "weak (fidelity 0.6, bias 0.1, error 0.25)": (0.6, 0.10, 0.25),
         "very weak (fidelity 0.3, error 0.25)": (0.3, 0.0, 0.25), "no signal (random answers)": (0.0, 0.0, 0.0)}


def pass_rate(ds, kind, unusable, rng):
    """Share of simulated models that pass: at least NEED usable controls, rho > 0 and one-sided p < ALPHA."""
    f, b, e = kind
    hits = 0
    for _ in range(SIMS):
        est = f * ds + b + rng.normal(0, e, len(ds)) + rng.normal(0, 0.09, len(ds))
        ok = rng.random(len(ds)) >= unusable
        if ok.sum() < NEED:
            continue
        rho, p2 = st.spearmanr(est[ok], ds[ok])
        hits += bool(rho > 0 and p2 / 2 < ALPHA)
    return hits / SIMS


def main():
    ts = load_targets([ROOT / "targets" / "controls"])
    sets = {"10 registered": [t for t in ts if "_ml2_" not in t.id], "20 (Amendment 1)": ts}
    sets = {k: np.array([t.raw["known_human_effect_d"] for t in v], float) for k, v in sets.items()}
    rng = np.random.default_rng(SEED)
    print(f"{SIMS} simulations, seed {SEED}")
    print("chance that the check can run, by the chance that one control is unusable")
    for q in (0.0, 0.05, 0.10, 0.20, 0.30):
        print(f"  {q:4.0%}  " + "  ".join(f"{k}: {st.binom.cdf(len(d) - NEED, len(d), q):7.2%}" for k, d in sets.items()))
    for q in (0.0, 0.20):
        print(f"pass rate when each control is unusable with chance {q:.0%}")
        for name, kind in KINDS.items():
            print(f"  {name:42s} " + "  ".join(f"{k}: {pass_rate(d, kind, q, rng):6.1%}" for k, d in sets.items()))


if __name__ == "__main__":
    main()
