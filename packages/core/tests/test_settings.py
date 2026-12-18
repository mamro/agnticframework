from agentic_core.settings import Settings


def test_defaults_without_keys(monkeypatch):
    for var in ("ANTHROPIC_API_KEY", "OPENAI_API_KEY", "GEMINI_API_KEY", "DEFAULT_PROVIDER"):
        monkeypatch.delenv(var, raising=False)
    s = Settings(_env_file=None)
    assert s.default_provider == "anthropic"
    assert s.configured_providers() == []
    assert s.model("anthropic") == "claude-haiku-5-5"


def test_reads_keys_from_env(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-custom")
    s = Settings(_env_file=None)
    assert s.api_key("openai") == "sk-test"
    assert "openai" in s.configured_providers()
    assert s.model("gemini") == "gemini-custom"


def test_key_is_hidden_in_repr(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-secret-value")
    assert "sk-secret-value" not in repr(Settings(_env_file=None))
