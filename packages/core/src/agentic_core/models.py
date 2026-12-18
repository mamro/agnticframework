"""A deliberately small model client: one `ask()` call, three providers.

Each framework module uses its own framework's model integration. This client is for
the from-scratch labs (M1-M3), quick experiments, and the setup check. It uses each
provider's official SDK directly, so you can see exactly what goes over the wire.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from agentic_core.settings import Provider, Settings, get_settings

# Claude models that support server-side refusal fallbacks (Haiku does not).
FALLBACK_MODELS = {
    "claude-fable-5-2",
    "claude-fable-5-1",
    "claude-opus-5-5",
    "claude-opus-5",
    "claude-sonnet-5-5",
}


class MissingKeyError(RuntimeError):
    """Raised when a provider is used without an API key in .env."""


class RefusalError(RuntimeError):
    """Raised when the model declines the request."""


@dataclass
class ModelClient:
    settings: Settings = field(default_factory=get_settings)

    def ask(
        self,
        prompt: str,
        *,
        provider: Provider | None = None,
        system: str | None = None,
        max_tokens: int = 16000,
    ) -> str:
        """Send one user message and return the model's text reply."""
        provider = provider or self.settings.default_provider
        key = self.settings.api_key(provider)
        if not key:
            raise MissingKeyError(
                f"No API key for '{provider}'. Set {provider.upper()}_API_KEY in .env"
            )
        model = self.settings.model(provider)
        handler = {
            "anthropic": _ask_anthropic,
            "openai": _ask_openai,
            "gemini": _ask_gemini,
        }[provider]
        return handler(key, model, prompt, system, max_tokens)


def _ask_anthropic(key: str, model: str, prompt: str, system: str | None, max_tokens: int) -> str:
    import anthropic

    client = anthropic.Anthropic(api_key=key)
    kwargs: dict = {}
    if system:
        kwargs["system"] = system
    messages = [{"role": "user", "content": prompt}]
    if model in FALLBACK_MODELS:
        # Server-side fallbacks: if a safety classifier declines, the API retries on a
        # suitable fallback model instead of failing the request.
        response = client.beta.messages.create(
            model=model,
            max_tokens=max_tokens,
            messages=messages,
            betas=["server-side-fallback-2026-07-01"],
            fallbacks="default",
            **kwargs,
        )
    else:
        response = client.messages.create(
            model=model, max_tokens=max_tokens, messages=messages, **kwargs
        )
    if response.stop_reason == "refusal":
        raise RefusalError("The model declined this request.")
    return "".join(block.text for block in response.content if block.type == "text")


def _ask_openai(key: str, model: str, prompt: str, system: str | None, max_tokens: int) -> str:
    import openai

    client = openai.OpenAI(api_key=key)
    response = client.responses.create(
        model=model,
        input=prompt,
        instructions=system,
        max_output_tokens=max_tokens,
    )
    return response.output_text


def _ask_gemini(key: str, model: str, prompt: str, system: str | None, max_tokens: int) -> str:
    from google import genai
    from google.genai import types

    client = genai.Client(api_key=key)
    response = client.models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(system_instruction=system, max_output_tokens=max_tokens),
    )
    return response.text or ""
