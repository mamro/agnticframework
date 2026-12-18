# Lab M2: Tools, context and memory with MCP

**Goal:** move RepoPilot's tools behind an MCP server, give it long-term memory, and use
the same server from Cursor and Claude Code.
**Time:** about 75 minutes. **Cost:** a few cents with the default Haiku model.

> On Windows, if `uv run <tool>` says "Access denied", use the `uv run python -m ...`
> form shown below. It is the course standard.

## 1. Get the code
```bash
git switch main && git pull
git switch -c lab/m02
uv sync
```
The new workspace member is `packages/mcp_server` (package `repopilot_mcp`).

## 2. Read the server
Open `packages/mcp_server/src/repopilot_mcp/server.py`. Each `@mcp.tool()` is a plain
function: its name, docstring and type hints become the tool schema. The tools reuse the
M1 functions in `agentic_core.tools`.

| Tool | Does |
| --- | --- |
| `read_issue` | reads an issue from `sample_repo/issues.json` |
| `search_code`, `read_file` | same as M1, now served over MCP |
| `post_comment` | saves a comment to `.repopilot/comments.json` (GitHub comes in M12) |
| `remember`, `recall` | long-term memory in `.repopilot/memory.json` |

Notice `ToolError`: its message reaches the model. Any other exception is treated as a
crash, and the client sees only "Error executing tool".

## 3. Test the server without a model
```bash
uv run python -m pytest packages/mcp_server/tests/test_server.py -v
```
The tests connect a real MCP `Client` to the server in-process. The last test starts it
as a subprocess over stdio, exactly as an IDE would.

## 4. Read the agent
Open `packages/mcp_server/src/repopilot_mcp/agent.py` and compare it with M1:
- the tools are not imported: the agent calls `list_tools()` and converts each one
  (`input_schema` is the only field that changes shape)
- each `tool_use` becomes `session.call_tool(...)`; `is_error` is passed back to Claude
- `MODEL_TOOLS` is an allow-list: the model may read and take notes, but only the code
  can call `post_comment`

## 5. Run it, twice
```bash
uv run python -m repopilot_mcp.agent 2
uv run python -m repopilot_mcp.agent 2
```
In the first trace, find the `remember` call. In the second, does `recall` return that
note? Did the second run need fewer steps? Look at `.repopilot/memory.json`.

Then post a triage (to the local outbox):
```bash
uv run python -m repopilot_mcp.agent 1 --post
```

## 6. Use the same server from your IDE
The repo ships two client configs for the same server:
- `.cursor/mcp.json` for Cursor: open **Settings > MCP**, enable `repopilot`, then ask
  the Agent "Use repopilot to read issue 2 and find the bug".
- `.mcp.json` for Claude Code: start `claude` in the repo, approve the server, run `/mcp`.

> If Cursor cannot start the server on Windows, replace `${workspaceFolder}` in
> `.cursor/mcp.json` with the absolute path of your repo folder.

## 7. Extend it (with Claude Code)
Pick one, ask Claude Code, and review the diff:
- Add a `list_issues` tool. Then let the agent pick the issue itself.
- Expose `sample_repo/README.md` as an MCP **resource** with `@mcp.resource(...)`.
- Make `recall` return at most 3 notes and test it. Why does a smaller recall matter
  for the context window?

## Checkpoint
- [ ] `uv run python -m pytest` passes
- [ ] The second run of issue 2 recalls the note from the first run
- [ ] Cursor or Claude Code lists the six `repopilot` tools
- [ ] You can explain why `post_comment` is not in `MODEL_TOOLS`
