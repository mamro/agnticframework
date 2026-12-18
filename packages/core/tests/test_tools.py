import pytest
from agentic_core.tools import read_file, run_tool, search_code


def test_search_finds_the_browser_list():
    assert "shop/auth.py:3:" in search_code("SUPPORTED_BROWSERS")


def test_search_with_no_match():
    assert search_code("no-such-text-anywhere") == "No matches."


def test_read_file_numbers_lines():
    assert read_file("shop/cart.py").splitlines()[0].startswith("   1  ")


def test_read_file_refuses_paths_outside_the_repo():
    with pytest.raises(ValueError):
        read_file("../.env")


def test_run_tool_turns_errors_into_text():
    assert run_tool("read_file", {"path": "../../etc/passwd"}).startswith("Error:")
