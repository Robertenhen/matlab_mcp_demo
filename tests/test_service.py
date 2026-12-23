from __future__ import annotations

from pathlib import Path

import anyio
import pytest

from matlab_iteration import storage
from matlab_iteration.backend import FakeBackend
from matlab_iteration.domain import ParameterChangeStatus
from matlab_iteration.errors import (
    BackendRejected,
    InvalidInput,
    InvalidTransition,
    VerificationRequired,
)
from matlab_iteration.service import ProductService


def write_model(source: Path, value: str = "2") -> Path:
    source.mkdir(parents=True, exist_ok=True)
    (source / "mini.slx").write_text(
        f"model=mini\nmini/Gain.Gain={value}\nverification=ok\n",
        encoding="utf-8",
    )
    return source


def make_service(tmp_path: Path) -> tuple[ProductService, FakeBackend, Path]:
    backend = FakeBackend()
    return ProductService(tmp_path / "home", backend), backend, write_model(tmp_path / "source")


def test_approval_gate_and_immutable_revisions(tmp_path: Path) -> None:
    async def run() -> None:
        service, _, source = make_service(tmp_path)
        created = await service.create_project(source, "mini.slx", "demo")
        initial = created.revision.revision_id
        proposed = await service.propose_parameter_change(
            created.project.project_id, "mini/Gain", "Gain", "5", initial
        )
        assert proposed.status is ParameterChangeStatus.AWAITING_APPROVAL
        with pytest.raises(InvalidTransition):
            await service.apply_change(proposed.operation_id)

        approved = await service.approve_change(proposed.operation_id)
        assert approved.status is ParameterChangeStatus.APPROVED
        first = await service.apply_change(proposed.operation_id)
        second = await service.apply_change(proposed.operation_id)

        assert first.revision.revision_id == second.revision.revision_id
        assert first.revision.parent_revision_id == initial
        assert first.revision.revision_id != initial
        assert (await service.inspect(initial)).data["parameters"]["mini/Gain.Gain"] == "2"
        assert (await service.inspect(first.revision.revision_id)).data["parameters"]["mini/Gain.Gain"] == "5"

    anyio.run(run)


def test_failed_apply_retries_from_clean_base(tmp_path: Path) -> None:
    async def run() -> None:
        service, backend, source = make_service(tmp_path)
        created = await service.create_project(source, "mini.slx", "demo")
        proposed = await service.propose_parameter_change(
            created.project.project_id, "mini/Gain", "Gain", "7", created.revision.revision_id
        )
        await service.approve_change(proposed.operation_id)
        backend.fail_next_apply = BackendRejected("simulated partial backend failure")
        with pytest.raises(BackendRejected):
            await service.apply_change(proposed.operation_id)

        failed = service.get_state().changes[proposed.operation_id]
        assert failed.status is ParameterChangeStatus.FAILED
        assert failed.revision_id is None

        applied = await service.apply_change(proposed.operation_id)
        assert applied.change.status is ParameterChangeStatus.APPLIED
        assert (await service.inspect(created.revision.revision_id)).data["parameters"]["mini/Gain.Gain"] == "2"
        assert (await service.inspect(applied.revision.revision_id)).data["parameters"]["mini/Gain.Gain"] == "7"

    anyio.run(run)


def test_verification_gate_idempotency_promotion_and_rollback(tmp_path: Path) -> None:
    async def run() -> None:
        service, backend, source = make_service(tmp_path)
        created = await service.create_project(source, "mini.slx", "demo")
        initial = created.revision.revision_id
        project_id = created.project.project_id
        with pytest.raises(VerificationRequired):
            await service.promote(initial)

        first_evidence = await service.verify(initial, "verify-initial")
        repeated = await service.verify(initial, "verify-initial")
        assert first_evidence.passed is True
        assert first_evidence.evidence_id == repeated.evidence_id
        assert backend.calls["verify"] == 1
        assert (await service.promote(initial)).revision_id == initial

        proposed = await service.propose_parameter_change(project_id, "mini/Gain", "Gain", "9")
        await service.approve_change(proposed.operation_id)
        candidate = (await service.apply_change(proposed.operation_id)).revision.revision_id
        with pytest.raises(VerificationRequired):
            await service.promote(candidate)
        evidence = await service.verify(candidate, "verify-candidate")
        assert evidence.passed is True
        await service.promote(candidate)
        assert service.get_state().projects[project_id].current_revision_id == candidate

        rollback = await service.rollback(project_id, initial)
        assert rollback.revision_id == initial
        assert service.get_state().projects[project_id].current_revision_id == initial

    anyio.run(run)


def test_failed_verification_cannot_promote(tmp_path: Path) -> None:
    async def run() -> None:
        service, _, source = make_service(tmp_path)
        (source / "mini.slx").write_text(
            "model=mini\nmini/Gain.Gain=2\nverification=bad\n",
            encoding="utf-8",
        )
        created = await service.create_project(source, "mini.slx", "failing")
        evidence = await service.verify(created.revision.revision_id, "verify-failure")

        assert evidence.passed is False
        with pytest.raises(VerificationRequired):
            await service.promote(created.revision.revision_id)

    anyio.run(run)


@pytest.mark.parametrize(
    ("setting", "limit"),
    (
        ("MAX_SNAPSHOT_FILES", 0),
        ("MAX_SNAPSHOT_FILE_BYTES", 1),
        ("MAX_SNAPSHOT_TOTAL_BYTES", 1),
    ),
)
def test_snapshot_bounds_reject_oversized_input(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    setting: str,
    limit: int,
) -> None:
    monkeypatch.setattr(storage, setting, limit)
    service, _, source = make_service(tmp_path)

    async def run() -> None:
        with pytest.raises(InvalidInput):
            await service.create_project(source, "mini.slx", "too large")

    anyio.run(run)


def test_boundary_rejects_path_escape_and_injected_parameters(tmp_path: Path) -> None:
    async def run() -> None:
        service, _, source = make_service(tmp_path)
        with pytest.raises(InvalidInput):
            await service.create_project(source, "../escape.slx", "bad")
        created = await service.create_project(source, "mini.slx", "demo")
        with pytest.raises(InvalidInput):
            await service.propose_parameter_change(
                created.project.project_id,
                "mini/Gain",
                "Gain;system('calc')",
                "5",
                created.revision.revision_id,
            )
        with pytest.raises(InvalidInput):
            await service.propose_parameter_change(
                created.project.project_id,
                "mini/Gain",
                "Gain",
                "5\nsystem('calc')",
                created.revision.revision_id,
            )

    anyio.run(run)
