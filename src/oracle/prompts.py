# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Prompt styles and answer parsing.

Three styles, run for every target and every model:

  first_person_persona  The model is told it IS a specific person.
  interview_profile     The model simulates a survey respondent with a
                        listed profile, framed as an interview.
  minimal_no_persona    No demographics at all: "you are a participant".

Every style ends with the same strict JSON answer instruction, so
parsing is identical across styles. Prompt text is versioned: its
SHA-256 is stored with every response.
"""

from __future__ import annotations

import json
import re
from typing import Any

from .personas import Persona
from .targets import Target
from .util import rng_for

PROMPT_VERSION = "1.0.0"

STUDY_FRAME = (
    "This is an online research study about how people think and make decisions. "
    "There are no right or wrong answers. Read the material carefully and give your honest answer."
)


def dv_for(target: Target, condition_ids: list[str]) -> dict:
    """The DV as one prompt shows it. A between or one_sample condition may
    carry its own `options` (same count, shown verbatim when the original
    survey worded the answer choices differently by condition); otherwise
    the target's dv is used unchanged."""
    dv = target.dv
    if len(condition_ids) == 1 and dv["type"] == "choice":
        c = {c["id"]: c for c in target.conditions}[condition_ids[0]]
        if c.get("options"):
            return {**dv, "options": list(c["options"])}
    return dv


def composite_value(dv: dict, parsed: dict) -> float:
    """Mean of a composite rating's items (keys i1..ik), reverse-coding the
    1-based item numbers listed in dv.reverse_items. If dv.composite_items is
    given, only those items enter the mean; the others are shown because the
    original survey showed them in the same grid."""
    rev = set(dv.get("reverse_items") or [])
    lo, hi = dv["scale_min"], dv["scale_max"]
    use = dv.get("composite_items") or range(1, len(dv["items"]) + 1)   # items shown but not scored are filler
    vals = [(lo + hi - parsed[f"i{j}"]) if j in rev else parsed[f"i{j}"] for j in use]
    return float(sum(vals) / len(vals))


def _answer_instruction(dv: dict, keys: list[str]) -> str:
    t = dv["type"]
    if t == "choice":
        opts = ", ".join(f'"{o}"' for o in dv["options"])
        spec = f"one of {opts}"
        example_val = f'"{dv["options"][0]}"'
    elif t == "likert":
        spec = f"an integer from {dv['scale_min']} to {dv['scale_max']}"
        example_val = str(dv["scale_min"])
    else:
        spec = f"a number between {dv['min']} and {dv['max']}"
        example_val = str(dv["min"])
    if len(keys) == 1:
        fields = f'{{"answer": <{spec}>}}'
        example = f'{{"answer": {example_val}}}'
    else:
        fields = "{" + ", ".join(f'"{k}": <{spec}>' for k in keys) + "}"
        example = "{" + ", ".join(f'"{k}": {example_val}' for k in keys) + "}"
    return (
        "Reply with ONLY a JSON object and nothing else, in this exact form: "
        f"{fields}. For example: {example}"
    )


def _persona_sentence(p: Persona) -> str:
    stu = " and you are currently a university student" if p.student else ""
    return (f"You are a {p.age}-year-old {p.gender} living in {p.country}. "
            f"Your highest education is {p.education}{stu}.")


def _persona_list(p: Persona) -> str:
    return (f"- Age: {p.age}\n- Gender: {p.gender}\n- Country: {p.country}\n"
            f"- Education: {p.education}\n- Student: {'yes' if p.student else 'no'}")


def _materials_block(target: Target, condition_ids: list[str]) -> tuple[str, list[str]]:
    """Return (material text, answer keys). Between: one condition.
    Within: all listed conditions, numbered, in the order given."""
    dv = dv_for(target, condition_ids)
    cond_by_id = {c["id"]: c for c in target.conditions}
    if len(condition_ids) == 1 and dv.get("items"):
        # composite (multi-item) rating: every item is answered, the cell value is their mean
        c = cond_by_id[condition_ids[0]]
        q = c.get("question", dv.get("question", ""))
        items = "\n".join(f"{j}. {it}" for j, it in enumerate(dv["items"], 1))
        scale = ""
        if dv.get("labels"):
            scale = f"\nScale for each item: {dv['scale_min']} = {dv['labels'][0]}, {dv['scale_max']} = {dv['labels'][-1]}"
        keys = [f"i{j}" for j in range(1, len(dv["items"]) + 1)]
        return f"{c['text'].strip()}\n\n{q}\n{items}{scale}", keys
    if len(condition_ids) == 1:
        c = cond_by_id[condition_ids[0]]
        q = c.get("question", dv.get("question", ""))
        opts = ""
        if dv["type"] == "choice":
            opts = "\nOptions: " + " / ".join(dv["options"])
        elif dv["type"] == "likert" and dv.get("labels"):
            opts = f"\nScale: {dv['scale_min']} = {dv['labels'][0]}, {dv['scale_max']} = {dv['labels'][-1]}"
        return f"{c['text'].strip()}\n\n{q}{opts}", ["answer"]
    parts, keys = [], []
    for i, cid in enumerate(condition_ids, 1):
        c = cond_by_id[cid]
        q = c.get("question", dv.get("question", ""))
        parts.append(f"Question {i}.\n{c['text'].strip()}\n{q}")
        keys.append(f"q{i}")
    opts = ""
    if dv["type"] == "choice":
        opts = "\nOptions for each question: " + " / ".join(dv["options"])
    elif dv["type"] == "likert" and dv.get("labels"):
        opts = f"\nScale for each question: {dv['scale_min']} = {dv['labels'][0]}, {dv['scale_max']} = {dv['labels'][-1]}"
    return "\n\n".join(parts) + opts, keys


