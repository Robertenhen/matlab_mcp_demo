from __future__ import annotations

import mimetypes
from collections.abc import Callable
from pathlib import Path

from fastapi import BackgroundTasks, FastAPI, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict

from .domain import ChangeApplied, Inspection, ProjectCreated, Promotion
from .errors import (
    BackendError,
    InvalidInput,
    InvalidTransition,
    NotFound,
    ProductError,
    VerificationRequired,
)
from .workbench import (
    VerificationJob,
    WorkbenchMeta,
    WorkbenchService,
    WorkbenchSnapshot,
)


class ApiModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class CreateProjectRequest(ApiModel):
    source_directory: str
    model_file: str
    name: str


class CommitChangeRequest(ApiModel):
    request_id: str
    base_revision_id: str
    target: str
    parameter: str
    value: str


class StartVerificationRequest(ApiModel):
    request_id: str


class RollbackRequest(ApiModel):
    to_revision_id: str


class DirectorySelection(ApiModel):
    path: str | None


def _choose_directory_native() -> str | None:
    import tkinter
    from tkinter import filedialog

    root = tkinter.Tk()
    root.withdraw()
    root.attributes("-topmost", True)
    try:
        selected = filedialog.askdirectory(
            parent=root,
            title="选择模型包目录",
            mustexist=True,
        )
    finally:
        root.destroy()
    return str(Path(selected)) if selected else None


def create_app(
    workbench: WorkbenchService,
    static_dir: Path | None = None,
    directory_chooser: Callable[[], str | None] | None = None,
) -> FastAPI:
    app = FastAPI(
        title="MATLAB Model Iteration Workbench",
        version="0.1.0",
        docs_url="/api/docs",
        openapi_url="/api/openapi.json",
    )
    choose_directory = directory_chooser or _choose_directory_native

    @app.exception_handler(ProductError)
    async def product_error(_request: object, error: ProductError) -> JSONResponse:
        if isinstance(error, NotFound):
            status = 404
        elif isinstance(error, InvalidInput):
            status = 422
        elif isinstance(error, (InvalidTransition, VerificationRequired)):
            status = 409
        elif isinstance(error, BackendError):
            status = 502
        else:
            status = 400
        return JSONResponse(status_code=status, content={"detail": str(error)})

    @app.get("/api/meta")
    async def get_meta() -> WorkbenchMeta:
        return workbench.meta()

    @app.get("/api/state")
    async def get_state() -> WorkbenchSnapshot:
        return workbench.snapshot()

    @app.post("/api/projects")
    async def create_project(request: CreateProjectRequest) -> ProjectCreated:
        return await workbench.create_project(
            request.source_directory,
            request.model_file,
            request.name,
        )

    @app.post("/api/demo/project")
    async def create_demo_project() -> ProjectCreated:
        return await workbench.create_demo_project()

    @app.post("/api/dialog/directory")
    def select_directory() -> DirectorySelection:
        return DirectorySelection(path=choose_directory())

    @app.post("/api/revisions/{revision_id}/inspect")
    async def inspect_revision(revision_id: str) -> Inspection:
        return await workbench.inspect(revision_id)

    @app.post("/api/projects/{project_id}/changes")
    async def commit_change(project_id: str, request: CommitChangeRequest) -> ChangeApplied:
        return await workbench.commit_parameter_change(
            request_id=request.request_id,
            project_id=project_id,
            base_revision_id=request.base_revision_id,
            target=request.target,
            parameter=request.parameter,
            value=request.value,
        )

    @app.post("/api/revisions/{revision_id}/verifications")
    async def start_verification(
        revision_id: str,
        request: StartVerificationRequest,
        background_tasks: BackgroundTasks,
    ) -> VerificationJob:
        job = await workbench.start_verification(revision_id, request.request_id)
        if job.status.value == "queued":
            background_tasks.add_task(workbench.run_verification_job, job.job_id)
        return job

    @app.get("/api/jobs/{job_id}")
    async def get_job(job_id: str) -> VerificationJob:
        return workbench.jobs.get(job_id)

    @app.post("/api/jobs/{job_id}/retry")
    async def retry_job(job_id: str, background_tasks: BackgroundTasks) -> VerificationJob:
        job = workbench.retry_verification(job_id)
        if job.status.value == "queued":
            background_tasks.add_task(workbench.run_verification_job, job.job_id)
        return job

    @app.post("/api/revisions/{revision_id}/promote")
    async def promote(revision_id: str) -> Promotion:
        return await workbench.promote(revision_id)

    @app.post("/api/projects/{project_id}/rollback")
    async def rollback(project_id: str, request: RollbackRequest) -> Promotion:
        return await workbench.rollback(project_id, request.to_revision_id)

    @app.get("/api/artifacts/{sha256}")
    async def get_artifact(sha256: str) -> Response:
        content, media_type = workbench.artifact(sha256)
        return Response(content=content, media_type=media_type)

    if static_dir is not None:
        _mount_frontend(app, static_dir)

    return app


def _mount_frontend(app: FastAPI, static_dir: Path) -> None:
    mimetypes.add_type("text/javascript", ".js")
    mimetypes.add_type("text/css", ".css")
    static_dir = static_dir.resolve()
    assets = static_dir / "assets"
    if assets.is_dir():
        app.mount("/assets", StaticFiles(directory=assets), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    async def frontend(full_path: str) -> Response:
        if full_path == "api" or full_path.startswith("api/"):
            raise NotFound("API route not found")
        candidate = (static_dir / full_path).resolve()
        if static_dir in candidate.parents and candidate.is_file():
            return FileResponse(candidate)
        index = static_dir / "index.html"
        if not index.is_file():
            raise NotFound("The frontend has not been built")
        return FileResponse(index)
