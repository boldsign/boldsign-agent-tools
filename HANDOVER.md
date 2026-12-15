# Handover: BoldSign agent tool definitions (v1.0.0)

Prepared 15 Dec 2026, 17:40 IST.

## What was built

A single source (`src/tools_source.py`) and generator that emit OpenAI, Anthropic and plain JSON Schema tool definitions for the 16 tools the hosted BoldSign MCP server exposes, each mapped to its REST endpoint, plus a dependency-free reference executor and a validator. All checks pass.

## Where it should be published

| Asset | Location | Why |
|---|---|---|
| Repo (`src/`, `dist/`, README) | github.com/boldsign/boldsign-agent-tools (new public repo) | Developers clone and pin versions; coding agents fetch raw files |
| `dist/*.json` | Also served from developers.boldsign.com/boldsign-agent-tools/1.0.0/ so the `$id` URLs in the schemas resolve | Stable URLs for `$ref` and for llms.txt |
| Docs page "Tool definitions for function calling" | developers.boldsign.com, new "AI agents" section next to the MCP server section | Where developers and agents look first |
| One line each | llms.txt, llms-full.txt, the eSignature skill repo, the /esignature-api/ page's agent block | Discovery |

## Open items before publishing (blocking)

1. **Live test against the sandbox.** Every tool was validated structurally and the executor was dry-run, but no request was sent to the API because this session has no sandbox key. Run `executor.py` with a sandbox key for all 16 tools, including one real `send_document_from_template`, and fix any body-shape difference the API reports.
2. **16 vs 61 tools.** The MCP docs list 16 tools. The BoldSign connector available in Claude today exposes 61 (edit_template, prefill_fields, sender identities, custom fields, embedded URLs, user and team management). Confirm with the API team which set the public hosted server exposes. If it is 61, v1.1 should add them; the source file is built so each is one dict.
3. **Region endpoints.** The MCP overview page says one URL with region picked from the sign-in email; the blog and overview.md list four regional MCP URLs. The REST base URLs in `index.json` (api, api-eu, api-ca, api-au) are from the API explorer links in llms-full.txt. Confirm both before publishing.
4. **`send_document` form-field schema.** The REST form-field model has more properties than the subset included (fonts, validation, conditional rules). The subset is enough for a first integration; confirm the enum of `fieldType` values with the API team.
5. **Plan wording.** README says live sending needs the BoldSign Enterprise API plan, from the MCP landing page. Confirm the plan name and whether the rule applies to REST and function calling, not only MCP.

## Decisions taken

- Scoped v1 to the 16 documented tools so the definitions match what the docs promise.
- Removed MCP-connector-only parameters (`fields` response trimming, `sendReference`) because they have no REST equivalent.
- Flattened nullable unions so the schemas work in OpenAI strict mode without edits.
- Lifted `signerDetails` to flat fields on template roles for the model, with the fold done in the executor; this is the one place the function-calling shape differs from the REST body, and it is documented in the schema's `x-boldsign-rest.body_shape_notes`.
- Named the file-upload tool `send_document` rather than the MCP's `start_sending_a_document`, because the MCP tool is interactive (MCP Apps UI) and has no function-calling equivalent.

## Sources used

| Source | Taken |
|---|---|
| Hosted BoldSign MCP server tool schemas (via the Claude connector) | Names, descriptions, input shapes, read-only and destructive annotations |
| developers.boldsign.com/boldsign-mcp-server/tools.md | The 16-tool list and grouping |
| developers.boldsign.com API reference pages (documents, template, contacts, users, teams) | Method, path, query vs body for all 16 endpoints |
| developers.boldsign.com/llms.txt and llms-full.txt | Page paths, regional API explorer URLs |
| boldsign.com/mcp-ai-esignature-assistant/ | Plan and rate-limit statements |
