import pytest
from agentic_core.models import MissingKeyError, ModelClient
from agentic_core.settings import Settings


def _settings(**env) -> Settings:
    return Settings(_env_file=None, **env)


def test_missing_key_is_a_clear_error(monkeypatch):
    for var in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY"):
        monkeypatch.delenv(var, raising=False)
    with pytest.raises(MissingKeyError, match="ANTHROPIC_API_KEY"):
        ModelClient(_settings()).ask("hi")


def test_dispatches_to_chosen_provider(monkeypatch):
    calls = []

    def fake(key, model, prompt, system, max_tokens):
        calls.append((key, model, prompt, system))
        return "pong"

    monkeypatch.setattr("agentic_core.models._ask_gemini", fake)
    client = ModelClient(_settings(gemini_api_key="g-key", gemini_model="gm"))
    assert client.ask("ping", provider="gemini", system="be brief") == "pong"
    assert calls == [("g-key", "gm", "ping", "be brief")]


@pytest.mark.live
@pytest.mark.parametrize("provider", ["anthropic", "openai", "gemini"])
def test_live_round_trip(provider):
    client = ModelClient()
    if not client.settings.api_key(provider):
        pytest.skip(f"no {provider} key")
    assert client.ask("Reply with exactly: ready", provider=provider, max_tokens=2000)
