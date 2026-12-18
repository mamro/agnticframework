# Lab M1: Build an agent from first principles

**Goal:** RepoPilot v0, a triage agent in about 100 lines of plain Python. No framework.
**Time:** about 60 minutes. **Cost:** a few cents with the default Haiku model.

> On Windows, if `uv run <tool>` says "Access denied", use the `uv run python -m ...`
> form shown below. It is the course standard from here on.

## 1. Get the code
```bash
git switch main && git pull
git switch -c lab/m01
uv sync
```

## 2. Meet the practice repo
`sample_repo/` is ShopLite, a tiny shop with planted bugs, and `sample_repo/issues.json`
holds three issues. Read `shop/auth.py` and `shop/cart.py`. Can you spot the two bugs?

## 3. Read the tools
Open `packages/core/src/agentic_core/tools.py`. Each tool is a Python function plus a JSON
schema. `submit_triage` has no function: when the model calls it, the agent is done.
```bash
uv run python -m pytest packages/core/tests/test_tools.py
```

## 4. Read the loop
Open `packages/core/src/agentic_core/agent.py` and find the four moves:
1. send the messages and tools to the model
2. append the model's reply (with its `tool_use` blocks)
3. run each tool and collect a `tool_result` per call, matched by `tool_use_id`
4. send all results back in **one** user message, then repeat

The loop ends when the model calls `submit_triage`, or after `max_steps`.

## 5. Run it
```bash
uv run python -m agentic_core.agent 1     # Login fails on Safari
uv run python -m agentic_core.agent 2     # Cart total is wrong
uv run python -m agentic_core.agent 3     # Add a dark mode
```
Read the trace. Which tools did it call, in what order? Did it name the right file?

## 6. Test without spending tokens
`packages/core/tests/test_agent.py` replaces the API client with a scripted fake, so the
loop is tested offline. Run the live test once to see the real thing:
```bash
uv run python -m pytest packages/core/tests/test_agent.py
uv run python -m pytest -m live packages/core/tests/test_agent.py
```

## 7. Extend it (with Claude Code)
Pick one, ask Claude Code, and review the diff:
- Add a `list_files` tool that lists the repo's files. Does the agent need fewer steps?
- Print the token usage (`response.usage`) per step and the total at the end.
- Run issue 2 with `ANTHROPIC_MODEL=claude-sonnet-5-5`. Compare steps and answer quality.

## Checkpoint
- [ ] `uv run python -m pytest` passes
- [ ] RepoPilot labels issues 1 and 2 as bugs and names the right file
- [ ] You can explain why tool results are matched by `tool_use_id`
