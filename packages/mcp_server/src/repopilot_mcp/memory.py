"""Long-term memory for RepoPilot: notes in a JSON file that outlive one run.

Short-term memory is the message list inside one agent run (the context window).
Long-term memory is this file. The agent decides what to remember and when to recall.
"""

from __future__ import annotations

import json
import re
from datetime import UTC, datetime
from pathlib import Path

from agentic_core.settings import REPO_ROOT

STATE_DIR = REPO_ROOT / ".repopilot"


class Memory:
    def __init__(self, path: Path = STATE_DIR / "memory.json"):
        self.path = path

    def _load(self) -> list[dict]:
        if not self.path.exists():
            return []
        return json.loads(self.path.read_text())

    def add(self, note: str, tags: list[str] | None = None) -> dict:
        notes = self._load()
        entry = {
            "id": len(notes) + 1,
            "note": note,
            "tags": tags or [],
            "at": datetime.now(UTC).isoformat(timespec="seconds"),
        }
        notes.append(entry)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.path.write_text(json.dumps(notes, indent=2))
        return entry

    def search(self, query: str, limit: int = 5) -> list[dict]:
        """Rank notes by how many query words they share (newest first on ties)."""
        words = {w for w in re.findall(r"\w+", query.lower()) if len(w) > 2}
        scored = []
        for entry in self._load():
            text = (entry["note"] + " " + " ".join(entry["tags"])).lower()
            score = sum(w in text for w in words)
            if score:
                scored.append((score, entry["id"], entry))
        scored.sort(key=lambda s: (s[0], s[1]), reverse=True)
        return [entry for _, _, entry in scored[:limit]]

    def __len__(self) -> int:
        return len(self._load())
