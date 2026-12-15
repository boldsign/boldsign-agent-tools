# Examples: the same agent in four frameworks, two ways each

Every file runs the scenario in `shared/scenario.md`: find a template, send it to one signer, read the document back and check the signer, revoke it. Pick the framework you use and the path you want.

| Framework | Function calling (imports `dist/`) | MCP (hosted server) |
|---|---|---|
| OpenAI Agents SDK (Python) | `openai-agents-sdk/function_calling.py` | `openai-agents-sdk/mcp.py` |
| Claude Agent SDK and Anthropic SDK (TypeScript) | `claude-agent-sdk/function_calling.ts` (Messages API tool loop) | `claude-agent-sdk/mcp.ts` (Claude Agent SDK) |
| LangChain (Python) | `langchain/function_calling.py` | `langchain/mcp.py` |
| Vercel AI SDK (TypeScript) | `vercel-ai-sdk/function_calling.ts` | `vercel-ai-sdk/mcp.ts` |

## Which path

- **Function calling** when you ship software whose agent calls BoldSign: the API key stays in your backend, you choose exactly which tools the model gets, and your executor can enforce approval, logging or idempotency before any request leaves. Tools come from `dist/openai-tools.json` or `dist/anthropic-tools.json`; execution from `src/executor.py` or `shared/executor.ts`.
- **MCP** when you want BoldSign to run the execution and the client to discover tools on its own. Nothing is imported from this repository; the example only shows how each framework connects to the one hosted URL, `https://mcp.boldsign.com/mcp`, which serves every region.

Both paths end at the same REST endpoints, but they limit the agent differently. The function-calling examples hand the model exactly four tool definitions, so it cannot call anything else: an enforced limit. The hosted MCP server is a gateway (`search_tools`, `describe_tool`, `call_read_tool`, `call_tool`, plus `start_document_send`, `send_document` and the upload and review tools); the BoldSign operations are found and run through it, so an MCP client can allow or deny the gateway tools but not individual operations. The MCP examples therefore allow the four gateway tools and state the permitted operations in the instructions, which the model follows but nothing enforces. When you need a hard limit, use function calling or put your own executor in front of the gateway.

## Running

Set the variables in `shared/scenario.md`. Then, per folder:

```bash
# Python
pip install -r examples/<folder>/requirements.txt
python3 examples/<folder>/function_calling.py

# TypeScript
cd examples/<folder> && npm install
npx tsx function_calling.ts
```

Versions are pinned in each folder's `requirements.txt` or `package.json`. When an SDK ships a breaking change, update the pin and the file together.

## The read-back rule

Each prompt and system message tells the agent to read the document back after sending and confirm the signer before reporting success. During verification the API accepted a malformed send with 201 and delivered it to the template's default signer; nothing in the status code revealed that. Keep this rule in your own agents.

## Claude Agent SDK note

The Claude Agent SDK takes tools as MCP servers, so its natural path is `mcp.ts`. For function calling with Claude, `function_calling.ts` uses the Anthropic Messages API tool loop with `dist/anthropic-tools.json`, which is what a production agent built on the Anthropic SDK does.
