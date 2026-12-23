from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import anyio
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client


def test_product_mcp_stdio_lists_and_calls_governed_tools(tmp_path: Path) -> None:
    source = tmp_path / "source"
    source.mkdir()
    (source / "mini.slx").write_text("model=mini\nmini/Gain.Gain=2\nverification=ok\n", encoding="utf-8")
    parameters = StdioServerParameters(
        command=sys.executable,
        args=[
            "-m",
            "matlab_iteration.mcp_server",
            "--home",
            str(tmp_path / "home"),
            "--backend",
            "fake",
        ],
        env=dict(os.environ),
    )

    async def run() -> None:
        async with (
            stdio_client(parameters) as (read_stream, write_stream),
            ClientSession(read_stream, write_stream) as session,
        ):
            await session.initialize()
            tools = await session.list_tools()
            names = {tool.name for tool in tools.tools}
            assert {
                "model_project_create",
                "model_change_propose",
                "model_change_apply",
                "model_verify",
                "model_promote",
                "model_rollback",
            } <= names
            assert "model_change_approve" not in names

            created = await session.call_tool(
                "model_project_create",
                {
                    "source_directory": str(source),
                    "model_file": "mini.slx",
                    "name": "stdio smoke",
                },
            )
            assert created.is_error is False
            assert created.structured_content["project"]["name"] == "stdio smoke"
            project_id = created.structured_content["project"]["project_id"]
            initial_id = created.structured_content["revision"]["revision_id"]

            proposed = await session.call_tool(
                "model_change_propose",
                {
                    "project_id": project_id,
                    "base_revision_id": initial_id,
                    "target": "mini/Gain",
                    "parameter": "Gain",
                    "value": "5",
                },
            )
            assert proposed.is_error is False
            assert proposed.structured_content["status"] == "awaiting_approval"
            operation_id = proposed.structured_content["operation_id"]

            approval = await anyio.to_thread.run_sync(
                lambda: subprocess.run(
                    [
                        sys.executable,
                        "-m",
                        "matlab_iteration.cli",
                        "approve",
                        "--home",
                        str(tmp_path / "home"),
                        "--operation-id",
                        operation_id,
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                )
            )
            assert '"status": "approved"' in approval.stdout

            applied = await session.call_tool("model_change_apply", {"operation_id": operation_id})
            assert applied.is_error is False
            assert applied.structured_content["change"]["status"] == "applied"
            candidate_id = applied.structured_content["revision"]["revision_id"]

            initial_evidence = await session.call_tool(
                "model_verify", {"revision_id": initial_id, "request_id": "mcp-initial"}
            )
            assert initial_evidence.is_error is False
            assert initial_evidence.structured_content["passed"] is True
            initial_promotion = await session.call_tool("model_promote", {"revision_id": initial_id})
            assert initial_promotion.is_error is False

            candidate_evidence = await session.call_tool(
                "model_verify", {"revision_id": candidate_id, "request_id": "mcp-candidate"}
            )
            assert candidate_evidence.is_error is False
            assert candidate_evidence.structured_content["passed"] is True
            candidate_promotion = await session.call_tool("model_promote", {"revision_id": candidate_id})
            assert candidate_promotion.is_error is False

            rolled_back = await session.call_tool(
                "model_rollback", {"project_id": project_id, "to_revision_id": initial_id}
            )
            assert rolled_back.is_error is False
            assert rolled_back.structured_content["revision_id"] == initial_id

    anyio.run(run)
