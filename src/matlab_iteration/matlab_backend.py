from __future__ import annotations

import os
import re
from collections.abc import Sequence
from pathlib import Path

from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client

from .backend import ApplyResult, ArtifactPayload, InspectionResult, VerificationResult
from .domain import Capability, CheckRecord
from .errors import BackendRejected

_PARAMETER_PATTERN = re.compile(r"^[A-Za-z][A-Za-z0-9_]*$")
_SESSION_MODE = "--matlab-session-mode"


def matlab_string(value: str) -> str:
    if "\r" in value or "\n" in value or "\x00" in value:
        raise ValueError("MATLAB string values cannot contain control characters")
    return "'" + value.replace("'", "''") + "'"


def _text_content(result: types.CallToolResult) -> str:
    return "\n".join(
        block.text for block in result.content if isinstance(block, types.TextContent)
    )


def _fresh_session_args(args: Sequence[str]) -> list[str]:
    cleaned: list[str] = []
    index = 0
    while index < len(args):
        item = args[index]
        if item == _SESSION_MODE:
            if index + 1 >= len(args):
                raise ValueError("--matlab-session-mode requires a value")
            value = args[index + 1]
            if value != "new":
                raise ValueError("The model iteration adapter requires --matlab-session-mode=new")
            index += 2
            continue
        if item.startswith(f"{_SESSION_MODE}="):
            value = item.split("=", 1)[1]
            if value != "new":
                raise ValueError("The model iteration adapter requires --matlab-session-mode=new")
            index += 1
            continue
        cleaned.append(item)
        index += 1
    cleaned.append(f"{_SESSION_MODE}=new")
    return cleaned


