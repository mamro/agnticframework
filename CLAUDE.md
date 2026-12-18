# Course repo conventions

This is the code for the "Agentic Frameworks & Software Factory" course. It is built
one module at a time; each module ends in a git tag (m00 ... m14).

## Commands
- Install: `uv sync`
- Tests (no API calls): `uv run pytest`
- Live tests (spend real tokens): `uv run pytest -m live`
- Lint and format: `uv run ruff check . && uv run ruff format .`
- Check API keys: `uv run agentic-check`
- If a `uv run <script>` call fails with a permission error on this machine, use `uv run python -m <module>` instead (e.g. `uv run python -m pytest`, `uv run python -m agentic_core.check`).

## Layout
- `packages/` holds shared code (core client, MCP server, evals). Every framework module imports from here.
- `frameworks/<name>/` is one uv workspace member per framework. Keep framework deps out of `packages/`.
- `labs/mNN-*/README.md` is the lab guide for each module.
- `sample_repo/` is ShopLite, RepoPilot's practice target. Its bugs are planted on purpose: never fix them in `main`.

## Rules
- Python 3.12+, type hints, small functions. Keep lab code short and readable: it is teaching material.
- Never hard-code or commit API keys. Settings come from `.env` via `agentic_core.settings`.
- Any test that calls a real model gets `@pytest.mark.live`; the default test run must stay free and offline.
- Add a dependency with `uv add --package <member> <dep>`, never pip.
