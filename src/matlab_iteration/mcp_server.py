from __future__ import annotations

import argparse
import os
import shlex
from collections.abc import Sequence
from pathlib import Path

from mcp.server.mcpserver import MCPServer

from .backend import FakeBackend, ModelBackend
from .domain import (
    AppState,
    Capability,
    ChangeApplied,
    Inspection,
    ParameterChange,
    ProjectCreated,
    Promotion,
    VerificationEvidence,
)
from .matlab_backend import MatlabMcpBackend
from .service import ProductService


def build_backend(kind: str, matlab_server: str | None, matlab_args: Sequence[str] = ()) -> ModelBackend:
    if kind == "fake":
        return FakeBackend()
    if kind != "matlab":
        raise ValueError(f"Unsupported backend: {kind}")
    if not matlab_server:
        raise ValueError("--matlab-mcp-server is required for the matlab backend")
    return MatlabMcpBackend(matlab_server, matlab_args)


def build_server(service: ProductService) -> MCPServer:
    server = MCPServer(
        name="matlab-model-iteration",
        title="MATLAB Model Iteration",
        description="Governed Simulink model revisions over MATLAB MCP",
        instructions=(
            "Use revision tools to preserve model history. Propose a parameter change, ask the user to "
            "approve it, apply it, verify the returned candidate revision, then promote only verified work."
        ),
        version="0.1.0",
    )

    @server.tool()
    async def model_project_create(source_directory: str, model_file: str, name: str) -> ProjectCreated:
        """Snapshot a Simulink source directory as the project's initial candidate revision."""
        return await service.create_project(source_directory, model_file, name)

    @server.tool()
    async def model_inspect(revision_id: str) -> Inspection:
        """Inspect a materialized revision in a clean MATLAB MCP session."""
        result = await service.inspect(revision_id)
        return Inspection(
            revision_id=revision_id,
            backend=result.backend,
            summary=result.summary,
            data=result.data,
        )

    @server.tool()
    async def model_change_propose(
        project_id: str,
        target: str,
        parameter: str,
        value: str,
        base_revision_id: str | None = None,
    ) -> ParameterChange:
        """Propose one constrained parameter change. This does not modify the model."""
        return await service.propose_parameter_change(
            project_id,
            target,
            parameter,
            value,
            base_revision_id,
        )

    @server.tool()
    async def model_change_approve(operation_id: str) -> ParameterChange:
        """Record explicit approval for a proposed parameter change."""
        return await service.approve_change(operation_id)

    @server.tool()
    async def model_change_apply(operation_id: str) -> ChangeApplied:
        """Apply an approved change in a disposable copy and return an immutable candidate revision."""
        return await service.apply_change(operation_id)

    @server.tool()
    async def model_verify(revision_id: str, request_id: str) -> VerificationEvidence:
        """Run checks and simulation in a fresh session. request_id makes retries idempotent."""
        return await service.verify(revision_id, request_id)

    @server.tool()
    async def model_promote(revision_id: str) -> Promotion:
        """Make a revision with passing evidence the project's current baseline."""
        return await service.promote(revision_id)

    @server.tool()
    async def model_rollback(project_id: str, to_revision_id: str) -> Promotion:
        """Switch the baseline to another revision that has passing evidence."""
        return await service.rollback(project_id, to_revision_id)

    @server.tool()
    async def model_state_get() -> AppState:
        """Return projects, revisions, change requests, evidence, and promotions."""
        return service.get_state()

    @server.tool()
    async def model_capabilities_list() -> list[Capability]:
        """Discover the MATLAB MCP tool surface currently exposed by the configured backend."""
        return list(await service.list_capabilities())

    return server


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Serve the MATLAB model iteration tools over MCP stdio")
    parser.add_argument("--home", default=os.environ.get("MODEL_ITERATION_HOME", ".model-iteration"))
    parser.add_argument(
        "--backend",
        choices=("fake", "matlab"),
        default=os.environ.get("MODEL_ITERATION_BACKEND", "matlab"),
    )
    parser.add_argument("--matlab-mcp-server", default=os.environ.get("MATLAB_MCP_SERVER"))
    parser.add_argument(
        "--matlab-mcp-arg",
        action="append",
        default=shlex.split(os.environ.get("MATLAB_MCP_SERVER_ARGS", ""), posix=os.name != "nt"),
    )
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    args = _parser().parse_args(argv)
    backend = build_backend(args.backend, args.matlab_mcp_server, args.matlab_mcp_arg)
    service = ProductService(Path(args.home), backend)
    build_server(service).run(transport="stdio")


if __name__ == "__main__":
    main()
