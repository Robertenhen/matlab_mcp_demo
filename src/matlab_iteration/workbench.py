from __future__ import annotations

import hashlib
import sqlite3
from collections.abc import Callable
from datetime import datetime
from enum import StrEnum
from pathlib import Path
from typing import Literal

from pydantic import BaseModel, ConfigDict

from .domain import (
    AppState,
    ChangeApplied,
    Inspection,
    ParameterChange,
    ParameterChangeStatus,
    ProjectCreated,
    Promotion,
)
from .errors import InvalidInput, InvalidTransition, NotFound
from .service import ProductService, _clean_text
from .storage import utcnow


class WorkbenchMeta(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    product_name: str = "MATLAB Model Iteration"
    product_version: str = "0.1.0"
    backend_mode: Literal["fake", "matlab"]
    backend_label: str


class VerificationJobStatus(StrEnum):
    QUEUED = "queued"
    RUNNING = "running"
    PASSED = "passed"
    FAILED = "failed"
    INTERRUPTED = "interrupted"


class VerificationJob(BaseModel):
    model_config = ConfigDict(extra="forbid")

    job_id: str
    request_id: str
    revision_id: str
    status: VerificationJobStatus
    evidence_id: str | None = None
    error: str | None = None
    created_at: datetime
    updated_at: datetime


class WorkbenchSnapshot(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    state: AppState
    jobs: tuple[VerificationJob, ...]
    meta: WorkbenchMeta


class _JobStore:
    def __init__(self, home: Path):
        self.home = home.resolve()
        self.database = self.home / "workbench.sqlite3"
        with self._connect() as connection:
            connection.execute(
                "CREATE TABLE IF NOT EXISTS verification_jobs "
                "(job_id TEXT PRIMARY KEY, payload TEXT NOT NULL)"
            )

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.database, timeout=30)

    @staticmethod
    def _decode(row: tuple[str] | None) -> VerificationJob | None:
        if row is None:
            return None
        return VerificationJob.model_validate_json(row[0])

    def all(self) -> tuple[VerificationJob, ...]:
        with self._connect() as connection:
            rows = connection.execute("SELECT payload FROM verification_jobs").fetchall()
        jobs = [VerificationJob.model_validate_json(row[0]) for row in rows]
        return tuple(sorted(jobs, key=lambda item: item.created_at, reverse=True))

    def get(self, job_id: str) -> VerificationJob:
        with self._connect() as connection:
            job = self._decode(
                connection.execute(
                    "SELECT payload FROM verification_jobs WHERE job_id = ?",
                    (job_id,),
                ).fetchone()
            )
        if job is None:
            raise NotFound(f"Verification job not found: {job_id}")
        return job

    def create_or_get(self, job: VerificationJob) -> tuple[VerificationJob, bool]:
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            existing = self._decode(
                connection.execute(
                    "SELECT payload FROM verification_jobs WHERE job_id = ?",
                    (job.job_id,),
                ).fetchone()
            )
            if existing is not None:
                connection.commit()
                return existing, False
            connection.execute(
                "INSERT INTO verification_jobs(job_id, payload) VALUES (?, ?)",
                (job.job_id, job.model_dump_json()),
            )
            connection.commit()
            return job, True
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def update(
        self,
        job_id: str,
        mutation: Callable[[VerificationJob], VerificationJob],
    ) -> VerificationJob:
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            job = self._decode(
                connection.execute(
                    "SELECT payload FROM verification_jobs WHERE job_id = ?",
                    (job_id,),
                ).fetchone()
            )
            if job is None:
                raise NotFound(f"Verification job not found: {job_id}")
            updated = mutation(job)
            connection.execute(
                "UPDATE verification_jobs SET payload = ? WHERE job_id = ?",
                (updated.model_dump_json(), job_id),
            )
            connection.commit()
            return updated
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def claim_queued(self, job_id: str) -> tuple[VerificationJob, bool]:
        connection = self._connect()
        try:
            connection.execute("BEGIN IMMEDIATE")
            job = self._decode(
                connection.execute(
                    "SELECT payload FROM verification_jobs WHERE job_id = ?",
                    (job_id,),
                ).fetchone()
            )
            if job is None:
                raise NotFound(f"Verification job not found: {job_id}")
            if job.status is not VerificationJobStatus.QUEUED:
                connection.commit()
                return job, False
            claimed = job.model_copy(
                update={"status": VerificationJobStatus.RUNNING, "updated_at": utcnow()}
            )
            connection.execute(
                "UPDATE verification_jobs SET payload = ? WHERE job_id = ?",
                (claimed.model_dump_json(), job_id),
            )
            connection.commit()
            return claimed, True
        except Exception:
            connection.rollback()
            raise
        finally:
            connection.close()

    def recover_interrupted(self) -> int:
        count = 0
        for job in self.all():
            if job.status not in {VerificationJobStatus.QUEUED, VerificationJobStatus.RUNNING}:
                continue

            def interrupt(current: VerificationJob) -> VerificationJob:
                if current.status not in {
                    VerificationJobStatus.QUEUED,
                    VerificationJobStatus.RUNNING,
                }:
                    return current
                return current.model_copy(
                    update={
                        "status": VerificationJobStatus.INTERRUPTED,
                        "error": "The workbench stopped before this verification completed.",
                        "updated_at": utcnow(),
                    }
                )

            updated = self.update(job.job_id, interrupt)
            if updated.status is VerificationJobStatus.INTERRUPTED:
                count += 1
        return count


class WorkbenchService:
    """Application service for the local human workbench."""

    def __init__(
        self,
        product: ProductService,
        backend_mode: Literal["fake", "matlab"],
    ):
        self.product = product
        self.backend_mode = backend_mode
        self.jobs = _JobStore(product.home)
        self.jobs.recover_interrupted()

    def meta(self) -> WorkbenchMeta:
        label = "演示后端" if self.backend_mode == "fake" else "真实 MATLAB 后端"
        return WorkbenchMeta(backend_mode=self.backend_mode, backend_label=label)

    def snapshot(self) -> WorkbenchSnapshot:
        return WorkbenchSnapshot(
            state=self.product.get_state(),
            jobs=self.jobs.all(),
            meta=self.meta(),
        )

    async def create_project(
        self,
        source_directory: Path | str,
        model_file: str,
        name: str,
    ) -> ProjectCreated:
        return await self.product.create_project(source_directory, model_file, name)

    async def create_demo_project(self) -> ProjectCreated:
        if self.backend_mode != "fake":
            raise InvalidInput("Demo projects are available only with the fake backend")
        source = self.product.home / "demo-source"
        source.mkdir(parents=True, exist_ok=True)
        (source / "mini.slx").write_text(
            "model=mini\nmini/Gain.Gain=2\nverification=ok\n",
            encoding="utf-8",
        )
        return await self.product.create_project(source, "mini.slx", "增益控制示例")

    async def inspect(self, revision_id: str) -> Inspection:
        result = await self.product.inspect(revision_id)
        return Inspection(
            revision_id=revision_id,
            backend=result.backend,
            summary=result.summary,
            data=result.data,
        )

    async def commit_parameter_change(
        self,
        *,
        request_id: str,
        project_id: str,
        base_revision_id: str,
        target: str,
        parameter: str,
        value: str,
    ) -> ChangeApplied:
        key = _clean_text("request_id", request_id, 128)
        normalized_target = _clean_text("target", target, 1024)
        normalized_parameter = _clean_text("parameter", parameter, 128)
        normalized_value = _clean_text("value", value, 512)
        operation_id = "op-" + hashlib.sha256(f"workbench-change:{key}".encode()).hexdigest()[:24]
        with self.product.store.resource_lock(f"workbench-change:{operation_id}"):
            state = self.product.get_state()
            change = state.changes.get(operation_id)
            if change is not None:
                expected = (
                    project_id,
                    base_revision_id,
                    normalized_target,
                    normalized_parameter,
                    normalized_value,
                )
                actual = (
                    change.project_id,
                    change.base_revision_id,
                    change.target,
                    change.parameter,
                    change.value,
                )
                if actual != expected:
                    raise InvalidInput("request_id was already used for a different change")
            else:
                change = await self.product.propose_parameter_change(
                    project_id,
                    normalized_target,
                    normalized_parameter,
                    normalized_value,
                    base_revision_id,
                    operation_id=operation_id,
                )
            change = await self._finish_direct_change(change)
            applied = await self.product.apply_change(change.operation_id)
            return applied

    async def _finish_direct_change(self, change: ParameterChange) -> ParameterChange:
        if change.status is ParameterChangeStatus.AWAITING_APPROVAL:
            return await self.product.approve_change(change.operation_id)
        if change.status in {
            ParameterChangeStatus.APPROVED,
            ParameterChangeStatus.APPLIED,
            ParameterChangeStatus.FAILED,
        }:
            return change
        raise InvalidTransition(f"Unsupported workbench change state: {change.status}")

    async def start_verification(self, revision_id: str, request_id: str) -> VerificationJob:
        key = _clean_text("request_id", request_id, 128)
        revision = self.product.get_state().revisions.get(revision_id)
        if revision is None:
            raise NotFound(f"Revision not found: {revision_id}")
        now = utcnow()
        job = VerificationJob(
            job_id="job-" + hashlib.sha256(f"workbench-job:{key}".encode()).hexdigest()[:24],
            request_id=key,
            revision_id=revision_id,
            status=VerificationJobStatus.QUEUED,
            created_at=now,
            updated_at=now,
        )
        saved, _ = self.jobs.create_or_get(job)
        if saved.revision_id != revision_id:
            raise InvalidInput("request_id was already used for a different revision")
        return saved

    async def run_verification_job(self, job_id: str) -> VerificationJob:
        claimed, owns_run = self.jobs.claim_queued(job_id)
        if not owns_run:
            return claimed
        try:
            evidence = await self.product.verify(claimed.revision_id, claimed.request_id)
        except Exception as error:  # noqa: BLE001 - a worker failure must close the durable job
            message = str(error)
            return self.jobs.update(
                job_id,
                lambda current: current.model_copy(
                    update={
                        "status": VerificationJobStatus.FAILED,
                        "error": message,
                        "updated_at": utcnow(),
                    }
                ),
            )
        status = VerificationJobStatus.PASSED if evidence.passed else VerificationJobStatus.FAILED
        return self.jobs.update(
            job_id,
            lambda current: current.model_copy(
                update={
                    "status": status,
                    "evidence_id": evidence.evidence_id,
                    "error": None if evidence.passed else "MATLAB verification did not pass.",
                    "updated_at": utcnow(),
                }
            ),
        )

    def retry_verification(self, job_id: str) -> VerificationJob:
        return self.jobs.update(job_id, self._retry_job)

    @staticmethod
    def _retry_job(job: VerificationJob) -> VerificationJob:
        retryable = job.status is VerificationJobStatus.INTERRUPTED or (
            job.status is VerificationJobStatus.FAILED and job.evidence_id is None
        )
        if job.status is VerificationJobStatus.QUEUED:
            return job
        if not retryable:
            raise InvalidTransition("Only interrupted jobs or failed jobs without evidence can be retried")
        return job.model_copy(
            update={
                "status": VerificationJobStatus.QUEUED,
                "error": None,
                "updated_at": utcnow(),
            }
        )

    async def promote(self, revision_id: str) -> Promotion:
        return await self.product.promote(revision_id)

    async def rollback(self, project_id: str, to_revision_id: str) -> Promotion:
        return await self.product.rollback(project_id, to_revision_id)

    def artifact(self, sha256: str) -> tuple[bytes, str]:
        if len(sha256) != 64 or any(character not in "0123456789abcdef" for character in sha256):
            raise InvalidInput("Artifact digest must be 64 lowercase hexadecimal characters")
        media_type = next(
            (
                artifact.media_type
                for evidence in self.product.get_state().evidence.values()
                for artifact in evidence.outputs
                if artifact.sha256 == sha256
            ),
            None,
        )
        if media_type is None:
            raise NotFound(f"Artifact not found: {sha256}")
        return self.product.artifacts.get_bytes(sha256), media_type
