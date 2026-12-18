# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Silicon participants: demographic profiles matched to each replication sample.

Each target's `population` block describes who the human replication
recruits. We draw one profile per silicon participant from that
description, using a seed derived from (master_seed, target, index), so
the same participant gets the same profile for every model and prompt
style. That makes model and prompt comparisons paired.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass

from .util import rng_for

EDUCATION_LEVELS = [
    "high school diploma", "some college", "a bachelor's degree",
    "a master's degree", "a doctoral or professional degree",
]
DEFAULT_EDU_WEIGHTS = [0.30, 0.25, 0.28, 0.13, 0.04]


@dataclass
class Persona:
    pid: str
    age: int
    gender: str
    country: str
    education: str
    student: bool

    def as_dict(self) -> dict:
        return asdict(self)


def _pick(rng, items, weights=None):
    if weights is None:
        return rng.choice(items)
    total = sum(weights)
    r = rng.random() * total
    acc = 0.0
    for it, w in zip(items, weights):
        acc += w
        if r <= acc:
            return it
    return items[-1]


def sample_persona(master_seed: int, target_id: str, index: int, population: dict) -> Persona:
    rng = rng_for(master_seed, "persona", target_id, index)
    age_cfg = population.get("age", {"mean": 35, "sd": 12, "min": 18, "max": 80})
    lo, hi = int(age_cfg.get("min", 18)), int(age_cfg.get("max", 80))
    for _ in range(100):
        a = rng.gauss(float(age_cfg.get("mean", 35)), float(age_cfg.get("sd", 12)))
        if lo <= a <= hi:
            break
    else:
        a = (lo + hi) / 2
    age = int(round(a))

    f = float(population.get("female_share", 0.5))
    nb = float(population.get("nonbinary_share", 0.0))
    u = rng.random()
    gender = "woman" if u < f else ("non-binary person" if u < f + nb else "man")

    countries = population.get("countries", {"United States": 1.0})
    if isinstance(countries, list):
        countries = {c: 1.0 for c in countries}
    country = _pick(rng, list(countries.keys()), list(countries.values()))

    student_share = float(population.get("student_share", 0.1))
    student = rng.random() < student_share
    if student:
        education = "some college" if age < 23 else _pick(rng, ["some college", "a bachelor's degree"])
    else:
        edu = population.get("education", None)
        if edu:
            education = _pick(rng, list(edu.keys()), list(edu.values()))
        else:
            education = _pick(rng, EDUCATION_LEVELS, DEFAULT_EDU_WEIGHTS)
    return Persona(pid=f"{target_id}-{index:05d}", age=age, gender=gender,
                   country=country, education=education, student=student)


def assign_condition(master_seed: int, target_id: str, index: int, condition_ids: list[str]) -> str:
    """Balanced block randomisation: every block of k participants gets
    each condition once, in a seeded random order."""
    k = len(condition_ids)
    block = index // k
    rng = rng_for(master_seed, "assign", target_id, block)
    order = condition_ids[:]
    rng.shuffle(order)
    return order[index % k]
