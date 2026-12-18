# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Target specifications: one YAML file per finding to forecast.

See targets/TEMPLATE.yaml for every field with comments.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .util import TARGETS_DIR, load_yaml

VALID_ARMS = {"live", "post_cutoff", "control"}
VALID_ROLES = {"target", "positive_control", "negative_control"}
VALID_DV = {"choice", "likert", "numeric"}
VALID_DESIGN = {"between", "within", "one_sample"}
# future-data guard: result fields may never sit next to the materials
FORBIDDEN_REPLICATION_KEYS = {"effect_d", "rep_effect_d", "p_value", "rep_p_value", "result", "outcome",
                              "replicated", "success", "se", "rep_se", "ci95"}


@dataclass
class Target:
    raw: dict
    path: Path

    # convenience accessors -------------------------------------------
    @property
    def id(self) -> str:
        return self.raw["id"]

    @property
    def arm(self) -> str:
        return self.raw["arm"]

    @property
    def role(self) -> str:
        return self.raw.get("role", "target")

    @property
    def design(self) -> dict:
        return self.raw["design"]

    @property
    def design_type(self) -> str:
        return self.design["type"]

    @property
    def conditions(self) -> list[dict]:
        return self.design["conditions"]

    @property
    def condition_ids(self) -> list[str]:
        return [c["id"] for c in self.conditions]

    @property
    def dv(self) -> dict:
        return self.design["dv"]

    @property
    def contrast(self) -> tuple[str, str]:
        a, b = self.design["hypothesis"]["contrast"]
        return a, b

    @property
    def reference(self) -> float:
        """one_sample designs: the fixed value the mean answer is tested against."""
        return float(self.design["hypothesis"]["reference"])

    @property
    def side_sign(self) -> float:
        """one_sample designs: +1 if the original claimed a mean above the reference, -1 if below."""
        return 1.0 if self.design["hypothesis"]["side"] == "above" else -1.0

    @property
    def population(self) -> dict:
        return self.raw.get("population", {})

    @property
    def original(self) -> dict:
        return self.raw.get("original", {})

    @property
    def replication(self) -> dict:
        return self.raw.get("replication", {})

    @property
    def planned_n_per_condition(self) -> int | None:
        n = self.replication.get("planned_n_per_condition")
        return int(n) if n else None

    @property
    def citation(self) -> str:
        return self.original.get("citation", self.id)


def _remap(old: list, new: list, value):
    """An option (or list of options) of `old`, mapped to the option at the same position in `new`."""
    if isinstance(value, list):
        return [_remap(old, new, v) for v in value]
    return new[old.index(value)]


def _disguised_target(self) -> "Target | None":
    """Copy of this target with the disguised materials (D13): `text_disguised`
    per condition, and optionally `question_disguised` (condition or dv),
    `options_disguised` (condition or dv) and `labels_disguised` (dv).
    Surface details change (names, places, products, wording); the
    manipulation, the number and order of answer options and the scale stay
    the same. A disguised option replaces the original at the same position,
    so the target option is carried over by position, never retyped."""
    import copy
    conds = self.raw["design"]["conditions"]
    if not all(c.get("text_disguised") for c in conds):
        return None
    raw = copy.deepcopy(self.raw)
    dv = raw["design"]["dv"]
    tobc = dict(dv.get("target_option_by_condition") or {})
    own = {c["id"]: c.get("options") for c in raw["design"]["conditions"]}
    if dv.get("options_disguised"):
        old, new = dv["options"], dv.pop("options_disguised")
        if dv.get("target_option") is not None:
            dv["target_option"] = _remap(old, new, dv["target_option"])
        for cid, o in list(tobc.items()):
            if not own.get(cid):                  # this condition answers with the dv options
                tobc[cid] = _remap(old, new, o)
        dv["options"] = list(new)
    for c in raw["design"]["conditions"]:
        c["text"] = c.pop("text_disguised")
        if c.get("question_disguised"):
            c["question"] = c.pop("question_disguised")
        if c.get("options_disguised"):
            old, new = c["options"], c.pop("options_disguised")
            if c["id"] in tobc:
                tobc[c["id"]] = _remap(old, new, tobc[c["id"]])
            c["options"] = list(new)
    if dv.get("labels_disguised"):
        dv["labels"] = list(dv.pop("labels_disguised"))
    if dv.get("question_disguised"):
        dv["question"] = dv.pop("question_disguised")
    if tobc:
        dv["target_option_by_condition"] = tobc
    raw["materials_version"] = "disguised"
    return Target(raw=raw, path=self.path)


