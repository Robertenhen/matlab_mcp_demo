from __future__ import annotations

from pathlib import Path

import anyio
import pytest
from fastapi.testclient import TestClient

from matlab_iteration.backend import FakeBackend
from matlab_iteration.errors import InvalidInput, InvalidTransition
from matlab_iteration.service import ProductService
from matlab_iteration.web_api import create_app
from matlab_iteration.workbench import (
    VerificationJobStatus,
    WorkbenchService,
)


def make_workbench(tmp_path: Path) -> WorkbenchService:
    return WorkbenchService(ProductService(tmp_path / "home", FakeBackend()), "fake")


def create_demo(workbench: WorkbenchService):
    return anyio.run(workbench.create_demo_project)


def test_direct_commit_is_idempotent_and_has_no_approval_api(tmp_path: Path) -> None:
    workbench = make_workbench(tmp_path)
    created = create_demo(workbench)
    client = TestClient(create_app(workbench))
    request = {
        "request_id": "change-request-1",
        "base_revision_id": created.revision.revision_id,
        "target": "mini/Gain",
        "parameter": "Gain",
        "value": "5",
    }

    first = client.post(f"/api/projects/{created.project.project_id}/changes", json=request)
    second = client.post(f"/api/projects/{created.project.project_id}/changes", json=request)

    assert first.status_code == 200
    assert second.status_code == 200
    assert first.json()["revision"]["revision_id"] == second.json()["revision"]["revision_id"]
    assert first.json()["change"]["status"] == "applied"
    assert len(workbench.snapshot().state.revisions) == 2

    changed = client.post(
        f"/api/projects/{created.project.project_id}/changes",
        json={**request, "value": "9"},
    )
    assert changed.status_code == 422
    assert "different change" in changed.json()["detail"]

    for path in (
        f"/api/changes/{first.json()['change']['operation_id']}/approve",
        f"/api/revisions/{created.revision.revision_id}/approve",
    ):
        assert client.post(path).status_code == 404


def test_direct_commit_normalizes_retry_inputs_before_comparing(tmp_path: Path) -> None:
    workbench = make_workbench(tmp_path)
    created = create_demo(workbench)
    request = {
        "request_id": "spaced-change",
        "base_revision_id": created.revision.revision_id,
        "target": " mini/Gain ",
        "parameter": " Gain ",
        "value": " 5 ",
    }

    async def commit_twice():
        first = await workbench.commit_parameter_change(
            project_id=created.project.project_id,
            **request,
        )
        second = await workbench.commit_parameter_change(
            project_id=created.project.project_id,
            **request,
        )
        return first, second

    first, second = anyio.run(commit_twice)

    assert first.change.value == "5"
    assert second.revision.revision_id == first.revision.revision_id


def test_api_runs_the_observable_workbench_loop(tmp_path: Path) -> None:
    workbench = make_workbench(tmp_path)
    client = TestClient(create_app(workbench))
    created = client.post("/api/demo/project")
    assert created.status_code == 200
    project_id = created.json()["project"]["project_id"]
    initial_id = created.json()["revision"]["revision_id"]

    inspected = client.post(f"/api/revisions/{initial_id}/inspect")
    assert inspected.status_code == 200
    assert inspected.json()["data"]["parameters"]["mini/Gain.Gain"] == "2"

    initial_job = client.post(
        f"/api/revisions/{initial_id}/verifications",
        json={"request_id": "verify-initial"},
    )
    assert initial_job.status_code == 200
    assert initial_job.json()["status"] == "queued"
    completed_initial = client.get(f"/api/jobs/{initial_job.json()['job_id']}").json()
    assert completed_initial["status"] == "passed"
    evidence_id = completed_initial["evidence_id"]
    evidence = workbench.snapshot().state.evidence[evidence_id]
    artifact = evidence.outputs[0]
    artifact_response = client.get(f"/api/artifacts/{artifact.sha256}")
    assert artifact_response.status_code == 200
    assert artifact_response.headers["content-type"].startswith("application/json")

    assert client.post(f"/api/revisions/{initial_id}/promote").status_code == 200
    changed = client.post(
        f"/api/projects/{project_id}/changes",
        json={
            "request_id": "change-1",
            "base_revision_id": initial_id,
            "target": "mini/Gain",
            "parameter": "Gain",
            "value": "7",
        },
    )
    assert changed.status_code == 200
    candidate_id = changed.json()["revision"]["revision_id"]

    candidate_job = client.post(
        f"/api/revisions/{candidate_id}/verifications",
        json={"request_id": "verify-candidate"},
    )
    assert candidate_job.status_code == 200
    assert client.get(f"/api/jobs/{candidate_job.json()['job_id']}").json()["status"] == "passed"
    assert client.post(f"/api/revisions/{candidate_id}/promote").status_code == 200
    assert workbench.snapshot().state.projects[project_id].current_revision_id == candidate_id

    rollback = client.post(
        f"/api/projects/{project_id}/rollback",
        json={"to_revision_id": initial_id},
    )
    assert rollback.status_code == 200
    assert rollback.json()["kind"] == "rollback"
    assert workbench.snapshot().state.projects[project_id].current_revision_id == initial_id


