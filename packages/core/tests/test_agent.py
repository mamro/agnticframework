from types import SimpleNamespace as NS

import pytest
from agentic_core.agent import AgentError, run_agent
from agentic_core.settings import Settings

ISSUE = {"number": 1, "title": "Login fails on Safari", "body": "Unsupported browser."}


def tool_use(id, name, input):
    return NS(type="tool_use", id=id, name=name, input=input)


class ScriptedClient:
    """Stands in for anthropic.Anthropic: replays canned responses, records requests."""

    def __init__(self, *responses):
        self.responses = list(responses)
        self.requests = []
        self.messages = self

    def create(self, **kwargs):
        self.requests.append(kwargs)
        return self.responses.pop(0)


def settings():
    return Settings(_env_file=None, anthropic_api_key="test")


def test_loop_runs_tools_then_submits():
    client = ScriptedClient(
        NS(stop_reason="tool_use", content=[tool_use("t1", "search_code", {"query": "safari"})]),
        NS(stop_reason="tool_use", content=[tool_use("t2", "read_file", {"path": "shop/auth.py"})]),
        NS(
            stop_reason="tool_use",
            content=[
                tool_use(
                    "t3",
                    "submit_triage",
                    {"label": "bug", "files": ["shop/auth.py"], "plan": "Add safari."},
                )
            ],
        ),
    )
    triage = run_agent(ISSUE, client=client, settings=settings())

    assert triage.label == "bug" and triage.files == ["shop/auth.py"] and triage.steps == 3
    # The read_file result went back with the matching tool_use_id.
    # (messages[-1] is the final assistant turn; the results sit just before it.)
    last = client.requests[-1]["messages"][-2]["content"][0]
    assert last["tool_use_id"] == "t2" and "SUPPORTED_BROWSERS" in last["content"]


def test_stopping_without_submit_is_an_error():
    client = ScriptedClient(NS(stop_reason="end_turn", content=[NS(type="text", text="Done!")]))
    with pytest.raises(AgentError, match="without calling submit_triage"):
        run_agent(ISSUE, client=client, settings=settings())


def test_truncated_reply_is_reported_not_mistaken_for_a_stop():
    client = ScriptedClient(NS(stop_reason="max_tokens", content=[]))
    with pytest.raises(AgentError, match="max_tokens"):
        run_agent(ISSUE, client=client, settings=settings())


def test_max_steps_guard():
    loop = NS(stop_reason="tool_use", content=[tool_use("t", "search_code", {"query": "x"})])
    client = ScriptedClient(*[loop] * 3)
    with pytest.raises(AgentError, match="No triage after 3 steps"):
        run_agent(ISSUE, client=client, settings=settings(), max_steps=3)


@pytest.mark.live
def test_live_triage_of_the_safari_bug():
    s = Settings()
    if not s.api_key("anthropic"):
        pytest.skip("no anthropic key")
    triage = run_agent(ISSUE, settings=s)
    assert triage.label == "bug"
    assert "shop/auth.py" in triage.files
