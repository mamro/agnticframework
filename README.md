# Agentic Frameworks & Software Factory

A hands-on course for senior engineers and tech leads. We build one agent,
**RepoPilot** (a GitHub issue triage agent), in every major Python agent framework,
measure each build on the same evals, and then grow it into a small
**software factory**: issue in, reviewed pull request out.

This repo is built step by step. Each module ends with a git tag (`m00` … `m14`),
so you can check out any point of the course.

## Quick start

```bash
# 1. Install uv: https://docs.astral.sh/uv/
# 2. Install everything
uv sync
# 3. Add your keys
cp .env.example .env   # then edit .env
# 4. Check your setup (calls each provider you have a key for)
uv run python -m agentic_core.check
# 5. Run the tests
uv run python -m pytest
```

## Roadmap

| Tag | Module | Adds to the repo |
| --- | --- | --- |
| m00 | Setup and orientation | uv workspace, shared settings and model client, CI |
| m01 | Agents from first principles | `packages/core` mini-agent |
| m02 | Tools, context and memory with MCP | `packages/mcp_server` |
| m03 | Evals and observability | `packages/evals` |
| m04 | LangGraph | `frameworks/langgraph` |
| m05 | CrewAI | `frameworks/crewai` |
| m06 | Microsoft Agent Framework | `frameworks/msaf` |
| m07 | OpenAI Agents SDK | `frameworks/openai_agents` |
| m08 | Claude Agent SDK | `frameworks/claude_sdk` |
| m09 | Google ADK and A2A | `frameworks/adk` |
| m10 | Pydantic AI (+ tour of others) | `frameworks/pydantic_ai` |
| m11 | Choosing a framework | `benchmark/` |
| m12 | Software factory I: spec to code | `specs/`, `.claude/` |
| m13 | Software factory II: the pipeline | `.github/workflows/` agents |
| m14 | Capstone | end-to-end mini factory |

## Layout

```
packages/     shared code every module uses (core, mcp_server, evals)
frameworks/   one uv workspace member per framework
labs/         lab guide per module
```

## Tooling

- Python 3.12+ and [uv](https://docs.astral.sh/uv/)
- [Cursor](https://cursor.com) as the IDE (rules in `.cursor/rules/`)
- [Claude Code](https://code.claude.com) on a Claude Pro plan (conventions in `CLAUDE.md`)
- API keys for Anthropic, OpenAI and Google Gemini (see `.env.example`)