class MatlabMcpBackend:
    """MCP client adapter for the official local MATLAB MCP Server."""

    def __init__(self, command: str, args: Sequence[str] = ()):
        self.command = command
        self.args = list(args)

    def _parameters(self) -> StdioServerParameters:
        return StdioServerParameters(
            command=self.command,
            args=_fresh_session_args(self.args),
            env=dict(os.environ),
        )

    async def _call(self, name: str, arguments: dict[str, object]) -> str:
        async with (
            stdio_client(self._parameters()) as (read_stream, write_stream),
            ClientSession(read_stream, write_stream) as session,
        ):
            await session.initialize()
            result = await session.call_tool(name, arguments)
            if not isinstance(result, types.CallToolResult):
                raise BackendRejected(f"MATLAB tool returned an unsupported response: {name}")
            text = _text_content(result)
            if result.is_error:
                raise BackendRejected(f"MATLAB tool failed: {name}\n{text}")
            return text

    async def list_capabilities(self) -> tuple[Capability, ...]:
        async with (
            stdio_client(self._parameters()) as (read_stream, write_stream),
            ClientSession(read_stream, write_stream) as session,
        ):
            await session.initialize()
            result = await session.list_tools()
            return tuple(
                Capability(
                    name=tool.name,
                    description=tool.description or "",
                    input_schema=dict(tool.input_schema),
                )
                for tool in result.tools
            )

    async def inspect(self, workspace: Path, model_file: str) -> InspectionResult:
        model_path = str((workspace / model_file).resolve())
        text = await self._call(
            "model_overview",
            {"model": model_path, "scope": "root", "detail": "full"},
        )
        return InspectionResult(
            backend="matlab-mcp",
            summary=text[:2000] or "Simulink model overview completed",
            data={"tool": "model_overview", "text": text},
        )

    async def apply_parameter(
        self,
        workspace: Path,
        model_file: str,
        target: str,
        parameter: str,
        value: str,
    ) -> ApplyResult:
        if not _PARAMETER_PATTERN.fullmatch(parameter):
            raise ValueError(f"Unsupported MATLAB parameter name: {parameter}")
        model_path = str((workspace / model_file).resolve())
        code = "\n".join(
            (
                f"modelPath = {matlab_string(model_path)};",
                "mdl = load_system(modelPath);",
                f"set_param({matlab_string(target)}, {matlab_string(parameter)}, {matlab_string(value)});",
                "save_system(mdl);",
                "close_system(mdl, 0);",
                "reopenedModel = load_system(modelPath);",
                "fprintf('MODEL_ITERATION_REOPENED\\n');",
                "close_system(reopenedModel, 0);",
                "fprintf('MODEL_ITERATION_APPLIED\\n');",
            )
        )
        text = await self._call(
            "evaluate_matlab_code",
            {"code": code, "project_path": str(workspace.resolve())},
        )
        if "MODEL_ITERATION_APPLIED" not in text:
            raise BackendRejected(f"MATLAB did not confirm save and reopen.\n{text}")
        return ApplyResult(
            message="Saved and reopened the Simulink model through MATLAB MCP",
            checks=(
                CheckRecord(
                    name="matlab.save_reopen",
                    passed=True,
                    detail="MATLAB emitted the save and reopen sentinel",
                ),
            ),
            environment={"backend": "official-matlab-mcp", "adapter": "evaluate_matlab_code-v1"},
        )

    async def verify(self, workspace: Path, model_file: str, output_dir: Path) -> VerificationResult:
        model_path = str((workspace / model_file).resolve())
        output_dir.mkdir(parents=True, exist_ok=True)

        async with (
            stdio_client(self._parameters()) as (read_stream, write_stream),
            ClientSession(read_stream, write_stream) as session,
        ):
            await session.initialize()

            boxes = await session.call_tool("detect_matlab_toolboxes", {})
            boxes_text = self._completed_text("detect_matlab_toolboxes", boxes)
            toolbox_report = boxes_text.encode("utf-8")
            (output_dir / "toolboxes.txt").write_bytes(toolbox_report)

            checked = await session.call_tool(
                "model_check",
                {
                    "model": model_path,
                    "scope": "root",
                    "checks": '["all"]',
                },
            )
            check_text = self._completed_text("model_check", checked)

            code = "\n".join(
                (
                    f"modelPath = {matlab_string(model_path)};",
                    f"outputDir = {matlab_string(str(output_dir.resolve()))};",
                    "mdl = load_system(modelPath);",
                    "set_param(mdl, 'SimulationCommand', 'update');",
                    "simOut = sim(mdl, 'ReturnWorkspaceOutputs', 'on');",
                    "save(fullfile(outputDir, 'simulation-output.mat'), 'simOut', '-v7.3');",
                    "fid = fopen(fullfile(outputDir, 'verification.txt'), 'w');",
                    "fprintf(fid, 'MATLAB update and simulation completed\\n');",
                    "fclose(fid);",
                    "fprintf('MODEL_ITERATION_VERIFIED\\n');",
                )
            )
            simulated = await session.call_tool(
                "evaluate_matlab_code",
                {"code": code, "project_path": str(workspace.resolve())},
            )
            simulation_text = self._completed_text("evaluate_matlab_code", simulated)

        (output_dir / "model-check.txt").write_text(check_text, encoding="utf-8")
        (output_dir / "simulation-console.txt").write_text(simulation_text, encoding="utf-8")
        outputs: list[ArtifactPayload] = [
            ArtifactPayload(role="toolboxes", media_type="text/plain", content=toolbox_report),
            ArtifactPayload(
                role="model_check",
                media_type="text/plain",
                content=check_text.encode("utf-8"),
            ),
            ArtifactPayload(
                role="verification_console",
                media_type="text/plain",
                content=simulation_text.encode("utf-8"),
            ),
        ]
        for filename, role, media_type in (
            ("simulation-output.mat", "simulation_output", "application/octet-stream"),
            ("verification.txt", "verification_note", "text/plain"),
        ):
            artifact = output_dir / filename
            if artifact.exists():
                outputs.append(
                    ArtifactPayload(role=role, media_type=media_type, content=artifact.read_bytes())
                )
        passed = "MODEL_ITERATION_VERIFIED" in simulation_text and (output_dir / "simulation-output.mat").exists()
        return VerificationResult(
            passed=passed,
            checks=(
                CheckRecord(
                    name="matlab.model_check.completed",
                    passed=True,
                    detail=check_text[:4000],
                ),
                CheckRecord(
                    name="matlab.update_and_simulation",
                    passed=passed,
                    detail="MATLAB emitted the verification sentinel and wrote simulation output"
                    if passed
                    else simulation_text[:4000],
                ),
            ),
            outputs=tuple(outputs),
            environment={
                "backend": "official-matlab-mcp",
                "adapter": "fixed-verification-script-v1",
                "toolboxes_sha256": __import__("hashlib").sha256(toolbox_report).hexdigest(),
            },
        )

    @staticmethod
    def _completed_text(name: str, result: types.CallToolResult) -> str:
        if result.is_error:
            raise BackendRejected(f"MATLAB tool failed: {name}\n{_text_content(result)}")
        return _text_content(result)
