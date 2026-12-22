# The Replication Oracle — KP26 Research Lab
# Author: KEYUR SHAILESHKUMAR PATEL, KP26 Research Lab (independent)
# ORCID: https://orcid.org/0009-0008-5261-043X
# Affiliations: (1) MSc Artificial Intelligence student, Department of Computer Science,
#               Brunel University London, UK; (2) Independent researcher
# Note: Conducted independently; not an official Brunel University London project.
# License: AGPL-3.0-only, or commercial licence (see COMMERCIAL.md). Docs and outputs: CC BY 4.0.
"""Load and validate the study and model configuration."""

from __future__ import annotations

import re

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from .util import CONFIG_DIR, load_yaml


ALL_PASSES = ("main", "t07", "disg")


@dataclass
class ModelSpec:
    id: str
    family: str
    model_name: str
    backend: str
    base_url: str | None
    api_key_env: str | None
    revision: str
    training_cutoff: str
    hf_repo: str | None = None
    enabled: bool = True
    model_set: str = "primary"     # primary | robustness (two registered model sets, decided 2026-12-14)
    extra: dict = field(default_factory=dict)

    @property
    def is_mock(self) -> bool:
        return self.backend == "mock"

    @property
    def is_pinned(self) -> bool:
        if self.needs_local_digest:
            return bool(re.fullmatch(r"sha256:[0-9a-f]{12,64}", self.revision or ""))
        return bool(self.revision) and self.revision.upper() != "UNPINNED"

    @property
    def needs_local_digest(self) -> bool:
        return bool(self.extra.get("local_digest_required"))

    @property
    def passes(self) -> list[str]:
        """Which passes the model answers: main, t07 (temperature 0.7) and disg (disguised texts). The primary models
        answer all three; the robustness models answer the main questions once (Amendment 1)."""
        return list(self.extra.get("passes", ALL_PASSES))


@dataclass
class StudyConfig:
    raw: dict
    models: list[ModelSpec]
    path_study: Path
    path_models: Path
    model_set: str = "primary"

    @property
    def master_seed(self) -> int:
        return int(self.raw["master_seed"])

    @property
    def prompt_styles(self) -> list[str]:
        return list(self.raw["prompt_styles"])

    @property
    def gen(self) -> dict:
        return self.raw["generation"]

    @property
    def sample(self) -> dict:
        return self.raw["sample"]

    @property
    def prediction(self) -> dict:
        return self.raw["prediction"]

    @property
    def quality(self) -> dict:
        return self.raw["quality_rules"]

    @property
    def scoring(self) -> dict:
        return self.raw["scoring"]

    @property
    def criterion(self) -> dict:
        return self.raw["replication_criterion"]

    @property
    def baselines(self) -> dict:
        return self.raw.get("baselines", {})

    def enabled_models(self) -> list[ModelSpec]:
        return [m for m in self.models if m.enabled]

    def latest_cutoff(self) -> str:
        cut = [m.training_cutoff for m in self.enabled_models() if not m.is_mock]
        return max(cut) if cut else "1900-01-01"


def load_config(study_path: Path | None = None, models_path: Path | None = None,
                only_models: list[str] | None = None, model_set: str = "primary") -> StudyConfig:
    """`model_set` picks which registered set of models is active: "primary",
    "robustness" or "all" (readiness checks). `only_models` overrides both
    `enabled` and the set."""
    if model_set not in MODEL_SETS | {"all"}:
        raise ValueError(f"model_set must be one of {sorted(MODEL_SETS | {'all'})}")
    study_path = study_path or CONFIG_DIR / "study.yaml"
    models_path = models_path or CONFIG_DIR / "models.yaml"
    raw = load_yaml(study_path)
    mraw = load_yaml(models_path)
    defaults = mraw.get("defaults", {})
    providers = mraw.get("providers", {})
    models = []
    for m in mraw["models"]:
        prov = providers.get(m.get("provider"), {}) if m.get("provider") else {}
        if m.get("provider") and not prov:
            raise ValueError(f"model {m['id']}: unknown provider {m['provider']}")
        merged = {**defaults, **prov, **m}
        mset = str(merged.get("set", "primary"))
        if mset not in MODEL_SETS:
            raise ValueError(f"model {merged['id']}: set must be one of {sorted(MODEL_SETS)}")
        enabled = bool(merged.get("enabled", True)) and model_set in ("all", mset)
        if only_models is not None:
            enabled = merged["id"] in only_models
        models.append(ModelSpec(
            id=merged["id"],
            family=merged.get("family", ""),
            model_name=merged["model_name"],
            backend=merged.get("backend", "openai_compatible"),
            base_url=merged.get("base_url"),
            api_key_env=merged.get("api_key_env"),
            revision=str(merged.get("revision", "UNPINNED")),
            training_cutoff=str(merged.get("training_cutoff", "1900-01-01")),
            hf_repo=merged.get("hf_repo"),
            enabled=enabled,
            model_set=mset,
            extra={k: v for k, v in merged.items() if k not in {
                "id", "family", "model_name", "backend", "base_url", "api_key_env",
                "revision", "training_cutoff", "hf_repo", "enabled", "set"}},
        ))
    cfg = StudyConfig(raw=raw, models=models, path_study=study_path, path_models=models_path)
    cfg.model_set = model_set
    validate_config(cfg)
    return cfg


MODEL_SETS = {"primary", "robustness"}

REQUIRED_KEYS = ["study", "arms", "master_seed", "sample", "generation", "prompt_styles",
                 "replication_criterion", "prediction", "quality_rules", "scoring"]

KNOWN_STYLES = {"first_person_persona", "interview_profile", "minimal_no_persona"}
KNOWN_CRITERIA = {"direction_and_p05", "small_telescopes_d33", "original_in_rep_pi95"}


def validate_config(cfg: StudyConfig) -> None:
    errs: list[str] = []
    for k in REQUIRED_KEYS:
        if k not in cfg.raw:
            errs.append(f"study.yaml missing key: {k}")
    for s in cfg.raw.get("prompt_styles", []):
        if s not in KNOWN_STYLES:
            errs.append(f"unknown prompt style: {s}")
    crit = cfg.raw.get("replication_criterion", {})
    for c in [crit.get("primary")] + list(crit.get("secondary", [])):
        if c not in KNOWN_CRITERIA:
            errs.append(f"unknown replication criterion: {c}")
    ids = [m.id for m in cfg.models]
    if len(ids) != len(set(ids)):
        errs.append("duplicate model ids in models.yaml")
    if errs:
        raise ValueError("Config errors:\n  - " + "\n  - ".join(errs))


def config_summary(cfg: StudyConfig) -> dict[str, Any]:
    return {
        "study_id": cfg.raw["study"]["id"],
        "master_seed": cfg.master_seed,
        "prompt_styles": cfg.prompt_styles,
        "models": [{"id": m.id, "model_name": m.model_name, "backend": m.backend,
                    "provider": m.extra.get("provider"), "host_name": m.extra.get("host_name"), "base_url": m.base_url,
                    "revision": m.revision, "training_cutoff": m.training_cutoff}
                   for m in cfg.enabled_models()],
        "model_set": cfg.model_set,
        "latest_cutoff": cfg.latest_cutoff(),
    }