def test_interrupted_job_recovers_and_can_retry(tmp_path: Path) -> None:
    home = tmp_path / "home"
    first = WorkbenchService(ProductService(home, FakeBackend()), "fake")
    created = anyio.run(first.create_demo_project)
    queued = anyio.run(first.start_verification, created.revision.revision_id, "interrupt-me")
    assert queued.status is VerificationJobStatus.QUEUED

    restarted = WorkbenchService(ProductService(home, FakeBackend()), "fake")
    interrupted = restarted.jobs.get(queued.job_id)
    assert interrupted.status is VerificationJobStatus.INTERRUPTED

    retried = restarted.retry_verification(queued.job_id)
    assert retried.status is VerificationJobStatus.QUEUED
    finished = anyio.run(restarted.run_verification_job, queued.job_id)
    assert finished.status is VerificationJobStatus.PASSED
    assert finished.evidence_id is not None


def test_failed_verification_keeps_evidence_and_requires_new_request(tmp_path: Path) -> None:
    workbench = make_workbench(tmp_path)
    source = tmp_path / "bad-source"
    source.mkdir()
    (source / "mini.slx").write_text(
        "model=mini\nmini/Gain.Gain=2\nverification=bad\n",
        encoding="utf-8",
    )
    created = anyio.run(workbench.create_project, source, "mini.slx", "failing")
    job = anyio.run(workbench.start_verification, created.revision.revision_id, "bad-run")
    finished = anyio.run(workbench.run_verification_job, job.job_id)

    assert finished.status is VerificationJobStatus.FAILED
    assert finished.evidence_id is not None
    with pytest.raises(InvalidTransition):
        workbench.retry_verification(job.job_id)


def test_worker_exception_fails_without_evidence_and_is_retryable(tmp_path: Path) -> None:
    class BrokenBackend(FakeBackend):
        async def verify(self, workspace: Path, model_file: str, output_dir: Path):
            raise RuntimeError("worker stopped unexpectedly")

    workbench = WorkbenchService(ProductService(tmp_path / "home", BrokenBackend()), "fake")
    created = anyio.run(workbench.create_demo_project)
    job = anyio.run(workbench.start_verification, created.revision.revision_id, "broken-run")
    failed = anyio.run(workbench.run_verification_job, job.job_id)

    assert failed.status is VerificationJobStatus.FAILED
    assert failed.evidence_id is None
    assert "worker stopped unexpectedly" in (failed.error or "")
    assert workbench.retry_verification(job.job_id).status is VerificationJobStatus.QUEUED


def test_two_workers_cannot_execute_the_same_queued_job(tmp_path: Path) -> None:
    class SlowBackend(FakeBackend):
        def __init__(self) -> None:
            super().__init__()
            self.verify_calls = 0

        async def verify(self, workspace: Path, model_file: str, output_dir: Path):
            self.verify_calls += 1
            await anyio.sleep(0.05)
            return await super().verify(workspace, model_file, output_dir)

    backend = SlowBackend()
    workbench = WorkbenchService(ProductService(tmp_path / "home", backend), "fake")
    created = anyio.run(workbench.create_demo_project)
    job = anyio.run(workbench.start_verification, created.revision.revision_id, "once-only")

    async def run_both() -> None:
        async with anyio.create_task_group() as group:
            group.start_soon(workbench.run_verification_job, job.job_id)
            group.start_soon(workbench.run_verification_job, job.job_id)

    anyio.run(run_both)

    assert backend.verify_calls == 1
    assert workbench.jobs.get(job.job_id).status is VerificationJobStatus.PASSED


def test_static_frontend_serves_spa_without_swallowing_api_404(tmp_path: Path) -> None:
    static_dir = tmp_path / "static"
    (static_dir / "assets").mkdir(parents=True)
    (static_dir / "index.html").write_text("<html>workbench</html>", encoding="utf-8")
    (static_dir / "assets" / "app.js").write_text("console.log('ok')", encoding="utf-8")
    client = TestClient(create_app(make_workbench(tmp_path), static_dir))

    root = client.get("/")
    nested = client.get("/projects/example")
    asset = client.get("/assets/app.js")
    missing_api = client.get("/api/not-a-route")

    assert root.status_code == 200
    assert "workbench" in root.text
    assert nested.status_code == 200
    assert asset.status_code == 200
    assert missing_api.status_code == 404


def test_native_directory_selection_returns_choice_or_cancellation(tmp_path: Path) -> None:
    chosen = str(tmp_path)
    client = TestClient(create_app(make_workbench(tmp_path), directory_chooser=lambda: chosen))
    assert client.post("/api/dialog/directory").json() == {"path": chosen}

    cancelled = TestClient(create_app(make_workbench(tmp_path), directory_chooser=lambda: None))
    assert cancelled.post("/api/dialog/directory").json() == {"path": None}


def test_demo_project_is_rejected_in_matlab_mode(tmp_path: Path) -> None:
    workbench = WorkbenchService(
        ProductService(tmp_path / "home", FakeBackend()),
        "matlab",
    )
    with pytest.raises(InvalidInput):
        anyio.run(workbench.create_demo_project)
