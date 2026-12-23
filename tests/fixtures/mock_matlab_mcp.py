from mcp.server.mcpserver import MCPServer

server = MCPServer(name="mock-matlab-mcp")


@server.tool()
def model_overview(model: str = "", scope: str = "root", detail: str = "full") -> str:
    """Return a fixed model overview for protocol tests."""
    return f"overview:{model}:{scope}:{detail}"


@server.tool()
def evaluate_matlab_code(code: str, project_path: str = "") -> str:
    """Return a fixed sentinel for protocol tests."""
    return "mock evaluation"


if __name__ == "__main__":
    server.run(transport="stdio")
