"""RepoPilot's first tools: plain Python functions over the sample repo.

Each tool is a function plus a JSON schema that tells the model how to call it.
In M2 these move behind an MCP server; the functions stay the same.
"""

from __future__ import annotations

from pathlib import Path

from agentic_core.settings import REPO_ROOT

SAMPLE_REPO = REPO_ROOT / "sample_repo"


def _safe_path(root: Path, path: str) -> Path:
    """Resolve `path` inside `root`, refusing anything that escapes it."""
    full = (root / path).resolve()
    if not full.is_relative_to(root.resolve()):
        raise ValueError(f"Path outside the repo: {path}")
    return full


def search_code(query: str, root: Path = SAMPLE_REPO) -> str:
    """Return `file:line: text` for every line containing `query` (case-insensitive)."""
    hits = []
    for file in sorted(root.rglob("*.py")):
        for n, line in enumerate(file.read_text().splitlines(), start=1):
            if query.lower() in line.lower():
                hits.append(f"{file.relative_to(root).as_posix()}:{n}: {line.strip()}")
    return "\n".join(hits[:30]) or "No matches."


def read_file(path: str, root: Path = SAMPLE_REPO) -> str:
    """Return a file's text with line numbers."""
    full = _safe_path(root, path)
    if not full.is_file():
        return f"No such file: {path}"
    lines = full.read_text().splitlines()
    return "\n".join(f"{n:>4}  {line}" for n, line in enumerate(lines, start=1))


TOOLS = [
    {
        "name": "search_code",
        "description": "Search the repo's Python files for a word or phrase. "
        "Returns matching lines as file:line: text.",
        "input_schema": {
            "type": "object",
            "properties": {"query": {"type": "string", "description": "Text to look for"}},
            "required": ["query"],
        },
    },
    {
        "name": "read_file",
        "description": "Read one file from the repo, with line numbers.",
        "input_schema": {
            "type": "object",
            "properties": {"path": {"type": "string", "description": "e.g. shop/cart.py"}},
            "required": ["path"],
        },
    },
    {
        "name": "submit_triage",
        "description": "Submit the final triage. Call this exactly once, when you are done.",
        "input_schema": {
            "type": "object",
            "properties": {
                "label": {"type": "string", "enum": ["bug", "feature", "question"]},
                "files": {"type": "array", "items": {"type": "string"}},
                "plan": {"type": "string", "description": "A short fix plan, 1-5 steps"},
            },
            "required": ["label", "files", "plan"],
        },
    },
]

HANDLERS = {"search_code": search_code, "read_file": read_file}


def run_tool(name: str, args: dict) -> str:
    """Run one tool call. Errors come back as text, so the model can recover."""
    try:
        return HANDLERS[name](**args)
    except Exception as exc:
        return f"Error: {type(exc).__name__}: {exc}"
