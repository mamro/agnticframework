"""`uv run agentic-check`: confirm your keys work by asking each provider one question."""

from __future__ import annotations

import sys

from agentic_core.models import ModelClient
from agentic_core.settings import get_settings

PROMPT = "Reply with exactly: ready"


def main() -> int:
    settings = get_settings()
    client = ModelClient(settings)
    failures = 0
    for provider in ("anthropic", "openai", "gemini"):
        model = settings.model(provider)
        if not settings.api_key(provider):
            print(f"  skip  {provider:<9} no {provider.upper()}_API_KEY in .env")
            continue
        try:
            reply = client.ask(PROMPT, provider=provider, max_tokens=2000).strip()
            print(f"  ok    {provider:<9} {model}: {reply[:60]}")
        except Exception as exc:  # show any provider error plainly
            failures += 1
            print(f"  FAIL  {provider:<9} {model}: {type(exc).__name__}: {exc}")
    if not settings.configured_providers():
        print("\nNo keys found. Copy .env.example to .env and add at least one key.")
        return 1
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
