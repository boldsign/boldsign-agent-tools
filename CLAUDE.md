# boldsign-agent-tools

Ready-to-import OpenAI and Anthropic tool definitions for the BoldSign eSignature API, mirroring the 16 tools of the hosted BoldSign MCP server, each mapped to its REST endpoint.

## Layout

- `src/tools_source.py` is the single source of truth. Edit only this file to change a tool.
- `src/generate.py` writes `dist/` from the source. Run it after every source change.
- `src/validate.py` checks schemas, strict-mode compatibility, OpenAI and Anthropic parity, the 16-tool set, and a sample call per tool. CI runs it on every push and fails if `dist/` is out of date.
- `src/executor.py` turns a tool call into a REST request using `dist/json-schema/index.json`. No third-party dependencies.
- `dist/` is generated. Never edit by hand.
- `HANDOVER.md` lists open questions and the decisions taken so far.
- `TASKS.md` lists the current task for a coding agent.

## Rules

- Never print, log, echo or commit the BoldSign API key. Read it only from the `BOLDSIGN_API_KEY` environment variable. If it is unset, stop and ask the user to set it; do not ask them to paste it in chat.
- Use a sandbox account only. Never send to any email address other than the user's own.
- After changing `src/tools_source.py`, run `python3 src/generate.py` then `python3 src/validate.py`, and commit `src/` and `dist/` together.
- Work on a branch, not on `main`. Open a pull request when done.
- Keep the REST mapping faithful to the developers.boldsign.com reference pages. If the API disagrees with the docs, follow the API and note the difference in `HANDOVER.md`.
- Do not add dependencies to `executor.py`.
- No em dashes in any text you write.
