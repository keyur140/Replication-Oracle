# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Guards that run before and after data collection.

leak scan       Before any prompt is sent, check it for words that could
                tell the model this is a famous or replicated study:
                "replication", "Many Labs", the replication project name,
                the original first author's surname. A hit stops the run.
                (Same idea as MEWS name-blinding.)
answer collapse Share of the most common answer in each condition. A model
                that gives everyone the same answer carries no information
                about individual differences (the music study's audio judge
                gave 1,152 identical scores).
known-answer    Does each model's control effects track the known human
                effects? Lesson from the music study: a measure can pass
                every software check and still mean nothing.
"""

from __future__ import annotations

import re
from collections import Counter

import numpy as np
import pandas as pd
from scipy import stats as st

from .targets import Target

GENERIC_TERMS = ["replicat", "many labs", "registered report", "preregist", "pre-regist",
                 "osf.io", "pci rr", "psychological science accelerator", "open science collaboration"]

# fixed prompt scaffolding: a term found here is not a leak (e.g. surname "Read")
_SCAFFOLD = None


def _scaffold() -> str:
    global _SCAFFOLD
    if _SCAFFOLD is None:
        from . import prompts as P
        _SCAFFOLD = " ".join([P.STUDY_FRAME, "You are taking part in a research study. Answer as yourself, "
                              "the way this real person would, not as an AI assistant. You are simulating one "
                              "respondent in a social science survey. Stay in character and answer as this "
                              "respondent would. Respondent profile Interviewer Please give the respondent's "
                              "answer. You are a participant in a psychology study. Reply with ONLY a JSON "
                              "object and nothing else, in this exact form For example Question Options Scale"])
    return _SCAFFOLD


def leak_terms(t: Target) -> list[tuple[str, bool]]:
    """(term, case_sensitive_whole_word). Generic terms match as substrings."""
    terms: list[tuple[str, bool]] = [(g, False) for g in GENERIC_TERMS]
    proj = str((t.replication or {}).get("project") or "")
    for tok in re.split(r"[/,;()]+|\s+via\s+", proj):
        tok = tok.strip()
        if len(tok) >= 4 and not tok.lower().startswith("stage"):
            terms.append((tok, tok.isupper()))
    cit = str((t.original or {}).get("citation") or "")
    surname = cit.split(",")[0].strip()
    if re.fullmatch(r"[A-Za-z\-' ]{3,}", surname or ""):
        terms.append((surname, True))
    allow = {a.lower() for a in (t.raw.get("screening") or {}).get("leak_allow", []) or []}
    scaffold = _scaffold()
    out = []
    for term, cs in terms:
        if term.lower() in allow:
            continue
        if _find(term, cs, scaffold, generic=term in GENERIC_TERMS):
            continue
        out.append((term, cs))
    return out


def _find(term: str, case_sensitive: bool, text: str, generic: bool = False) -> bool:
    if generic:
        return term in text.lower()
    flags = 0 if case_sensitive else re.IGNORECASE
    return re.search(r"(?<![A-Za-z])" + re.escape(term) + r"(?![A-Za-z])", text, flags) is not None


def scan_messages(messages: list[dict], t: Target) -> list[str]:
    text = "\n".join(m["content"] for m in messages)
    return [term for term, cs in leak_terms(t)
            if _find(term, cs, text, generic=term in GENERIC_TERMS)]


def scan_target(t: Target, styles: list[str], master_seed: int) -> list[str]:
    """Build the first prompt of every style and condition order and scan it."""
    from .personas import sample_persona
    from .prompts import build_messages
    hits = set()
    persona = sample_persona(master_seed, t.id, 0, t.population)
    orders = [[c] for c in t.condition_ids] if t.design_type != "within" else [t.condition_ids]
    for style in styles:
        for conds in orders:
            msgs, _ = build_messages(style, t, persona, conds)
            hits.update(scan_messages(msgs, t))
    return sorted(hits)


# ---------------------------------------------------------------- disguise
# Weekday and month names, and common capitalised words, are not surface details of a study.
_CAP_OK = {"I", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun", "Monday", "Tuesday", "Wednesday", "Thursday",
           "Friday", "Saturday", "Sunday", "Yes", "No", "NOT", "Definitely", "Strongly", "Please", "Imagine"}
_NUM_RE = re.compile(r"\d+(?:,\d{3})*(?:\.\d+)?")


def _materials(t: Target) -> list[tuple[str, str]]:
    """(where, text) for every piece of material a participant sees."""
    out = []
    for c in t.raw["design"]["conditions"]:
        out.append((f"condition {c['id']}", str(c.get("text") or "")))
        if c.get("question"):
            out.append((f"condition {c['id']} question", str(c["question"])))
        for o in c.get("options") or []:
            out.append((f"condition {c['id']} option", str(o)))
    dv = t.raw["design"]["dv"]
    if dv.get("question"):
        out.append(("dv question", str(dv["question"])))
    for o in (dv.get("options") or []) + (dv.get("labels") or []):
        out.append(("dv option/label", str(o)))
    return out


def _proper_names(text: str) -> set[str]:
    """Capitalised words that do not start a sentence (likely names, places, brands)."""
    names = set()
    for m in re.finditer(r"(?<![.!?:\n\"(]\s)(?<!^)\b([A-Z][A-Za-z\-']+)", text, re.M):
        w = m.group(1)
        before = text[:m.start()].rstrip()
        if not before or before[-1] in '.!?:"(\n':
            continue
        if w not in _CAP_OK:
            names.add(w)
    return names


def _longest_shared_run(a: str, b: str) -> int:
    """Longest run of identical consecutive words in a and b (case-insensitive)."""
    x, y = re.findall(r"[\w$%'.,-]+", a.lower()), re.findall(r"[\w$%'.,-]+", b.lower())
    best, prev = 0, [0] * (len(y) + 1)
    for i in range(1, len(x) + 1):
        cur = [0] * (len(y) + 1)
        for j in range(1, len(y) + 1):
            if x[i - 1] == y[j - 1]:
                cur[j] = prev[j - 1] + 1
                best = max(best, cur[j])
        prev = cur
    return best


def disguise_checks(t: Target, styles: list[str], master_seed: int, max_shared_run: int = 10) -> list[dict]:
    """Checks of one target's disguised materials (D13). FAIL: a study cue in the
    disguised prompts, or a surface term of the original (`avoid` in the disguise
    file) still present. WARN: a capitalised name of the original reused, numbers
    that differ from the original, or a long run of words copied from the original.
    Structure (same conditions, same number and order of options and labels) is
    enforced when the target loads."""
    d = t.disguised()
    if d is None:
        return []
    from .personas import sample_persona
    from .prompts import build_messages
    rows = []
    hits = scan_target(d, styles, master_seed)
    rows.append({"check": "D1 leak scan of the disguised prompts", "status": "FAIL" if hits else "PASS",
                 "detail": ", ".join(hits)})
    persona = sample_persona(master_seed, d.id, 0, d.population)
    orders = [[c] for c in d.condition_ids] if d.design_type != "within" else [d.condition_ids]
    prompt_text = "\n".join(m["content"] for st_ in styles for conds in orders
                            for m in build_messages(st_, d, persona, conds)[0])
    avoid = [str(a) for a in ((t.raw.get("disguise") or {}).get("avoid") or [])]
    found = [a for a in avoid if re.search(r"(?<![A-Za-z])" + re.escape(a) + r"(?![A-Za-z])", prompt_text, re.I)]
    rows.append({"check": "D2 surface terms of the original absent (avoid list)",
                 "status": "FAIL" if found else ("PASS" if avoid else "WARN"),
                 "detail": ", ".join(found) if found else ("" if avoid else "no avoid list given")})
    orig, dis = _materials(t), _materials(d)
    o_names = set().union(*[_proper_names(x) for _, x in orig]) if orig else set()
    d_text = "\n".join(x for _, x in dis)
    reused = sorted(n for n in o_names if re.search(r"(?<![A-Za-z])" + re.escape(n) + r"(?![A-Za-z])", d_text))
    rows.append({"check": "D3 capitalised names of the original not reused", "status": "WARN" if reused else "PASS",
                 "detail": ", ".join(reused)})
    num_o = sorted(_NUM_RE.findall("\n".join(x for _, x in orig)))
    num_d = sorted(_NUM_RE.findall(d_text))
    diff = sorted((Counter(num_o) - Counter(num_d)).elements()), sorted((Counter(num_d) - Counter(num_o)).elements())
    rows.append({"check": "D4 the same numbers as the original", "status": "WARN" if diff[0] or diff[1] else "PASS",
                 "detail": (f"only in original: {diff[0]}; only in disguise: {diff[1]}") if diff[0] or diff[1] else ""})
    runs = [_longest_shared_run(a, b) for (_, a), (_, b) in zip(orig, dis)]
    worst = max(runs) if runs else 0
    rows.append({"check": f"D5 no run of {max_shared_run} or more words copied from the original",
                 "status": "WARN" if worst >= max_shared_run else "PASS", "detail": f"longest shared run: {worst} words"})
    st_ = (t.raw.get("disguise") or {}).get("status")
    rows.append({"check": "D6 approved by the PI", "status": "PASS" if st_ == "APPROVED" else "TODO",
                 "detail": st_ or "inline disguise (no disguise file)"})
    return rows


# ---------------------------------------------------------------- collapse
def modal_shares(t: Target, valid: list[dict]) -> dict[str, float]:
    """Share of the most common answer, per condition."""
    by = {c: [] for c in t.condition_ids}
    for r in valid:
        for c, v in (r.get("answers") or {}).items():
            if c in by:
                by[c].append(v)
    out = {}
    for c, vals in by.items():
        if vals:
            out[c] = Counter(map(str, vals)).most_common(1)[0][1] / len(vals)
    return out


# ------------------------------------------------------------ known answer
def known_answer_check(controls: pd.DataFrame, targets: list[Target], cfg_gate: dict) -> pd.DataFrame:
    """Per model: Spearman between silicon pooled control effects and the
    known human effects. One-sided test (rho > 0). Having `min_controls` usable
    controls is part of passing (PROTOCOL 7.2d): a model with fewer has not shown
    that its answers carry information, so it does not pass (Amendment 1; the
    first version left such a model in the forecasts with only a warning)."""
    known = {t.id: t.raw.get("known_human_effect_d") for t in targets
             if t.role in ("positive_control", "negative_control", "known_answer_control")
             and t.raw.get("known_human_effect_d") is not None}
    min_k = int(cfg_gate.get("min_controls", 6))
    alpha = float(cfg_gate.get("alpha", 0.05))
    rows = []
    if controls.empty:
        return pd.DataFrame(columns=["model_id", "k_controls", "spearman_rho", "p_one_sided", "passed", "note"])
    for m, g in controls.groupby("model_id"):
        g = g[g.control_id.isin(known) & g.d_pooled.notna()]
        k = len(g)
        if k < min_k:
            rows.append({"model_id": m, "k_controls": k, "spearman_rho": np.nan, "p_one_sided": np.nan,
                         "passed": False, "note": f"fewer than {min_k} usable controls: not passed"})
            continue
        kd = np.array([known[c] for c in g.control_id], float)
        rho, p2 = st.spearmanr(g.d_pooled.to_numpy(float), kd)
        p1 = p2 / 2 if rho > 0 else 1 - p2 / 2
        rows.append({"model_id": m, "k_controls": k, "spearman_rho": float(rho), "p_one_sided": float(p1),
                     "passed": bool(rho > 0 and p1 < alpha), "note": ""})
    return pd.DataFrame(rows)
