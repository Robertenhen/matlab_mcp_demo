from __future__ import annotations

import re
from pathlib import Path

from .backend import FakeBackend, InspectionResult, ModelBackend, VerificationResult
from .domain import (
    AppState,
    ArtifactRecord,
    Capability,
    ChangeApplied,
    CheckRecord,
    ParameterChange,
    ParameterChangeStatus,
    Project,
    ProjectCreated,
    Promotion,
    PromotionKind,
    RevisionManifest,
    VerificationEvidence,
)
from .errors import (
    BackendError,
    BackendRejected,
    InvalidInput,
    InvalidTransition,
    NotFound,
    VerificationRequired,
)
from .storage import ArtifactStore, StateStore, canonical_digest, new_id, utcnow

_PARAMETER = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")


def _clean_text(name: str, value: str, maximum: int) -> str:
    if not isinstance(value, str):
        raise InvalidInput(f"{name} must be a string")
    cleaned = value.strip()
    if not cleaned or len(cleaned) > maximum:
        raise InvalidInput(f"{name} must contain 1 to {maximum} characters")
    if any(ord(character) < 32 for character in cleaned):
        raise InvalidInput(f"{name} cannot contain control characters")
    return cleaned


class ProductService:
    """Single owner of product state transitions."""

    def __init__(self, home: Path | str, backend: ModelBackend | None = None):
        self.home = Path(home).resolve()
        self.store = StateStore(self.home)
        self.artifacts = ArtifactStore(self.home)
        self.backend = backend or FakeBackend()

    async def create_project(
        self,
        source_directory: Path | str,
        model_file: str,
        name: str,
    ) -> ProjectCreated:
        project_name = _clean_text("name", name, 128)
        source = Path(source_directory).expanduser()
        if not source.is_dir():
            raise InvalidInput(f"Source directory does not exist: {source}")
        normalized_model = model_file.replace("\\", "/")
        files = self.artifacts.snapshot_directory(source, normalized_model)
        project_id = new_id("prj")
        created_at = utcnow()
        revision_id = "rev-" + canonical_digest(
            {
                "project_id": project_id,
                "parent_revision_id": None,
                "model_file": normalized_model,
                "files": [record.model_dump(mode="json") for record in files],
                "origin_operation_id": None,
            }
        )[:24]
        project = Project(
            project_id=project_id,
            name=project_name,
            current_revision_id=None,
            created_at=created_at,
        )
        revision = RevisionManifest(
            revision_id=revision_id,
            project_id=project_id,
            parent_revision_id=None,
            model_file=normalized_model,
            files=files,
            created_at=created_at,
        )

        def mutation(state: AppState) -> None:
            state.projects[project.project_id] = project
            state.revisions[revision.revision_id] = revision

        self.store.mutate(mutation)
        return ProjectCreated(project=project, revision=revision)

    async def inspect(self, revision_id: str) -> InspectionResult:
        state = self.store.load()
        revision = self._revision(state, revision_id)
        staging = self.artifacts.new_staging_directory(f"inspect-{revision_id}")
        try:
            workspace = self.artifacts.materialize(revision, staging)
            return await self.backend.inspect(workspace, revision.model_file)
        finally:
            self.artifacts.remove_tree(staging)

    async def propose_parameter_change(
        self,
        project_id: str,
        target: str,
        parameter: str,
        value: str,
        base_revision_id: str | None = None,
        operation_id: str | None = None,
    ) -> ParameterChange:
        target_text = _clean_text("target", target, 1024)
        parameter_text = _clean_text("parameter", parameter, 128)
        value_text = _clean_text("value", value, 512)
        if not _PARAMETER.fullmatch(parameter_text):
            raise InvalidInput("parameter must be a MATLAB identifier")
        now = utcnow()
        operation_id = operation_id or new_id("op")
        if not re.fullmatch(r"op-[0-9a-f]{24}", operation_id):
            raise InvalidInput("operation_id must be op- followed by 24 lowercase hex characters")
        proposed: ParameterChange | None = None

        def mutation(state: AppState) -> None:
            nonlocal proposed
            project = state.projects.get(project_id)
            if project is None:
                raise NotFound(f"Project not found: {project_id}")
            if operation_id in state.changes:
                raise InvalidInput(f"Operation already exists: {operation_id}")
            base_id = base_revision_id or project.current_revision_id
            if base_id is None:
                raise InvalidInput("Specify a base revision before the project has a verified baseline")
            revision = self._revision(state, base_id)
            if revision.project_id != project_id:
                raise InvalidInput("Base revision belongs to a different project")
            proposed = ParameterChange(
                operation_id=operation_id,
                project_id=project_id,
                base_revision_id=base_id,
                target=target_text,
                parameter=parameter_text,
                value=value_text,
                status=ParameterChangeStatus.AWAITING_APPROVAL,
                created_at=now,
                updated_at=now,
            )
            state.changes[operation_id] = proposed

        self.store.mutate(mutation)
        assert proposed is not None
        return proposed

    async def approve_change(self, operation_id: str) -> ParameterChange:
        approved: ParameterChange | None = None

        def mutation(state: AppState) -> None:
            nonlocal approved
            change = self._change(state, operation_id)
            if change.status == ParameterChangeStatus.AWAITING_APPROVAL:
                approved = change.model_copy(
                    update={
                        "status": ParameterChangeStatus.APPROVED,
                        "updated_at": utcnow(),
                    }
                )
                state.changes[operation_id] = approved
            elif change.status in {ParameterChangeStatus.APPROVED, ParameterChangeStatus.APPLIED}:
                approved = change
            else:
                raise InvalidTransition(f"Cannot approve a change in state {change.status}")

        self.store.mutate(mutation)
        assert approved is not None
        return approved

    async def apply_change(self, operation_id: str) -> ChangeApplied:
        with self.store.resource_lock(f"change:{operation_id}"):
            state = self.store.load()
            change = self._change(state, operation_id)
            if change.status == ParameterChangeStatus.APPLIED and change.revision_id:
                return ChangeApplied(change=change, revision=self._revision(state, change.revision_id))
            if change.status not in {ParameterChangeStatus.APPROVED, ParameterChangeStatus.FAILED}:
                raise InvalidTransition(
                    f"Change {operation_id} must be approved before apply; current state is {change.status}"
                )
            base = self._revision(state, change.base_revision_id)
            staging = self.artifacts.new_staging_directory(f"apply-{operation_id}")
            try:
                workspace = self.artifacts.materialize(base, staging)
                try:
                    result = await self.backend.apply_parameter(
                        workspace,
                        base.model_file,
                        change.target,
                        change.parameter,
                        change.value,
                    )
                except (BackendError, OSError, ValueError) as error:
                    failure = BackendRejected(str(error))
                    self._mark_change_failed(change.operation_id, failure)
                    raise failure from error
                files = self.artifacts.snapshot_directory(workspace, base.model_file)
                created_at = utcnow()
                revision_id = "rev-" + canonical_digest(
                    {
                        "project_id": change.project_id,
                        "parent_revision_id": base.revision_id,
                        "model_file": base.model_file,
                        "files": [record.model_dump(mode="json") for record in files],
                        "origin_operation_id": change.operation_id,
                    }
                )[:24]
                applied = change.model_copy(
                    update={
                        "status": ParameterChangeStatus.APPLIED,
                        "revision_id": revision_id,
                        "error": None,
                        "checks": result.checks,
                        "updated_at": created_at,
                    }
                )
                revision = RevisionManifest(
                    revision_id=revision_id,
                    project_id=change.project_id,
                    parent_revision_id=base.revision_id,
                    model_file=base.model_file,
                    files=files,
                    toolchain=result.environment,
                    created_at=created_at,
                    origin_operation_id=change.operation_id,
                )

                def mutation(current: AppState) -> None:
                    current.changes[operation_id] = applied
                    current.revisions.setdefault(revision_id, revision)

                self.store.mutate(mutation)
                return ChangeApplied(change=applied, revision=revision)
            finally:
                self.artifacts.remove_tree(staging)

    def _mark_change_failed(self, operation_id: str, error: Exception) -> None:
        def mutation(state: AppState) -> None:
            change = self._change(state, operation_id)
            state.changes[operation_id] = change.model_copy(
                update={
                    "status": ParameterChangeStatus.FAILED,
                    "error": str(error),
                    "updated_at": utcnow(),
                }
            )

        self.store.mutate(mutation)

    async def verify(self, revision_id: str, request_id: str) -> VerificationEvidence:
        key = _clean_text("request_id", request_id, 128)
        with self.store.resource_lock(f"verify:{key}"):
            state = self.store.load()
            existing_id = state.evidence_by_request.get(key)
            if existing_id:
                existing = state.evidence[existing_id]
                if existing.revision_id != revision_id:
                    raise InvalidInput("request_id was already used for a different revision")
                return existing
            revision = self._revision(state, revision_id)
            staging = self.artifacts.new_staging_directory(f"verify-{revision_id}")
            report_dir = self.artifacts.new_staging_directory(f"report-{revision_id}")
            started_at = utcnow()
            try:
                workspace = self.artifacts.materialize(revision, staging)
                try:
                    result = await self.backend.verify(workspace, revision.model_file, report_dir)
                except (BackendError, OSError, ValueError) as error:
                    result = VerificationResult(
                        passed=False,
                        checks=(CheckRecord(name="backend.verification", passed=False, detail=str(error)),),
                        outputs=(),
                        environment={"backend": type(self.backend).__name__},
                    )
                records: list[ArtifactRecord] = []
                for output in result.outputs:
                    digest = self.artifacts.put_bytes(output.content)
                    records.append(
                        ArtifactRecord(
                            role=output.role,
                            media_type=output.media_type,
                            sha256=digest,
                            size=len(output.content),
                        )
                    )
                evidence_id = "ev-" + canonical_digest({"request_id": key, "revision_id": revision_id})[:24]
                evidence = VerificationEvidence(
                    evidence_id=evidence_id,
                    request_id=key,
                    revision_id=revision_id,
                    passed=result.passed,
                    checks=result.checks,
                    outputs=tuple(records),
                    environment=result.environment,
                    started_at=started_at,
                    finished_at=utcnow(),
                )

                def mutation(current: AppState) -> None:
                    current.evidence[evidence_id] = evidence
                    current.evidence_by_request[key] = evidence_id

                self.store.mutate(mutation)
                return evidence
            finally:
                self.artifacts.remove_tree(staging)
                self.artifacts.remove_tree(report_dir)

    async def promote(self, revision_id: str) -> Promotion:
        state = self.store.load()
        revision = self._revision(state, revision_id)
        with self.store.resource_lock(f"project:{revision.project_id}"):
            state = self.store.load()
            project = self._project(state, revision.project_id)
            if project.current_revision_id == revision_id:
                existing = self._latest_promotion(state, project.project_id, revision_id)
                if existing is not None:
                    return existing
            self._require_verified(state, revision_id)
            promotion = Promotion(
                promotion_id=new_id("prom"),
                project_id=project.project_id,
                revision_id=revision_id,
                previous_revision_id=project.current_revision_id,
                kind=PromotionKind.PROMOTE,
                created_at=utcnow(),
            )

            def mutation(current: AppState) -> None:
                current_project = self._project(current, project.project_id)
                current_project.current_revision_id = revision_id
                current.promotions[promotion.promotion_id] = promotion

            self.store.mutate(mutation)
            return promotion

    async def rollback(self, project_id: str, to_revision_id: str) -> Promotion:
        with self.store.resource_lock(f"project:{project_id}"):
            state = self.store.load()
            project = self._project(state, project_id)
            target = self._revision(state, to_revision_id)
            if target.project_id != project_id:
                raise InvalidInput("Rollback target belongs to a different project")
            if project.current_revision_id == to_revision_id:
                existing = self._latest_promotion(state, project_id, to_revision_id, PromotionKind.ROLLBACK)
                if existing is not None:
                    return existing
            self._require_verified(state, to_revision_id)
            promotion = Promotion(
                promotion_id=new_id("prom"),
                project_id=project_id,
                revision_id=to_revision_id,
                previous_revision_id=project.current_revision_id,
                kind=PromotionKind.ROLLBACK,
                created_at=utcnow(),
            )

            def mutation(current: AppState) -> None:
                current_project = self._project(current, project_id)
                current_project.current_revision_id = to_revision_id
                current.promotions[promotion.promotion_id] = promotion

            self.store.mutate(mutation)
            return promotion

    async def list_capabilities(self) -> tuple[Capability, ...]:
        return await self.backend.list_capabilities()

    def get_state(self) -> AppState:
        return self.store.load()

    @staticmethod
    def _project(state: AppState, project_id: str) -> Project:
        project = state.projects.get(project_id)
        if project is None:
            raise NotFound(f"Project not found: {project_id}")
        return project

    @staticmethod
    def _revision(state: AppState, revision_id: str) -> RevisionManifest:
        revision = state.revisions.get(revision_id)
        if revision is None:
            raise NotFound(f"Revision not found: {revision_id}")
        return revision

    @staticmethod
    def _change(state: AppState, operation_id: str) -> ParameterChange:
        change = state.changes.get(operation_id)
        if change is None:
            raise NotFound(f"Change operation not found: {operation_id}")
        return change

    @staticmethod
    def _require_verified(state: AppState, revision_id: str) -> None:
        if not any(item.revision_id == revision_id and item.passed for item in state.evidence.values()):
            raise VerificationRequired(f"Revision {revision_id} has no passing verification evidence")

    @staticmethod
    def _latest_promotion(
        state: AppState,
        project_id: str,
        revision_id: str,
        kind: PromotionKind | None = None,
    ) -> Promotion | None:
        candidates = [
            promotion
            for promotion in state.promotions.values()
            if promotion.project_id == project_id
            and promotion.revision_id == revision_id
            and (kind is None or promotion.kind == kind)
        ]
        return max(candidates, key=lambda item: item.created_at, default=None)
