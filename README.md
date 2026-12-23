# MATLAB Model Iteration

MATLAB Model Iteration is a local, governed MCP server for evolving Simulink models through the official MATLAB MCP Server.

The first vertical slice is runnable with a deterministic fake backend. It snapshots a model directory into immutable revisions, requires an explicit approval transition before a parameter change, retries failed changes from a clean copy, records verification evidence, promotes only verified revisions, and switches the baseline through rollback.

## Run the vertical slice

Install the locked Python 3.12 environment and run the complete fake-backend loop.

```powershell
uv sync --python 3.12
uv run model-iteration demo --home .\.model-iteration-demo
```

The JSON result includes the initial revision, approved change operation, candidate revision, passing verification, promotion, and final rollback target. The fake backend uses a text fixture named `mini.slx`. It proves the product state machine and MCP transport. It does not run Simulink.

Run the behavior tests with:

```powershell
uv run pytest
```

## Product tools

The `model-iteration-mcp` entry serves these tools over MCP stdio.

| Tool | Effect |
|---|---|
| `model_project_create` | Copies a bounded source directory into an immutable initial revision. It does not create a baseline. |
| `model_inspect` | Materializes a revision in a clean session and reads model structure through the backend. |
| `model_change_propose` | Records one parameter change as `awaiting_approval`. It does not touch a model. |
| `model_change_approve` | Moves an awaiting request to `approved`. |
| `model_change_apply` | Applies an approved change in a disposable copy and returns a content-addressed candidate revision. |
| `model_verify` | Runs verification in a fresh session and stores evidence. `request_id` makes retries idempotent. |
| `model_promote` | Switches the baseline to a revision with passing evidence. |
| `model_rollback` | Switches the baseline to another revision with passing evidence and records a rollback. |
| `model_state_get` | Returns the persisted projects, revisions, changes, evidence, and promotions. |
| `model_capabilities_list` | Lists the tools exposed by the configured backend. |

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

The adapter forces `--matlab-session-mode=new` unless you explicitly pass a session mode. Each inspect, change, or verification starts an independent official server process, so verification cannot reuse variables from a previous edit session. MATLAB and Simulink must be on `PATH`. When Codex starts the product, forward `WINDIR` on Windows or `DISPLAY` on Linux as the official server documentation requires.

The MATLAB adapter uses `model_overview` for inspection and `model_check` plus a fixed MATLAB script for verification. The fixed script updates the model, runs `sim`, saves `simulation-output.mat`, and emits a success sentinel. The product accepts verification only when the sentinel and MAT artifact exist. It stores the raw `model_check` and toolbox reports, but the first release does not turn those text reports into a complete structural pass or fail model.

## Current boundaries

- The behavior suite covers the product service, SQLite state, immutable artifacts, retries, promotion, rollback, product MCP stdio, and the MATLAB MCP client protocol.

  The development host has no MATLAB executable. A real `save_system`, update, and `sim` run remains unverified until it runs on an authorized MATLAB and Simulink host.
- The first slice accepts `.slx` models and one structured parameter change. Model creation, block operations, tests, data dictionaries, and arbitrary MCP tool forwarding are later work.
- `model_change_approve` is a separate product state transition. A client can still call it through MCP, so this transition is not independent proof that a human approved the change. Keep Codex approvals enabled until an authenticated out-of-band approval channel exists.
- State is local and single-user. Do not share one product home or one official MATLAB MCP Server between users.
