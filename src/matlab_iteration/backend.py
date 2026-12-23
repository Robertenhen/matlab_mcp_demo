from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .domain import Capability, CheckRecord
from .errors import BackendRejected


@dataclass(frozen=True)
class ArtifactPayload:
    role: str
    media_type: str
    content: bytes


@dataclass(frozen=True)
class InspectionResult:
    backend: str
    summary: str
    data: dict[str, object]


@dataclass(frozen=True)
class ApplyResult:
    message: str
    checks: tuple[CheckRecord, ...]
    environment: dict[str, str]


@dataclass(frozen=True)
class VerificationResult:
    passed: bool
    checks: tuple[CheckRecord, ...]
    outputs: tuple[ArtifactPayload, ...]
    environment: dict[str, str]


class ModelBackend(Protocol):
    async def list_capabilities(self) -> tuple[Capability, ...]: ...

    async def inspect(self, workspace: Path, model_file: str) -> InspectionResult: ...

    async def apply_parameter(
        self,
        workspace: Path,
        model_file: str,
        target: str,
        parameter: str,
        value: str,
    ) -> ApplyResult: ...

    async def verify(self, workspace: Path, model_file: str, output_dir: Path) -> VerificationResult: ...


class FakeBackend:
    """Deterministic backend for tests and the local product demo."""

    def __init__(self) -> None:
        self.calls: dict[str, int] = {}
        self.fail_next_apply: Exception | None = None

    def _record(self, name: str) -> None:
        self.calls[name] = self.calls.get(name, 0) + 1

    def _read_model(self, workspace: Path, model_file: str) -> tuple[Path, list[str]]:
        path = workspace / model_file
        return path, path.read_text(encoding="utf-8").splitlines()

    async def list_capabilities(self) -> tuple[Capability, ...]:
        return (
            Capability(name="fake.inspect", description="Inspect a fake Simulink model"),
            Capability(name="fake.edit_parameter", description="Change one parameter in a disposable copy"),
            Capability(name="fake.verify", description="Compile-check and simulate a fake model"),
        )

    async def inspect(self, workspace: Path, model_file: str) -> InspectionResult:
        self._record("inspect")
        _, lines = self._read_model(workspace, model_file)
        parameters = dict(line.split("=", 1) for line in lines if "=" in line)
        summary = f"Fake Simulink model with {len(parameters)} recorded values"
        return InspectionResult(backend="fake", summary=summary, data={"parameters": parameters})

    async def apply_parameter(
        self,
        workspace: Path,
        model_file: str,
        target: str,
        parameter: str,
        value: str,
    ) -> ApplyResult:
        self._record("apply_parameter")
        if self.fail_next_apply is not None:
            error = self.fail_next_apply
            self.fail_next_apply = None
            raise error
        path, lines = self._read_model(workspace, model_file)
        key = f"{target}.{parameter}"
        replacement = f"{key}={value}"
        found = False
        updated: list[str] = []
        for line in lines:
            if line.split("=", 1)[0] == key:
                updated.append(replacement)
                found = True
            else:
                updated.append(line)
        if not found:
            raise BackendRejected(f"Parameter does not exist in the fake model: {key}")
        path.write_text("\n".join(updated) + "\n", encoding="utf-8")
        reopened = path.read_text(encoding="utf-8")
        if replacement not in reopened.splitlines():
            raise BackendRejected("The reopened fake model does not contain the requested value")
        return ApplyResult(
            message=f"Changed {key} and reopened the saved fake model",
            checks=(CheckRecord(name="fake.save_reopen", passed=True, detail="Saved value survived reopen"),),
            environment={"backend": "fake", "model_format": "text-fixture-v1"},
        )

    async def verify(self, workspace: Path, model_file: str, output_dir: Path) -> VerificationResult:
        self._record("verify")
        path, lines = self._read_model(workspace, model_file)
        values = dict(line.split("=", 1) for line in lines if "=" in line)
        passed = values.get("verification", "ok") == "ok"
        output_dir.mkdir(parents=True, exist_ok=True)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        report = json.dumps(
            {
                "backend": "fake",
                "simulation": "completed",
                "parameters": values,
                "model_sha256": digest,
            },
            sort_keys=True,
        ).encode("utf-8")
        (output_dir / "simulation-report.json").write_bytes(report)
        checks = (
            CheckRecord(name="fake.model_check", passed=True, detail="No synthetic structural issues"),
            CheckRecord(name="fake.simulation", passed=passed, detail="Deterministic fixture completed"),
        )
        return VerificationResult(
            passed=passed,
            checks=checks,
            outputs=(ArtifactPayload(role="simulation_report", media_type="application/json", content=report),),
            environment={"backend": "fake", "model_sha256": digest},
        )
