"""RepoPilot v0: an agent from first principles. No framework, just a loop.

    model -> tool calls -> run tools -> results back to the model -> repeat

`uv run repopilot 1` triages issue 1 from sample_repo/issues.json.
"""

from __future__ import annotations

import argparse
import json
from dataclasses import dataclass, field

from agentic_core.models import MissingKeyError
from agentic_core.settings import Settings, get_settings
from agentic_core.tools import SAMPLE_REPO, TOOLS, run_tool

SYSTEM = """You are RepoPilot, a careful triage agent for the ShopLite repo.
Given a GitHub issue: search the code, read the relevant files, then call
submit_triage once with a label, the files involved and a short fix plan.
Only name files you have read. If the issue is a feature request, say where
the change would go."""


@dataclass
class Triage:
    label: str
    files: list[str]
    plan: str
    steps: int = 0
    trace: list[str] = field(default_factory=list)


class AgentError(RuntimeError):
    """The agent stopped without submitting a triage."""


def run_agent(issue: dict, *, client=None, settings: Settings | None = None, max_steps=10):
    settings = settings or get_settings()
    if client is None:
        import anthropic

        if not settings.api_key("anthropic"):
            raise MissingKeyError("Set ANTHROPIC_API_KEY in .env to run RepoPilot.")

        client = anthropic.Anthropic(api_key=settings.api_key("anthropic"))

    messages = [
        {
            "role": "user",
            "content": f"Issue #{issue['number']}: {issue['title']}\n\n{issue['body']}",
        }
    ]
    trace: list[str] = []

    for step in range(1, max_steps + 1):
        response = client.messages.create(
            model=settings.anthropic_model,
            max_tokens=16000,
            system=SYSTEM,
            tools=TOOLS,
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
            results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": call.id,
                    "content": run_tool(call.name, call.input),
                }
            )
        # All results for this turn go back in ONE user message.
        messages.append({"role": "user", "content": results})

    raise AgentError(f"No triage after {max_steps} steps.")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="repopilot", description="Triage a sample issue.")
    parser.add_argument("number", type=int, help="issue number in sample_repo/issues.json")
    args = parser.parse_args(argv)

    issues = json.loads((SAMPLE_REPO / "issues.json").read_text())
    issue = next(i for i in issues if i["number"] == args.number)
    try:
        triage = run_agent(issue)
    except (AgentError, MissingKeyError) as exc:
        print(f"RepoPilot stopped: {exc}")
        return 1
    print("\n".join(triage.trace))
    print(f"\nlabel: {triage.label}\nfiles: {', '.join(triage.files)}\nplan:\n{triage.plan}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