Target.disguised = _disguised_target


def disguised_set(targets: list["Target"]) -> tuple[list["Target"], list[str]]:
    """Targets for the disguised secondary run. Controls without a disguise
    run as written (they anchor the known-answer gate); targets without one
    are skipped and listed."""
    out, missing = [], []
    for t in targets:
        d = t.disguised()
        if d is not None:
            out.append(d)
        elif t.role != "target":
            out.append(t)
        else:
            missing.append(t.id)
    return out, missing


DISGUISE_DIR_NAME = "disguises"
DISGUISE_STATUSES = {"DRAFT", "APPROVED"}


def _merge_disguise(raw: dict, ddir: Path) -> list[str]:
    """Merge targets/disguises/<id>.yaml (if any) into the target: the disguised
    materials live beside the spec, so the verified original stays untouched.
    Returns errors."""
    f = ddir / f"{raw.get('id')}.yaml"
    if not f.exists():
        return []
    d = load_yaml(f) or {}
    e = []
    if d.get("target_id") != raw.get("id"):
        return [f"{f.name}: target_id {d.get('target_id')!r} does not match the file name"]
    if d.get("status") not in DISGUISE_STATUSES:
        e.append(f"{f.name}: status must be one of {sorted(DISGUISE_STATUSES)}")
    if d.get("status") == "APPROVED" and not (d.get("approved_by") and d.get("approved_on")):
        e.append(f"{f.name}: APPROVED needs approved_by and approved_on")
    conds = raw.get("design", {}).get("conditions", [])
    dc = d.get("conditions") or {}
    unknown = set(dc) - {c.get("id") for c in conds}
    if unknown:
        e.append(f"{f.name}: unknown condition id(s) {sorted(unknown)}")
    for c in conds:
        if any(k.endswith("_disguised") for k in c):
            e.append(f"{f.name}: condition {c.get('id')} is disguised both inline and in the disguise file")
        x = dc.get(c.get("id")) or {}
        if not x.get("text"):
            e.append(f"{f.name}: condition {c.get('id')} has no disguised text (a disguise must cover every condition)")
            continue
        c["text_disguised"] = x["text"]
        for k in ("question", "options"):
            if x.get(k) is not None:
                c[f"{k}_disguised"] = x[k]
    dv = raw.get("design", {}).get("dv", {})
    for k in ("question", "options", "labels"):
        if (d.get("dv") or {}).get(k) is not None:
            dv[f"{k}_disguised"] = d["dv"][k]
    raw["disguise"] = {k: d.get(k) for k in ("status", "drafted_by", "approved_by", "approved_on", "avoid", "notes")}
    raw["disguise"]["file"] = f"targets/{DISGUISE_DIR_NAME}/{f.name}"
    return e


def _check_disguise_fields(t: dict, p: str) -> list[str]:
    """Disguised options and labels must keep the number (and order) of the originals."""
    e = []
    d = t.get("design", {})
    dv = d.get("dv", {})
    conds = d.get("conditions", [])
    n_dis = sum(1 for c in conds if c.get("text_disguised"))
    if 0 < n_dis < len(conds):
        e.append(f"{p}: only {n_dis} of {len(conds)} conditions have disguised text")
    for c in conds:
        if c.get("options_disguised") is not None:
            if not c.get("options") or len(c["options_disguised"]) != len(c["options"]):
                e.append(f"{p}: condition {c.get('id')} options_disguised must match its options one to one")
            elif len(set(map(str, c["options_disguised"]))) != len(c["options_disguised"]):
                e.append(f"{p}: condition {c.get('id')} options_disguised has duplicates")
    if dv.get("options_disguised") is not None:
        if not dv.get("options") or len(dv["options_disguised"]) != len(dv["options"]):
            e.append(f"{p}: dv.options_disguised must match dv.options one to one")
        elif len(set(map(str, dv["options_disguised"]))) != len(dv["options_disguised"]):
            e.append(f"{p}: dv.options_disguised has duplicates")
    if dv.get("labels_disguised") is not None:
        if not dv.get("labels") or len(dv["labels_disguised"]) != len(dv["labels"]):
            e.append(f"{p}: dv.labels_disguised must match dv.labels one to one")
    if any(k in c for c in conds for k in ("options_disguised", "question_disguised")) or \
            any(k in dv for k in ("options_disguised", "labels_disguised", "question_disguised")):
        if n_dis == 0:
            e.append(f"{p}: disguised options, labels or questions without disguised condition texts")
    return e


