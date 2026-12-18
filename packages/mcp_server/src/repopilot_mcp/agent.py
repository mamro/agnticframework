"""RepoPilot v1: the M1 loop, but the tools now come from an MCP server.

The agent no longer imports its tools. It connects, asks the server what tools exist,
and forwards each tool call over MCP. Swap the server and the agent gets new skills.

    uv run python -m repopilot_mcp.agent 2
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys

from agentic_core.agent import AgentError, Triage
from agentic_core.models import MissingKeyError
from agentic_core.settings import Settings, get_settings
from agentic_core.tools import TOOLS
from mcp import Client, StdioServerParameters

SYSTEM = """You are RepoPilot, a careful triage agent for the ShopLite repo.
1. Read the issue with read_issue.
2. Call recall with a few keywords: earlier runs may have left useful notes.
3. Search the code and read the relevant files.
4. Save one short, reusable lesson with remember (where this kind of bug lives).
5. Call submit_triage once with a label, the files involved and a short fix plan.
Only name files you have read."""

# Least privilege: the model may read and take notes. Posting stays with the code.
MODEL_TOOLS = {"read_issue", "search_code", "read_file", "recall", "remember"}
SUBMIT = next(t for t in TOOLS if t["name"] == "submit_triage")


def stdio_server() -> StdioServerParameters:
    """Start our MCP server as a subprocess, using the same Python as this process."""
    return StdioServerParameters(command=sys.executable, args=["-m", "repopilot_mcp.server"])


def to_claude_tools(mcp_tools) -> list[dict]:
    """MCP tool listing -> Anthropic tool schemas. Same three fields, new casing."""
    tools = [
        {"name": t.name, "description": t.description or "", "input_schema": t.input_schema}
        for t in mcp_tools
        if t.name in MODEL_TOOLS
    ]
    return [*tools, SUBMIT]


async def call_mcp(session: Client, name: str, args: dict) -> dict:
    """Run one tool over MCP and wrap the answer as a tool_result body."""
    result = await session.call_tool(name, args)
    text = "\n".join(c.text for c in result.content if c.type == "text")
    return {"content": text, "is_error": result.is_error}


async def run_agent(
    number: int, *, server=None, client=None, settings: Settings | None = None, max_steps=12
) -> Triage:
    settings = settings or get_settings()
    if client is None:
        import anthropic

        if not settings.api_key("anthropic"):
            raise MissingKeyError("Set ANTHROPIC_API_KEY in .env to run RepoPilot.")
        client = anthropic.AsyncAnthropic(api_key=settings.api_key("anthropic"))

    async with Client(server or stdio_server()) as session:
        try:
            return await triage_loop(session, client, settings.anthropic_model, number, max_steps)
        except AgentError as exc:
            error = exc  # re-raised outside the MCP context, so callers see a plain AgentError
    raise error


async def triage_loop(session: Client, client, model: str, number: int, max_steps: int) -> Triage:
    """The M1 loop, unchanged except for where tools come from and where calls go."""
    tools = to_claude_tools((await session.list_tools()).tools)
    messages = [{"role": "user", "content": f"Triage issue #{number}."}]
    trace: list[str] = []

    for step in range(1, max_steps + 1):
        response = await client.messages.create(
            model=model,
            max_tokens=16000,
            system=SYSTEM,
            tools=tools,
            messages=messages,
        )
        if response.stop_reason == "refusal":
            raise AgentError("The model declined this issue.")
        if response.stop_reason == "max_tokens":
            raise AgentError("The reply hit max_tokens before finishing. Raise the limit.")
        messages.append({"role": "assistant", "content": response.content})

        calls = [b for b in response.content if b.type == "tool_use"]
        if not calls:
            raise AgentError("The model stopped without calling submit_triage.")

        results = []
        for call in calls:
            trace.append(f"{step}. {call.name}({json.dumps(call.input)})")
            if call.name == "submit_triage":
                args = call.input
                return Triage(args["label"], args["files"], args["plan"], step, trace)
            if call.name not in MODEL_TOOLS:
                body = {"content": f"Tool {call.name} is not allowed.", "is_error": True}
            else:
                body = await call_mcp(session, call.name, call.input)
            results.append({"type": "tool_result", "tool_use_id": call.id, **body})
        # All results for this turn go back in ONE user message.
        messages.append({"role": "user", "content": results})

    raise AgentError(f"No triage after {max_steps} steps.")


async def post_triage(number: int, triage: Triage, server=None) -> str:
    """The code, not the model, posts the result: a human-approved write."""
    files = ", ".join(triage.files)
    body = f"**RepoPilot triage**: {triage.label}\n\nFiles: {files}\n\n{triage.plan}"
    async with Client(server or stdio_server()) as session:
        result = await call_mcp(session, "post_comment", {"number": number, "body": body})
    if result["is_error"]:
        raise AgentError(f"Posting failed: {result['content']}")
    return result["content"]


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Triage a sample issue through MCP.")
    parser.add_argument("number", type=int, help="issue number in sample_repo/issues.json")
    parser.add_argument("--post", action="store_true", help="save the triage as a comment")
    args = parser.parse_args(argv)

    try:
        triage = asyncio.run(run_agent(args.number))
    except (AgentError, MissingKeyError) as exc:
        print(f"RepoPilot stopped: {exc}")
        return 1
    print("\n".join(triage.trace))
    print(f"\nlabel: {triage.label}\nfiles: {', '.join(triage.files)}\nplan:\n{triage.plan}")
    if args.post:
        try:
            print(asyncio.run(post_triage(args.number, triage)))
        except AgentError as exc:
            print(f"RepoPilot stopped: {exc}")
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
