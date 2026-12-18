import asyncio
import json
import sys

from mcp import Client
from repopilot_mcp.agent import stdio_server
from repopilot_mcp.server import build_server


def call(server, name, args):
    async def go():
        async with Client(server) as session:
            return await session.call_tool(name, args)

    return asyncio.run(go())


def test_server_lists_repopilot_tools(tmp_path):
    async def go():
        async with Client(build_server(state_dir=tmp_path)) as session:
            return {t.name for t in (await session.list_tools()).tools}

    names = asyncio.run(go())
    assert {"read_issue", "search_code", "read_file", "post_comment", "remember", "recall"} <= names


def test_read_issue_and_errors_the_model_can_read(tmp_path):
    server = build_server(state_dir=tmp_path)
    ok = call(server, "read_issue", {"number": 1})
    assert not ok.is_error and "Safari" in ok.content[0].text

    missing = call(server, "read_issue", {"number": 99})
    assert missing.is_error and "No issue #99" in missing.content[0].text

    escape = call(server, "read_file", {"path": "../pyproject.toml"})
    assert escape.is_error and "outside the repo" in escape.content[0].text


def test_memory_round_trip_over_mcp(tmp_path):
    server = build_server(state_dir=tmp_path)
    call(server, "remember", {"note": "Discount maths lives in shop/cart.py", "tags": ["cart"]})
    found = call(server, "recall", {"query": "discount cart"})
    assert "shop/cart.py" in found.content[0].text


def test_post_comment_goes_to_the_local_outbox(tmp_path):
    call(build_server(state_dir=tmp_path), "post_comment", {"number": 2, "body": "Looks like /10."})
    saved = json.loads((tmp_path / "comments.json").read_text())
    assert saved == [{"issue": 2, "body": "Looks like /10."}]


def test_stdio_server_starts_as_a_subprocess():
    params = stdio_server()
    assert params.command == sys.executable

    async def go():
        async with Client(params) as session:
            return await session.call_tool("search_code", {"query": "SUPPORTED_BROWSERS"})

    result = asyncio.run(go())
    assert "shop/auth.py" in result.content[0].text


def test_recall_tells_empty_memory_from_no_match(tmp_path):
    server = build_server(state_dir=tmp_path)
    assert call(server, "recall", {"query": "cart"}).content[0].text == "No notes yet."
    call(server, "remember", {"note": "Discount maths lives in shop/cart.py"})
    assert "No notes match" in call(server, "recall", {"query": "kubernetes"}).content[0].text