def _check(t: dict, path: Path) -> list[str]:
    e: list[str] = []
    p = path.name
    for k in ["id", "arm", "design", "original", "replication", "population"]:
        if k not in t:
            e.append(f"{p}: missing '{k}'")
    if e:
        return e
    if t["arm"] not in VALID_ARMS:
        e.append(f"{p}: arm must be one of {sorted(VALID_ARMS)}")
    if t.get("role", "target") not in VALID_ROLES:
        e.append(f"{p}: role must be one of {sorted(VALID_ROLES)}")
    d = t["design"]
    if d.get("type") not in VALID_DESIGN:
        e.append(f"{p}: design.type must be between|within|one_sample")
    conds = d.get("conditions", [])
    one_sample = d.get("type") == "one_sample"
    if one_sample and len(conds) != 1:
        e.append(f"{p}: one_sample designs need exactly 1 condition")
    if not one_sample and len(conds) < 2:
        e.append(f"{p}: need at least 2 conditions")
    cids = [c.get("id") for c in conds]
    if len(set(cids)) != len(cids):
        e.append(f"{p}: duplicate condition ids")
    for c in conds:
        if not c.get("text"):
            e.append(f"{p}: condition {c.get('id')} has no text")
    dv = d.get("dv", {})
    if dv.get("type") not in VALID_DV:
        e.append(f"{p}: dv.type must be one of {sorted(VALID_DV)}")
    if dv.get("type") == "choice":
        if not dv.get("options") or dv.get("target_option") not in dv.get("options", []):
            e.append(f"{p}: choice DV needs options and a target_option inside them")
        copts = {c.get("id"): c.get("options") for c in conds if c.get("options")}
        for c, o in (dv.get("target_option_by_condition") or {}).items():
            if c not in cids:
                e.append(f"{p}: target_option_by_condition names unknown condition {c!r}")
            allowed = copts.get(c) or dv.get("options", [])
            if any(x not in allowed for x in (o if isinstance(o, list) else [o])):
                e.append(f"{p}: target_option_by_condition[{c}] = {o!r} is not one of the options")
    for c in conds:
        if c.get("options") is None:
            continue
        co = c.get("options")
        if d.get("type") == "within" or dv.get("type") != "choice":
            e.append(f"{p}: condition {c.get('id')} options are allowed only for between or one_sample choice DVs")
        elif not isinstance(co, list) or len(co) != len(dv.get("options", [])):
            e.append(f"{p}: condition {c.get('id')} options must be a list as long as dv.options")
        else:
            tgt = (dv.get("target_option_by_condition") or {}).get(c.get("id"), dv.get("target_option"))
            if any(x not in co for x in (tgt if isinstance(tgt, list) else [tgt])):
                e.append(f"{p}: condition {c.get('id')} options do not contain its target option {tgt!r}")
    e.extend(_check_disguise_fields(t, p))
    if dv.get("type") == "likert":
        if "scale_min" not in dv or "scale_max" not in dv:
            e.append(f"{p}: likert DV needs scale_min and scale_max")
    if dv.get("items") is not None:
        its = dv.get("items")
        if dv.get("type") != "likert":
            e.append(f"{p}: dv.items (composite rating) needs a likert DV")
        if d.get("type") == "within":
            e.append(f"{p}: dv.items (composite rating) is supported for between and one_sample designs only")
        if not isinstance(its, list) or len(its) < 2 or not all(isinstance(x, str) and x.strip() for x in its):
            e.append(f"{p}: dv.items must list at least 2 item texts")
        elif any(not isinstance(j, int) or not 1 <= j <= len(its)
                 for j in (dv.get("reverse_items") or []) + (dv.get("composite_items") or [])):
            e.append(f"{p}: dv.reverse_items and dv.composite_items must be 1-based item numbers")
    if dv.get("type") == "numeric":
        if "min" not in dv or "max" not in dv:
            e.append(f"{p}: numeric DV needs min and max (plausible range)")
    hyp = d.get("hypothesis", {})
    con = hyp.get("contrast", [])
    if one_sample:
        if not isinstance(hyp.get("reference"), (int, float)) or isinstance(hyp.get("reference"), bool):
            e.append(f"{p}: one_sample designs need a numeric hypothesis.reference (e.g. the scale midpoint)")
        if hyp.get("side") not in ("above", "below"):
            e.append(f"{p}: one_sample designs need hypothesis.side: above | below")
        ref = hyp.get("reference")
        if dv.get("type") == "choice" and isinstance(ref, (int, float)) and not 0 < ref < 1:
            e.append(f"{p}: one_sample designs with a choice DV need a reference proportion strictly between 0 and 1")
    elif len(con) != 2 or any(c not in cids for c in con):
        e.append(f"{p}: hypothesis.contrast must name two condition ids")
    o = t["original"]
    for k in ["citation", "effect_d", "n_total", "p_value"]:
        if o.get(k) is None and t.get("role", "target") == "target":
            e.append(f"{p}: original.{k} is required for targets")
    r = t["replication"]
    leaked = sorted(set(r) & FORBIDDEN_REPLICATION_KEYS)
    if leaked:
        e.append(f"{p}: replication results must never be in a target spec (found {leaked}); "
                 "outcomes go only in outcomes/outcomes.csv after the freeze")
    if t.get("role", "target") == "target" and not r.get("planned_n_per_condition"):
        e.append(f"{p}: replication.planned_n_per_condition is required")
    if t["arm"] == "post_cutoff" and not r.get("first_public_date"):
        e.append(f"{p}: post_cutoff targets need replication.first_public_date")
    if t["arm"] == "live" and r.get("status") not in (None, "live", "data_collection", "stage1_ipa", "analysis"):
        e.append(f"{p}: live targets must not be reported (status={r.get('status')})")
    return e


