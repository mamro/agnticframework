"""RepoPilot's tools behind an MCP server.

Any MCP client (our agent, Claude Code, Cursor) can now discover and call them.
Run it over stdio:  uv run python -m repopilot_mcp.server
"""

from __future__ import annotations

import json
from pathlib import Path

from agentic_core import tools
from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

from repopilot_mcp.memory import STATE_DIR, Memory


def build_server(repo: Path = tools.SAMPLE_REPO, state_dir: Path = STATE_DIR) -> MCPServer:
    mcp = MCPServer("repopilot")
    memory = Memory(state_dir / "memory.json")
    outbox = state_dir / "comments.json"

    @mcp.tool()
    def read_issue(number: int) -> str:
        """Read one GitHub issue (title and body) by its number."""
        issues = json.loads((repo / "issues.json").read_text())
        issue = next((i for i in issues if i["number"] == number), None)
        if issue is None:
            raise ToolError(f"No issue #{number}")  # ToolError text reaches the model
        return f"Issue #{number}: {issue['title']}\n\n{issue['body']}"

    @mcp.tool()
    def search_code(query: str) -> str:
        """Search the repo's Python files. Returns matching lines as file:line: text."""
        return tools.search_code(query, root=repo)

    @mcp.tool()
    def read_file(path: str) -> str:
        """Read one file from the repo, with line numbers. Example path: shop/cart.py"""
        try:
            return tools.read_file(path, root=repo)
        except ValueError as exc:  # other exceptions count as crashes: the client sees no detail
            raise ToolError(str(exc)) from exc

    @mcp.tool()
    def post_comment(number: int, body: str) -> str:
        """Post a comment on an issue. (Course mode: saved to a local outbox, not GitHub.)"""
        comments = json.loads(outbox.read_text()) if outbox.exists() else []
        comments.append({"issue": number, "body": body})
        outbox.parent.mkdir(parents=True, exist_ok=True)
        outbox.write_text(json.dumps(comments, indent=2))
        return f"Comment saved for issue #{number}."

    @mcp.tool()
    def remember(note: str, tags: list[str] | None = None) -> str:
        """Save a short lesson for future runs, e.g. where a kind of bug usually lives."""
        entry = memory.add(note, tags)
        return f"Saved note {entry['id']}."

    @mcp.tool()
    def recall(query: str) -> str:
        """Find notes from earlier runs that match a few keywords."""
        if not len(memory):
            return "No notes yet."
        notes = memory.search(query)
        return "\n".join(f"- {n['note']}" for n in notes) or "No notes match those keywords."

    return mcp


def main() -> None:
    build_server().run(transport="stdio")


if __name__ == "__main__":
    main()
