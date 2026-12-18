import asyncio
from types import SimpleNamespace as NS

import pytest
from agentic_core.agent import AgentError
from agentic_core.settings import Settings
from repopilot_mcp.agent import post_triage, run_agent, to_claude_tools
from repopilot_mcp.server import build_server


def tool_use(id, name, input):
    return NS(type="tool_use", id=id, name=name, input=input)


def turn(*calls):
    return NS(stop_reason="tool_use", content=list(calls))


class ScriptedClient:
    """Stands in for anthropic.AsyncAnthropic: replays canned responses, records requests."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []
        self.messages = self

    async def create(self, **kwargs):
        self.requests.append(kwargs)
        return self.responses.pop(0)


def settings():
    return Settings(_env_file=None, anthropic_api_key="test")


def run(client, server, **kw):
    return asyncio.run(run_agent(1, server=server, client=client, settings=settings(), **kw))


def test_tools_come_from_the_server_and_post_comment_is_withheld(tmp_path):
    client = ScriptedClient(NS(stop_reason="end_turn", content=[]))
    with pytest.raises(AgentError):
        run(client, build_server(state_dir=tmp_path))
    names = [t["name"] for t in client.requests[0]["tools"]]
    assert "read_issue" in names and "recall" in names and names[-1] == "submit_triage"
    assert "post_comment" not in names


def test_loop_calls_tools_over_mcp_and_remembers(tmp_path):
    server = build_server(state_dir=tmp_path)
    submit = {"label": "bug", "files": ["shop/auth.py"], "plan": "Add safari."}
    client = ScriptedClient(
        turn(tool_use("t1", "read_issue", {"number": 1})),
        turn(
            tool_use("t2", "read_file", {"path": "shop/auth.py"}),
            tool_use("t3", "remember", {"note": "Browser bugs live in shop/auth.py"}),
        ),
        turn(tool_use("t4", "submit_triage", submit)),
    )
    triage = run(client, server)

    assert triage.label == "bug" and triage.steps == 3
    results = client.requests[-1]["messages"][-2]["content"]
    assert [r["tool_use_id"] for r in results] == ["t2", "t3"]  # both in ONE user message
    assert "SUPPORTED_BROWSERS" in results[0]["content"] and not results[0]["is_error"]
    assert "Browser bugs" in (tmp_path / "memory.json").read_text()


def test_blocked_tool_is_refused_without_reaching_the_server(tmp_path):
    client = ScriptedClient(
        turn(tool_use("t1", "post_comment", {"number": 1, "body": "spam"})),
        turn(tool_use("t2", "submit_triage", {"label": "bug", "files": [], "plan": "x"})),
    )
    run(client, build_server(state_dir=tmp_path))
    refused = client.requests[-1]["messages"][-2]["content"][0]
    assert refused["is_error"] and "not allowed" in refused["content"]
    assert not (tmp_path / "comments.json").exists()


def test_post_triage_writes_through_the_server(tmp_path):
    from agentic_core.agent import Triage

    server = build_server(state_dir=tmp_path)
    triage = Triage("bug", ["shop/cart.py"], "Divide by 100, not 10.")
    assert "issue #2" in asyncio.run(post_triage(2, triage, server=server))
    assert "shop/cart.py" in (tmp_path / "comments.json").read_text()


def test_to_claude_tools_renames_the_schema_field():
    listing = [NS(name="read_file", description="Read.", input_schema={"type": "object"})]
    assert to_claude_tools(listing)[0] == {
        "name": "read_file",
        "description": "Read.",
        "input_schema": {"type": "object"},
    }


@pytest.mark.live
def test_live_triage_over_mcp(tmp_path):
    s = Settings()
    if not s.api_key("anthropic"):
        pytest.skip("no anthropic key")
    triage = asyncio.run(run_agent(2, server=build_server(state_dir=tmp_path), settings=s))
    assert triage.label == "bug" and any("cart" in f for f in triage.files)


def test_failed_post_is_an_error(tmp_path):
    from agentic_core.agent import Triage

    (tmp_path / "comments.json").mkdir()  # a folder where the file should be: the write fails
    with pytest.raises(AgentError, match="Posting failed"):
        asyncio.run(post_triage(2, Triage("bug", [], "x"), server=build_server(state_dir=tmp_path)))
