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

1. ~~**Live test against the sandbox.**~~ **Done 15 Dec 2026, region US.** All 16 tools pass (see `scripts/sandbox_run_report.md`, `scripts/sandbox_run_results.md` and `scripts/sandbox_run_log.md`). `send_document_from_template` needed a fix (see Decisions taken). API note: `revoke_document` sent immediately after a `send_document` upload returned 403 while the document was processing, and 204 on a retry a few seconds later; agents that send then revoke at once should retry on 403.
2. **16 vs 61 tools.** The MCP docs list 16 tools. The BoldSign connector available in Claude today exposes 61 (edit_template, prefill_fields, sender identities, custom fields, embedded URLs, user and team management). Confirm with the API team which set the public hosted server exposes. If it is 61, v1.1 should add them; the source file is built so each is one dict.
3. **Region endpoints.** The MCP overview page says one URL with region picked from the sign-in email; the blog and overview.md list four regional MCP URLs. The REST base URLs in `index.json` (api, api-eu, api-ca, api-au) are from the API explorer links in llms-full.txt. Confirm both before publishing.
4. **`send_document` form-field schema.** The REST form-field model has more properties than the subset included (fonts, validation, conditional rules). The subset is enough for a first integration; confirm the enum of `fieldType` values with the API team.
5. **Plan wording.** README says live sending needs the BoldSign Enterprise API plan, from the MCP landing page. Confirm the plan name and whether the rule applies to REST and function calling, not only MCP.
6. **Examples not yet run (15 Dec 2026).** See `examples/RESULTS.md`. All eight install and import or type-check; none has done a sandbox run. Blockers: no OpenAI key (six examples), Anthropic key cannot be a network secret (two examples), and the hosted MCP server now exposes a 12-tool gateway (`search_tools`, `describe_tool`, `call_read_tool`, `call_tool`, plus send and review-card tools) instead of the 16 named tools, so the four MCP examples get no BoldSign tools (three) or an unrestricted `call_tool` (one). Decide how the MCP examples should restrict tools before running them. This also bears on item 2.

## Decisions taken

- Scoped v1 to the 16 documented tools so the definitions match what the docs promise.
- Removed MCP-connector-only parameters (`fields` response trimming, `sendReference`) because they have no REST equivalent.
- Flattened nullable unions so the schemas work in OpenAI strict mode without edits.
- ~~Lifted `signerDetails` to flat fields on template roles for the model, with the fold done in the executor.~~ Reversed 15 Dec 2026 after the sandbox run: `POST /v1/template/send` takes `signerName`, `signerEmail` and `signerOrder` flat on each role, as the API reference shows. A nested `signerDetails` object is accepted with 201 but ignored, and the template's default signer receives the document. The executor no longer transforms any body; the model's shape and the REST body are now the same for all 16 tools. The schema the model sees did not change.
- Named the file-upload tool `send_document` rather than the MCP's `start_sending_a_document`, because the MCP tool is interactive (MCP Apps UI) and has no function-calling equivalent.

## Sources used

| Source | Taken |
|---|---|
| Hosted BoldSign MCP server tool schemas (via the Claude connector) | Names, descriptions, input shapes, read-only and destructive annotations |
| developers.boldsign.com/boldsign-mcp-server/tools.md | The 16-tool list and grouping |
| developers.boldsign.com API reference pages (documents, template, contacts, users, teams) | Method, path, query vs body for all 16 endpoints |
| developers.boldsign.com/llms.txt and llms-full.txt | Page paths, regional API explorer URLs |
| boldsign.com/mcp-ai-esignature-assistant/ | Plan and rate-limit statements |
