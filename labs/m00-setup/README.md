# Lab M0: Set up your agent workbench

**Goal:** a working repo where one command talks to Claude, GPT and Gemini.
**Time:** about 45 minutes.

## 1. Install the tools
- [uv](https://docs.astral.sh/uv/getting-started/installation/)
- [Cursor](https://cursor.com)
- [Claude Code](https://code.claude.com/docs) and sign in with your Claude Pro account: `claude`

## 2. Get the repo and install
```bash
git clone https://github.com/mamro/agnticframework
cd agnticframework
git switch -c lab/m00   # your own work branch, off main
uv sync
```
`main` is always the latest course code. Tags such as `m00` are read-only snapshots of the repo at the end of each module; look at them, don't commit to them.

## 3. Add your API keys
```bash
cp .env.example .env
```
Fill in `ANTHROPIC_API_KEY`, `OPENAI_API_KEY` and `GEMINI_API_KEY`. `.env` is git-ignored.

## 4. Check your setup
```bash
uv run agentic-check
```
Expected: one `ok` line per provider whose key you added.

> **If `uv run <tool>` fails with a permission error**, run the same module through Python instead. This works for every command in the course:
> ```bash
> uv run python -m agentic_core.check   # instead of uv run agentic-check
> uv run python -m pytest               # instead of uv run pytest
> uv run python -m ruff check .         # instead of uv run ruff check .
> ```

## 5. Run the tests
```bash
uv run pytest            # free, offline
uv run pytest -m live    # calls each provider once
```

## 6. Your first Claude Code task
Open the repo in Cursor, start `claude` in the terminal, and ask:
> Add a `--json` flag to `agentic-check` that prints one JSON object per provider
> (provider, model, status, reply) instead of the text lines. Add a test.

Review the diff before accepting it. You'll do this a lot more in M12.

## Checkpoint
- [ ] `uv run agentic-check` prints `ok` for each provider
- [ ] `uv run pytest` passes
- [ ] You understand where settings come from (`packages/core/src/agentic_core/settings.py`)
