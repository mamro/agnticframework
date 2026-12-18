import pytest
from agentic_core import check
from agentic_core.settings import Settings


@pytest.fixture
def asked(monkeypatch):
    """Configure all three keys and record which providers get called."""
    settings = Settings(
        _env_file=None,
        anthropic_api_key="a",
        openai_api_key="o",
        gemini_api_key="g",
    )
    calls: list[str] = []

    class FakeClient:
        def __init__(self, _settings):
            pass

        def ask(self, prompt, provider, max_tokens):
            calls.append(provider)
            return "ready"

    monkeypatch.setattr(check, "get_settings", lambda: settings)
    monkeypatch.setattr(check, "ModelClient", FakeClient)
    return calls


def test_checks_every_provider_by_default(asked):
    assert check.main([]) == 0
    assert asked == ["anthropic", "openai", "gemini"]


def test_provider_option_checks_only_that_provider(asked, capsys):
    assert check.main(["--provider", "openai"]) == 0
    assert asked == ["openai"]
    assert "anthropic" not in capsys.readouterr().out


def test_provider_without_key_fails(monkeypatch, capsys):
    settings = Settings(_env_file=None, anthropic_api_key="a")
    monkeypatch.setattr(check, "get_settings", lambda: settings)
    assert check.main(["--provider", "gemini"]) == 1
    assert "GEMINI_API_KEY" in capsys.readouterr().out


def test_unknown_provider_is_rejected():
    with pytest.raises(SystemExit):
        check.main(["--provider", "nope"])
