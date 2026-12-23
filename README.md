# MATLAB Model Iteration

MATLAB Model Iteration is a local model workbench and governed MCP server for evolving Simulink models through the official MATLAB MCP Server.

The first vertical slice is runnable with a deterministic fake backend. It snapshots a model directory into immutable revisions, requires an explicit approval transition before a parameter change, retries failed changes from a clean copy, records verification evidence, promotes only verified revisions, and switches the baseline through rollback.

## Run the vertical slice

Install the locked Python 3.12 environment and run the complete fake-backend loop.

```powershell
uv sync --python 3.12
uv run model-iteration demo --home .\.model-iteration-demo
```

The JSON result includes the initial revision, approved change operation, candidate revision, passing verification, promotion, and final rollback target. The fake backend uses a text fixture named `mini.slx`. It proves the product state machine and MCP transport. It does not run Simulink.

When an MCP client proposes a change, approve it from a local terminal before applying it:

```powershell
uv run model-iteration approve --home .\.model-iteration --operation-id op-example
```

This command is outside the product MCP surface, so the MCP client cannot approve a change through a product tool. It is still not OS-level proof of a human identity. A shell-capable agent can run the CLI. Keep Codex approvals enabled as the second control.

Run the behavior tests with:

```powershell
uv run pytest
```

## Run the local workbench

Start the browser workbench with the deterministic demo backend:

```powershell
uv run model-iteration-ui --home .\.model-iteration-ui --backend fake
```

The command serves the built React application and API on `http://127.0.0.1:8765`, then opens the default browser. Use `--no-browser` on a shared or automated terminal. The interface creates projects, inspects models, submits direct parameter changes, runs verification in the background, shows evidence, promotes revisions, and rolls back.

The workbench has no approval pages. A parameter change submitted by the local user is a direct human action and uses the restricted modification path. Changes initiated through the product MCP server keep their separate out-of-band approval gate.

The demo backend uses a synthetic text fixture. It proves the interface and state machine without claiming to run Simulink. The top bar always shows `演示后端` in this mode.

Use the real MATLAB stack with the same executable:

```powershell
uv run model-iteration-ui `
  --home D:\work\model-iteration `
  --backend matlab `
  --matlab-mcp-server D:\tools\matlab-mcp-server-windows-x64.exe `
  --matlab-mcp-arg=--extension-file=D:\toolkits\simulink\tools\tools.json
```

The server always binds `127.0.0.1`. The backend mode is fixed for the life of the process. Verification jobs and their interruption state are persisted separately from the HTTP connection, so a refresh recovers the latest product state.

For frontend development, run the API on port 8765 and Vite on port 5173:

```powershell
uv run model-iteration-ui --home .\.model-iteration-ui --backend fake --port 8765 --no-browser
cd frontend
npm ci
npm run dev
```

Build the production assets with `npm run build`. Run the browser workflow test with `npm run test:e2e`; it uses an installed Chrome and starts the production server on port 8771 with an isolated test state directory.

## Product tools

The `model-iteration-mcp` entry serves these tools over MCP stdio.

| Tool | Effect |
|---|---|
| `model_project_create` | Copies a bounded source directory into an immutable initial revision. It does not create a baseline. |
| `model_inspect` | Materializes a revision in a clean session and reads model structure through the backend. |
| `model_change_propose` | Records one parameter change as `awaiting_approval`. It does not touch a model. |
| `model_change_apply` | Applies an approved change in a disposable copy and returns a content-addressed candidate revision. |
| `model_verify` | Runs verification in a fresh session and stores evidence. `request_id` makes retries idempotent. |
| `model_promote` | Switches the baseline to a revision with passing evidence. |
| `model_rollback` | Switches the baseline to another revision with passing evidence and records a rollback. |
| `model_state_get` | Returns the persisted projects, revisions, changes, evidence, and promotions. |
| `model_capabilities_list` | Lists the tools exposed by the configured backend. |

## Connect Codex

Configure Codex to start the product over MCP stdio. Use absolute paths on the machine that owns the MATLAB license.

