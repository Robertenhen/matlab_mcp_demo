from __future__ import annotations

import sys
from pathlib import Path

import anyio
import pytest

from matlab_iteration.matlab_backend import MatlabMcpBackend, matlab_string


def test_matlab_string_quotes_and_rejects_control_characters() -> None:
    assert matlab_string("Gain's value") == "'Gain''s value'"
    with pytest.raises(ValueError):
        matlab_string("safe\nsystem('calc')")


def test_matlab_backend_discovers_tools_over_stdio() -> None:
    fixture = Path(__file__).parent / "fixtures" / "mock_matlab_mcp.py"
    backend = MatlabMcpBackend(sys.executable, [str(fixture)])

    async def run() -> None:
        capabilities = await backend.list_capabilities()
        names = {item.name for item in capabilities}
        assert names == {"model_overview", "evaluate_matlab_code"}
        overview = next(item for item in capabilities if item.name == "model_overview")
        assert "model" in overview.input_schema["properties"]

    anyio.run(run)


@pytest.mark.parametrize(
    "session_args",
    (
        ["--matlab-session-mode=existing"],
        ["--matlab-session-mode", "existing"],
    ),
)
def test_matlab_backend_rejects_nonfresh_session(session_args: list[str]) -> None:
    fixture = Path(__file__).parent / "fixtures" / "mock_matlab_mcp.py"
    backend = MatlabMcpBackend(sys.executable, [str(fixture), *session_args])

    with pytest.raises(ValueError, match="--matlab-session-mode=new"):
        anyio.run(backend.list_capabilities)


def test_matlab_backend_accepts_explicit_fresh_session() -> None:
    fixture = Path(__file__).parent / "fixtures" / "mock_matlab_mcp.py"
    backend = MatlabMcpBackend(
        sys.executable,
        [str(fixture), "--matlab-session-mode", "new"],
    )

    capabilities = anyio.run(backend.list_capabilities)

    assert {item.name for item in capabilities} == {"model_overview", "evaluate_matlab_code"}
