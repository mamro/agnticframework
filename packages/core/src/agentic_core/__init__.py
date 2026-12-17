"""Shared building blocks for the course: settings and a small multi-provider model client."""

from agentic_core.models import ModelClient
from agentic_core.settings import Provider, Settings, get_settings

__all__ = ["ModelClient", "Provider", "Settings", "get_settings"]
