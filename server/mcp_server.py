"""MCP entry point for SafeAction MCP.

Run from the project root with:
    python -m server.mcp_server
The server uses stdio transport so MCP clients can launch it as a subprocess.
"""
from mcp.server.fastmcp import FastMCP

from database.db import create_request, get_request, list_requests
from approval.validators import validate_issue

mcp = FastMCP("SafeAction MCP")


@mcp.tool()
def request_github_issue(title: str, body: str = "") -> dict:
    """Request creation of a GitHub issue. A human must approve it in the dashboard.

    The repository is configured by GITHUB_REPOSITORY in the server environment.
    This tool NEVER creates the issue directly.
    """
    clean_title, clean_body = validate_issue(title, body)
    request_id = create_request(
        tool_name="create_github_issue",
        arguments={"title": clean_title, "body": clean_body},
        risk="HIGH",
    )
    return {
        "request_id": request_id,
        "status": "pending",
        "risk": "HIGH",
        "message": "Request saved. A human must approve it in the SafeAction dashboard before execution.",
    }


@mcp.tool()
def get_request_status(request_id: str) -> dict:
    """Check the status of a previously submitted action request."""
    request = get_request(request_id)
    if request is None:
        return {"error": "Request not found", "request_id": request_id}
    return {
        "request_id": request["id"],
        "tool_name": request["tool_name"],
        "status": request["status"],
        "risk": request["risk"],
        "created_at": request["created_at"],
        "result": request["result"],
    }


@mcp.tool()
def list_recent_requests(limit: int = 10) -> list[dict]:
    """List recent action requests and their statuses."""
    safe_limit = max(1, min(int(limit), 50))
    return [
        {
            "request_id": item["id"],
            "tool_name": item["tool_name"],
            "status": item["status"],
            "risk": item["risk"],
            "created_at": item["created_at"],
        }
        for item in list_requests(limit=safe_limit)
    ]


if __name__ == "__main__":
    mcp.run(transport="stdio")
