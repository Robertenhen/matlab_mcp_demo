from __future__ import annotations

from datetime import datetime
from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class DomainModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class FileRecord(DomainModel):
    relative_path: str
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    size: int = Field(ge=0)


class RevisionManifest(DomainModel):
    revision_id: str
    project_id: str
    parent_revision_id: str | None
    model_file: str
    files: tuple[FileRecord, ...]
    toolchain: dict[str, str] = Field(default_factory=dict)
    created_at: datetime
    origin_operation_id: str | None = None


class ParameterChangeStatus(StrEnum):
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    APPLIED = "applied"
    FAILED = "failed"


class CheckRecord(DomainModel):
    name: str
    passed: bool
    detail: str = ""


class ParameterChange(DomainModel):
    operation_id: str
    project_id: str
    base_revision_id: str
    target: str
    parameter: str
    value: str
    status: ParameterChangeStatus
    revision_id: str | None = None
    error: str | None = None
    checks: tuple[CheckRecord, ...] = ()
    created_at: datetime
    updated_at: datetime


class ArtifactRecord(DomainModel):
    role: str
    media_type: str
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    size: int = Field(ge=0)


class VerificationEvidence(DomainModel):
    evidence_id: str
    request_id: str
    revision_id: str
    passed: bool
    checks: tuple[CheckRecord, ...]
    outputs: tuple[ArtifactRecord, ...]
    environment: dict[str, str] = Field(default_factory=dict)
    started_at: datetime
    finished_at: datetime


class PromotionKind(StrEnum):
    PROMOTE = "promote"
    ROLLBACK = "rollback"


class Promotion(DomainModel):
    promotion_id: str
    project_id: str
    revision_id: str
    previous_revision_id: str | None
    kind: PromotionKind
    created_at: datetime


class Project(DomainModel):
    project_id: str
    name: str
    current_revision_id: str | None
    created_at: datetime


class AppState(DomainModel):
    schema_version: Literal[1] = 1
    projects: dict[str, Project] = Field(default_factory=dict)
    revisions: dict[str, RevisionManifest] = Field(default_factory=dict)
    changes: dict[str, ParameterChange] = Field(default_factory=dict)
    evidence: dict[str, VerificationEvidence] = Field(default_factory=dict)
    evidence_by_request: dict[str, str] = Field(default_factory=dict)
    promotions: dict[str, Promotion] = Field(default_factory=dict)


class Capability(DomainModel):
    name: str
    description: str = ""
    input_schema: dict[str, object] = Field(default_factory=dict)


class Inspection(DomainModel):
    revision_id: str
    backend: str
    summary: str
    data: dict[str, object] = Field(default_factory=dict)


class ProjectCreated(DomainModel):
    project: Project
    revision: RevisionManifest


class ChangeApplied(DomainModel):
    change: ParameterChange
    revision: RevisionManifest
