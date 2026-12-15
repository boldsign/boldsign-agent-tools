# BoldSign agent tool definitions

Ready-to-import tool definitions that let an AI agent call the BoldSign eSignature API through function calling, in the same 16-tool shape the hosted BoldSign MCP server exposes. One source file generates every format, so MCP, OpenAI and Anthropic definitions never drift.

Version 1.0.0. Covers the 16 tools listed at https://developers.boldsign.com/boldsign-mcp-server/tools/ (the interactive `start_sending_a_document` MCP tool is represented by its REST equivalent, `send_document`).

## What is in `dist/`

| File | Use it with |
|---|---|
| `openai-tools.json` | OpenAI Chat Completions, Responses API, OpenAI Agents SDK, and any framework that takes OpenAI-style tool arrays (LangChain `bind_tools`, Vercel AI SDK via `jsonSchema`) |
| `anthropic-tools.json` | Anthropic Messages API and the Claude Agent SDK `tools` array |
| `json-schema/<tool>.json` | Plain JSON Schema 2020-12 per tool, with the REST mapping under `x-boldsign-rest` |
| `json-schema/index.json` | Manifest: every tool, category, read-only and destructive flags, REST method, path, query and body rules, base URL per region |
| `tools-rest-mapping.md` | The same mapping as a table for humans |

## Quick start

### OpenAI

```python
import json, os
from openai import OpenAI
from executor import BoldSignExecutor   # src/executor.py, no dependencies

tools = json.load(open("dist/openai-tools.json"))
bs = BoldSignExecutor(api_key=os.environ["BOLDSIGN_API_KEY"], region="US")
client = OpenAI()

messages = [{"role": "user", "content": "Send the NDA template to ada@example.com and tell me the document id."}]
while True:
    resp = client.chat.completions.create(model="gpt-4.1", messages=messages, tools=tools)
    msg = resp.choices[0].message
    messages.append(msg)
    if not msg.tool_calls:
        print(msg.content); break
    for call in msg.tool_calls:
        result = bs.call(call.function.name, json.loads(call.function.arguments))
        messages.append({"role": "tool", "tool_call_id": call.id, "content": json.dumps(result)})
```

### Anthropic

```python
import json, os
import anthropic
from executor import BoldSignExecutor

tools = json.load(open("dist/anthropic-tools.json"))
bs = BoldSignExecutor(api_key=os.environ["BOLDSIGN_API_KEY"], region="US")
client = anthropic.Anthropic()

messages = [{"role": "user", "content": "Which documents are still waiting for signature?"}]
while True:
    resp = client.messages.create(model="claude-sonnet-4-5", max_tokens=1024, tools=tools, messages=messages)
    messages.append({"role": "assistant", "content": resp.content})
    if resp.stop_reason != "tool_use":
        print(next(b.text for b in resp.content if b.type == "text")); break
    results = []
    for block in resp.content:
        if block.type == "tool_use":
            out = bs.call(block.name, block.input)
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": json.dumps(out)})
    messages.append({"role": "user", "content": results})
```

### Picking a subset

Agents rarely need all 16. Filter by `category` or by the `readOnly` flag in `json-schema/index.json`. A read-only agent that only reports status should get the nine read-only tools; a sending agent adds `send_document_from_template`, `send_reminder_for_document_sign` and `revoke_document`.

## Schema conventions

- Property names are the camelCase names the MCP server uses. The executor turns them into the query string or JSON body the REST endpoint expects.
- No `anyOf` or nullable unions, so the definitions pass OpenAI strict mode and Anthropic tool use unchanged. Optional fields are simply absent from `required`.
- `send_document_from_template` takes flat `signerName` and `signerEmail` per role, the same shape as the REST body. Send the roles unchanged; do not nest them under `signerDetails`, which the API ignores (the template's default signer is used instead).
- `send_document` uses `fileUrls` so the call stays JSON. The endpoint also accepts multipart uploads; use the REST docs for that.

## Safety notes for agent builders

- Test with a sandbox API key first. Live sending needs a BoldSign Enterprise API plan.
- Put a human approval step in front of `send_document`, `send_document_from_template` and `revoke_document`. All three are marked `destructive: true` in the manifest; `revoke_document` cannot be undone.
- Do not poll `get_document_properties` in a loop. Register a webhook and resume the agent on `Completed`, `Declined` or `SendFailed`.
- Production accounts are rate limited (2,000 requests an hour at the time of writing). Read-only list tools accept `pageSize` up to 100; ask for what you need.

## Examples

Eight runnable examples, the same scenario in the OpenAI Agents SDK, Claude Agent SDK and Anthropic SDK, LangChain and the Vercel AI SDK, each as a function-calling variant that imports `dist/` and an MCP variant. See `examples/README.md`.

## Verify in a Claude Code cloud session

TASKS.md holds the full verification procedure and the cloud environment setup (allowed domain plus a network secret carrying the `X-API-KEY` header, so the key never enters the session). After the environment is set up, start a cloud session on this repository and paste:

> Read CLAUDE.md and TASKS.md, then carry out the task in TASKS.md. The API key is attached by the environment's network secret, so construct the executor with api_key=None. My sandbox region is US, the test signer email is my own address, and use this PDF URL for the send_document step: PASTE A PUBLIC PDF URL. Ask me before any step that sends a document.

## Regenerate and validate

```
python3 -I src/generate.py
python3 -I src/validate.py
python3 -I src/executor.py     # dry run: prints the requests it would send
```

`validate.py` checks the metaschema, strict-mode compatibility, OpenAI and Anthropic parity, the 16-tool set against the MCP docs, and a sample call per tool.

## Sources

- Tool names, descriptions and input schemas: the hosted BoldSign MCP server (`mcp.boldsign.com`) and https://developers.boldsign.com/boldsign-mcp-server/tools/
- REST method, path, query and body per tool: the `docs` link in each `x-boldsign-rest` block, all under https://developers.boldsign.com
