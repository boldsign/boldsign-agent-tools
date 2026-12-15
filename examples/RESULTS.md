# Examples verification results

Checked 15 Dec 2026 (IST), BoldSign sandbox, region US, from a Claude Code cloud session. Branch `examples/v1`.

**No example has done a full run yet.** The six OpenAI-based examples need an OpenAI API key, which is not available. The two Claude examples need an Anthropic key, which cannot be a network secret (see below). No documents were sent while producing this file.

What was checked instead, for every file: dependencies install, versions resolve, the file imports or type-checks against the installed SDK, and (for MCP) the hosted server's tool list.

## Results

| File | SDK version (resolved) | Status | Tool calls made | Notes |
|---|---|---|---|---|
| `openai-agents-sdk/function_calling.py` | openai-agents 0.4.2, openai 2.54.0 | NOT RUN (no OpenAI key) | none | Imports and builds: 4 `FunctionTool`s from `dist/openai-tools.json` and the `Agent` construct without error. No change needed so far. |
| `openai-agents-sdk/mcp.py` | openai-agents 0.4.2, mcp 1.30.0 | NOT RUN (no OpenAI key); **design issue** | none | Imports. Passes no tool filter, so the model would get all 12 tools of the hosted server, including `call_tool` (runs any BoldSign tool, destructive). Breaks the "four tools only" rule in `examples/README.md`. `MCPServerStreamableHttp` in 0.4.2 accepts `tool_filter`. |
| `langchain/function_calling.py` | langchain 1.7.0, langchain-core 1.9.5, langchain-openai 1.8.10, langgraph 1.3.3 | NOT RUN (no OpenAI key) | none | Imports and builds: 4 `StructuredTool`s with dict `args_schema`, `create_agent` returns a compiled graph. No change needed so far. |
| `langchain/mcp.py` | langchain-mcp-adapters 0.3.2, mcp 1.30.0 | NOT RUN (no OpenAI key); **blocked by design issue** | none | Imports. Filters server tools to the four `dist/` names, none of which the hosted server exposes, so the agent would get 0 tools. |
| `vercel-ai-sdk/function_calling.ts` | ai 5.0.299, @ai-sdk/openai 2.0.146 | NOT RUN (no OpenAI key) | none | Type-checks. No change needed so far. |
| `vercel-ai-sdk/mcp.ts` | ai 5.0.299, @ai-sdk/mcp 0.0.50 (was 1.x), @modelcontextprotocol/sdk 1.32.2 | NOT RUN (no OpenAI key); **blocked by design issue** | none | **Changed:** `@ai-sdk/mcp` pin `1.x` to `0.0.x`. 1.x is built on provider spec V3 (AI SDK 6) and its tools do not type-check against `ai@5` (V2). With 0.0.x the file type-checks and the client connects (12 tools listed). The example's filter then leaves 0 tools. |
| `claude-agent-sdk/function_calling.ts` | @anthropic-ai/sdk 0.70.1 | NOT RUN (no Anthropic key) | none | Type-checks. Default model `claude-sonnet-4-5`. |
| `claude-agent-sdk/mcp.ts` | @anthropic-ai/claude-agent-sdk 0.1.77 | NOT RUN (no Anthropic key); **blocked by design issue** | none | Type-checks. `allowedTools` lists `mcp__boldsign__<four dist names>`, which the server does not expose. Also `permissionMode: "bypassPermissions"`: `allowedTools` only pre-approves, so bypass mode would not restrict the agent to those tools (gateway `call_tool` and the SDK's built-in tools stay usable). |

## The MCP design issue

The hosted server at `https://mcp.boldsign.com/mcp` (serverInfo `boldsign-mcp`) now lists 12 tools, not the 16 the examples assume:

`start_document_send`, `send_document`, `search_tools`, `describe_tool`, `call_read_tool`, `call_tool`, and six review-card tools (`upload_file`, `upload_file_chunk`, `get_draft_status`, `refresh_prepare_url`, `confirm_document_send`, `check_uploads`).

The 16 operations (`list_templates`, `send_document_from_template`, `get_document_properties`, `revoke_document`, ...) are reached through the gateway: `search_tools` finds them (for example `send_document_from_template`, run with `call_tool`), `describe_tool` returns the schema, and `call_read_tool` or `call_tool` runs them. So every MCP example that filters by the four names ends up with no BoldSign tools, and the one that does not filter hands the model a tool that can run anything.

This is not an SDK API change, so it was not fixed here. The four MCP examples need a decision (see the pull request).

## Environment notes for a real run

- `api.boldsign.com` and `mcp.boldsign.com`: network secrets with header `X-API-KEY`, both verified (REST `list_users` 200, MCP `initialize` 200).
- `api.openai.com`: not allowed and no key. Needed by six examples.
- `api.anthropic.com`: network secrets cannot be set for Anthropic hosts, and the host bypasses the proxy (`NO_PROXY`). The Claude examples can only get a key from an `ANTHROPIC_API_KEY` environment variable, which every user of the environment can read. `TASKS.md` step 1 needs updating for this.
- Node examples: Node's built-in fetch ignores `HTTPS_PROXY` unless `NODE_USE_ENV_PROXY=1` is set (Node 22.21 or later). Without it, MCP calls from the TypeScript examples get 401 because the network secret is not attached.
- `examples/shared` has no `package.json` with `"type": "module"`, so `tsc` flags `import.meta` in `shared/executor.ts`. `tsx` runs it anyway.
