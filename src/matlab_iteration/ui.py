from __future__ import annotations

import argparse
import os
import shlex
import socket
import threading
import webbrowser
from collections.abc import Sequence
from pathlib import Path

import uvicorn

from .mcp_server import build_backend
from .service import ProductService
from .web_api import create_app
from .workbench import WorkbenchService

_LOOPBACK = "127.0.0.1"


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Launch the local MATLAB model workbench")
    parser.add_argument("--home", default=os.environ.get("MODEL_ITERATION_HOME", ".model-iteration"))
    parser.add_argument(
        "--backend",
        choices=("fake", "matlab"),
        default=os.environ.get("MODEL_ITERATION_BACKEND", "fake"),
    )
    parser.add_argument("--matlab-mcp-server", default=os.environ.get("MATLAB_MCP_SERVER"))
    parser.add_argument(
        "--matlab-mcp-arg",
        action="append",
        default=shlex.split(
            os.environ.get("MATLAB_MCP_SERVER_ARGS", ""),
            posix=os.name != "nt",
        ),
    )
    parser.add_argument("--port", type=int, default=8765)
    parser.add_argument("--no-browser", action="store_true")
    return parser


def _ensure_port_available(port: int) -> None:
    if not 1 <= port <= 65535:
        raise ValueError("Port must be between 1 and 65535")
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind((_LOOPBACK, port))


def main(argv: Sequence[str] | None = None) -> None:
    args = _parser().parse_args(argv)
    try:
        _ensure_port_available(args.port)
    except OSError as error:
        raise SystemExit(f"Port {args.port} is already in use on {_LOOPBACK}") from error
    except ValueError as error:
        raise SystemExit(str(error)) from error

    backend = build_backend(args.backend, args.matlab_mcp_server, args.matlab_mcp_arg)
    home = Path(args.home).resolve()
    product = ProductService(home, backend)
    workbench = WorkbenchService(product, args.backend)
    static_dir = Path(__file__).parent / "ui_static"
    app = create_app(workbench, static_dir)
    url = f"http://{_LOOPBACK}:{args.port}"
    print(f"Model workbench: {url}", flush=True)
    print(f"State directory: {home}", flush=True)
    if not args.no_browser:
        timer = threading.Timer(0.8, lambda: webbrowser.open(url, new=2))
        timer.daemon = True
        timer.start()
    uvicorn.run(
        app,
        host=_LOOPBACK,
        port=args.port,
        log_level="info",
        access_log=False,
    )


if __name__ == "__main__":
    main()