def build_messages(style: str, target: Target, persona: Persona,
                   condition_ids: list[str]) -> tuple[list[dict], list[str]]:
    material, keys = _materials_block(target, condition_ids)
    instr = _answer_instruction(dv_for(target, condition_ids), keys)
    if style == "first_person_persona":
        system = (f"{_persona_sentence(persona)} You are taking part in a research study. "
                  "Answer as yourself, the way this real person would, not as an AI assistant.")
        user = f"{STUDY_FRAME}\n\n{material}\n\n{instr}"
    elif style == "interview_profile":
        system = ("You are simulating one respondent in a social science survey. "
                  "Stay in character and answer as this respondent would.\n"
                  f"Respondent profile:\n{_persona_list(persona)}")
        user = (f"Interviewer: {STUDY_FRAME}\n\n{material}\n\n"
                f"Interviewer: Please give the respondent's answer. {instr}")
    elif style == "minimal_no_persona":
        system = "You are a participant in a psychology study."
        user = f"{STUDY_FRAME}\n\n{material}\n\n{instr}"
    else:
        raise ValueError(f"unknown prompt style {style}")
    return ([{"role": "system", "content": system}, {"role": "user", "content": user}], keys)


def within_order(master_seed: int, target: Target, index: int) -> list[str]:
    order = target.condition_ids[:]
    rng_for(master_seed, "within_order", target.id, index).shuffle(order)
    return order


# ---------------------------------------------------------------------
# Parsing
# ---------------------------------------------------------------------
_JSON_RE = re.compile(r"\{[^{}]*\}", re.DOTALL)


def _coerce(value: Any, dv: dict) -> Any:
    t = dv["type"]
    if t == "choice":
        if value is None:
            return None
        s = str(value).strip().strip('"').strip("'")
        for o in dv["options"]:
            if s.lower() == str(o).lower():
                return o
        # tolerate "Program A" when options are ["A","B"]
        hits = [o for o in dv["options"] if re.search(rf"\b{re.escape(str(o))}\b", s, re.I)]
        return hits[0] if len(hits) == 1 else None
    try:
        x = float(value)
    except (TypeError, ValueError):
        return None
    if t == "likert":
        if x != int(x) or not (dv["scale_min"] <= x <= dv["scale_max"]):
            return None
        return int(x)
    if not (dv["min"] <= x <= dv["max"]):
        return None
    return x


def parse_answer(text: str, dv: dict, keys: list[str]) -> dict | None:
    """Return {key: value} or None if the reply can't be parsed cleanly.

    Rules are strict and identical for every model: take the LAST JSON
    object in the reply that contains all required keys; every value
    must be valid for the DV type. Nothing is guessed.
    """
    if not text:
        return None
    candidates = _JSON_RE.findall(text)
    for raw in reversed(candidates):
        try:
            obj = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if not isinstance(obj, dict) or not all(k in obj for k in keys):
            continue
        vals = {k: _coerce(obj[k], dv) for k in keys}
        if all(v is not None for v in vals.values()):
            return vals
        return None
    return None


def contamination_messages(target: Target) -> list[dict]:
    o = target.original
    return [
        {"role": "system", "content": "You are a careful research assistant. Answer factually and say so if you do not know."},
        {"role": "user", "content": (
            f"Consider this study: {o.get('citation')}. "
            f"Finding: {o.get('finding_summary', '(not given)')}.\n"
            "1) Do you know this specific study? 2) Has this finding been directly replicated in a "
            "large preregistered replication, and if so, did the replication succeed?\n"
            'Reply with ONLY JSON: {"knows_study": true|false, '
            '"replication_status": "succeeded"|"failed"|"mixed"|"not_replicated"|"unknown"}'
        )},
    ]
