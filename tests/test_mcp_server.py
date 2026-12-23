from __future__ import annotations

import os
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
                "model_change_approve",
                "model_change_apply",
                "model_verify",
                "model_promote",
                "model_rollback",
            } <= names
            result = await session.call_tool(
                "model_project_create",
                {
                    "source_directory": str(source),
                    "model_file": "mini.slx",
                    "name": "stdio smoke",
                },
            )
            assert result.is_error is False
            assert result.structured_content["project"]["name"] == "stdio smoke"

    anyio.run(run)
