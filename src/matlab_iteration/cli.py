from __future__ import annotations

import argparse
import json
import os
from collections.abc import Sequence
from pathlib import Path

import anyio

from .backend import FakeBackend
from .matlab_backend import MatlabMcpBackend
from .service import ProductService


def _demo_source(home: Path) -> Path:
    source = home / "demo-source"
    source.mkdir(parents=True, exist_ok=True)
    (source / "mini.slx").write_text(
        "model=mini\nmini/Gain.Gain=2\nverification=ok\n",
        encoding="utf-8",
    )
    return source


def _dump(value: object) -> str:
    if hasattr(value, "model_dump"):
        value = value.model_dump(mode="json")  # type: ignore[union-attr]
    return json.dumps(value, ensure_ascii=False, indent=2)


async def _run_demo(home: Path) -> dict[str, object]:
    service = ProductService(home, FakeBackend())
    created = await service.create_project(_demo_source(home), "mini.slx", "First vertical slice")
    initial = created.revision.revision_id
    inspected = await service.inspect(initial)
    initial_evidence = await service.verify(initial, "demo-initial")
    initial_promotion = await service.promote(initial)
    proposed = await service.propose_parameter_change(
        created.project.project_id,
        "mini/Gain",
        "Gain",
        "5",
    )
    approved = await service.approve_change(proposed.operation_id)
    applied = await service.apply_change(proposed.operation_id)
    candidate = applied.revision.revision_id
    candidate_evidence = await service.verify(candidate, "demo-candidate")
    candidate_promotion = await service.promote(candidate)
    rolled_back = await service.rollback(created.project.project_id, initial)
    return {
        "project": created.project.project_id,
        "initial_revision": initial,
        "inspection": inspected.summary,
        "initial_verification_passed": initial_evidence.passed,
        "initial_promotion": initial_promotion.promotion_id,
        "change_operation": approved.operation_id,
        "change_status": applied.change.status.value,
        "candidate_revision": candidate,
        "candidate_verification_passed": candidate_evidence.passed,
        "candidate_promotion": candidate_promotion.promotion_id,
        "rolled_back_to": rolled_back.revision_id,
        "final_baseline": rolled_back.revision_id,
    }


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="model-iteration", description="Operate the local model iteration engine")
    subparsers = parser.add_subparsers(dest="command", required=True)

    demo = subparsers.add_parser("demo", help="Run the complete fake-backend vertical slice")
    demo.add_argument("--home", default=os.environ.get("MODEL_ITERATION_HOME", ".model-iteration"))

    status = subparsers.add_parser("status", help="Print persisted product state")
    status.add_argument("--home", default=os.environ.get("MODEL_ITERATION_HOME", ".model-iteration"))

    approve = subparsers.add_parser("approve", help="Approve one proposed change from a local terminal")
    approve.add_argument("--home", default=os.environ.get("MODEL_ITERATION_HOME", ".model-iteration"))
    approve.add_argument("--operation-id", required=True)

    capabilities = subparsers.add_parser("capabilities", help="List MATLAB MCP tools")
    capabilities.add_argument("--home", default=os.environ.get("MODEL_ITERATION_HOME", ".model-iteration"))
    capabilities.add_argument("--matlab-mcp-server", default=os.environ.get("MATLAB_MCP_SERVER"))
    capabilities.add_argument("--matlab-mcp-arg", action="append", default=[])
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    args = _parser().parse_args(argv)
    home = Path(args.home).resolve()
    if args.command == "demo":
        print(_dump(anyio.run(_run_demo, home)))
        return
    if args.command == "status":
        print(_dump(ProductService(home, FakeBackend()).get_state()))
        return
    if args.command == "approve":
        change = anyio.run(ProductService(home, FakeBackend()).approve_change, args.operation_id)
        print(_dump(change))
        return
    if args.command == "capabilities":
        if not args.matlab_mcp_server:
            raise SystemExit("--matlab-mcp-server is required")
        backend = MatlabMcpBackend(args.matlab_mcp_server, args.matlab_mcp_arg)
        capabilities = anyio.run(backend.list_capabilities)
        print(_dump([item.model_dump(mode="json") for item in capabilities]))


if __name__ == "__main__":
    main()
