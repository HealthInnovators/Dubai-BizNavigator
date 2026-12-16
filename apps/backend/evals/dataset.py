"""Validated evaluation inputs, separate from observed workflow outputs."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, ValidationError, field_validator

from app.agents.contracts import StartupProfileInput
from app.tools.regulatory_tools import is_official_uae_url


class DatasetValidationError(ValueError):
    """Safe dataset schema/load failure without rejected payloads."""


class ExpectedOutput(BaseModel):
    pathway: Literal["Mainland_DET", "FreeZone"]
    authorities: list[str] = Field(min_length=1)
    required_activity_keywords: list[str] = Field(default_factory=list)
    required_compliance_checks: list[str] = Field(default_factory=list)


class OfficialSource(BaseModel):
    authority: str = Field(min_length=1)
    url: str
    regulation_title: str = Field(min_length=1)

    @field_validator("url")
    @classmethod
    def official_url(cls, value: str) -> str:
        if not is_official_uae_url(value):
            raise ValueError("Expected an allowlisted official source")
        return value


class EvaluationCase(BaseModel):
    id: str = Field(min_length=1)
    category: str = Field(min_length=1)
    input: StartupProfileInput
    expected: ExpectedOutput
    supporting_official_sources: list[OfficialSource] = Field(min_length=1)


def load_dataset(path: Path) -> list[dict[str, Any]]:
    """Reject empty/malformed datasets, invalid cases and duplicate identifiers."""
    failed = False
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(raw, list) or not raw:
            raise ValueError("Expected nonempty case list")
        cases = [EvaluationCase.model_validate(item) for item in raw]
        ids = [item.id for item in cases]
        if len(ids) != len(set(ids)) or any(not item.strip() for item in ids):
            raise ValueError("Expected unique nonempty identifiers")
    except (OSError, ValueError, ValidationError):
        failed = True
    if failed:
        raise DatasetValidationError(
            "Invalid evaluation dataset: check schema, sources and unique IDs"
        )
    return [item.model_dump(mode="json") for item in cases]