def load_targets(dirs: list[Path] | None = None, include_controls: bool = True,
                 ids: list[str] | None = None) -> list[Target]:
    dirs = dirs or [TARGETS_DIR / "specs", TARGETS_DIR / "controls"]
    out: list[Target] = []
    errors: list[str] = []
    for d in dirs:
        if not d.exists():
            continue
        for path in sorted(d.glob("*.yaml")):
            raw = load_yaml(path)
            if raw is None:
                continue
            errors.extend(_merge_disguise(raw, TARGETS_DIR / DISGUISE_DIR_NAME))
            errors.extend(_check(raw, path))
            out.append(Target(raw=raw, path=path))
    if errors:
        raise ValueError("Target spec errors:\n  - " + "\n  - ".join(errors))
    seen: set[str] = set()
    for t in out:
        if t.id in seen:
            raise ValueError(f"duplicate target id: {t.id}")
        seen.add(t.id)
    if not include_controls:
        out = [t for t in out if t.role == "target"]
    if ids:
        out = [t for t in out if t.id in ids]
    return out


def model_may_forecast(t: Target, training_cutoff: str) -> bool:
    """Per-model date rule (D27). A model's forecast of a post-cutoff target is
    used only if the replication's results first became public after that
    model's own training cutoff (both ISO dates, so text order is date order).
    Live targets and controls carry no such restriction: live results are
    not public yet, and controls are known-answer checks by design."""
    if t.arm != "post_cutoff":
        return True
    return str(t.replication.get("first_public_date")) > str(training_cutoff)


def eligible_models(t: Target, models) -> list[str]:
    """Ids of the given models (ModelSpec-like: .id, .training_cutoff) that may forecast `t`."""
    return [m.id for m in models if model_may_forecast(t, m.training_cutoff)]


def eligibility_report(targets: list[Target], latest_cutoff: str, models=None) -> list[dict[str, Any]]:
    """Mechanical eligibility checks (pre-registered rules).

    `eligible` is the set-level rule: results first public after the latest
    training cutoff in the set, so every model in the set may forecast the
    target. With `models`, each row also lists which models may forecast it
    under the per-model rule (D27): `use` is "all", "some" or "none"."""
    rows = []
    for t in targets:
        ok, why = True, []
        if t.arm == "post_cutoff":
            fp = str(t.replication.get("first_public_date"))
            if fp <= latest_cutoff:
                ok = False
                why.append(f"replication public {fp} not after latest model cutoff {latest_cutoff}")
        row = {"target_id": t.id, "arm": t.arm, "role": t.role, "eligible": ok,
               "reason": "; ".join(why)}
        if models is not None:
            ms = list(models)
            el = eligible_models(t, ms)
            row.update({"eligible_models": el, "n_models_eligible": len(el), "n_models_in_set": len(ms),
                        "use": "all" if len(el) == len(ms) else ("some" if el else "none")})
        rows.append(row)
    return rows