```toml
[mcp_servers.matlab_model_iteration]
command = "uv"
args = [
  "--directory", "D:\\work\\matlab_mcp_demo",
  "run", "model-iteration-mcp",
  "--home", "D:\\work\\model-iteration",
  "--backend", "matlab",
  "--matlab-mcp-server", "D:\\tools\\matlab-mcp-server-windows-x64.exe",
  "--matlab-mcp-arg=--extension-file=D:\\toolkits\\simulink\\tools\\tools.json",
]
env_vars = ["WINDIR"]
```

Use `DISPLAY` instead of `WINDIR` on Linux. Replace `--backend matlab` with `--backend fake` to exercise the product MCP surface without MATLAB.

## Architecture

```text
Codex or another MCP client
            |
      MCP over stdio
            |
MATLAB Model Iteration
  ProductService owns every state transition.
  SQLite stores one validated product-state document.
  Content-addressed files store immutable model revisions and evidence outputs.
  Disposable directories isolate backend writes and failed retries.
            |
      MCP over stdio
            |
Official MATLAB MCP Server and MATLAB/Simulink
```

The product owns iteration state, approval state, hashes, verification evidence, promotion, and rollback. MATLAB and Simulink own model semantics. A failed backend call can leave a disposable copy incomplete, but it cannot change an existing revision or baseline.

The research evidence and product decisions remain in [the product map](.scratch/matlab-model-iteration/map.md), [the glossary](GLOSSARY.md), and [the research reports](docs/research).

## Use the MATLAB backend

The real backend requires a customer-supplied MATLAB installation, Simulink, the official MATLAB MCP Server, and the Simulink Agentic Toolkit tools. The product does not bundle or redistribute those programs. Keep the official server executable outside the repository or under the ignored `.tools` directory.

Start the product MCP server with the real adapter.

```powershell
uv run model-iteration-mcp `
  --home D:\work\model-iteration `
  --backend matlab `
  --matlab-mcp-server D:\tools\matlab-mcp-server-windows-x64.exe `
  --matlab-mcp-arg=--extension-file=D:\toolkits\simulink\tools\tools.json
```

The adapter always passes `--matlab-session-mode=new` and rejects attempts to use another session mode. Each inspect, change, or verification starts an independent official server process, so verification cannot reuse variables from a previous edit session. MATLAB and Simulink must be on `PATH`. When Codex starts the product, forward `WINDIR` on Windows or `DISPLAY` on Linux as the official server documentation requires.

The MATLAB adapter uses `model_overview` for inspection and `model_check` plus a fixed MATLAB script for verification. The fixed script updates the model, runs `sim`, saves `simulation-output.mat`, and emits a success sentinel. The product accepts verification only when the sentinel and MAT artifact exist. It stores the raw `model_check` and toolbox reports, but the first release does not turn those text reports into a complete structural pass or fail model.

## Current boundaries

- The behavior suite covers the product service, SQLite state, immutable artifacts, retries, promotion, rollback, product MCP stdio, and the MATLAB MCP client protocol.

  The development host has no MATLAB executable. A real `save_system`, update, and `sim` run remains unverified until it runs on an authorized MATLAB and Simulink host.
- The first slice accepts `.slx` models and one structured parameter change. Model creation, block operations, tests, data dictionaries, and arbitrary MCP tool forwarding are later work.
- The workbench displays only model facts returned by the backend. The current MATLAB adapter returns overview text, while the fake backend exposes a synthetic parameter table. The UI does not fabricate a Simulink topology graph.
- A source snapshot accepts at most 10,000 files, 512 MiB per file, and 4 GiB in total. Autosave files, editor backups, dependency caches, and version-control directories are excluded.
- `model_project_create` snapshots every remaining file under `source_directory`. Keep the model, its scripts, and its data in a dedicated bundle directory. Do not use a repository root that contains credentials or unrelated data.
- Local CLI approval prevents self-approval through product MCP tools. It is not authenticated human identity. Keep Codex approvals enabled until an OS or remote-identity approval channel exists.
- State is local and single-user. Do not share one product home or one official MATLAB MCP Server between users.
