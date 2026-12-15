# Current task: verify the eight examples

Done: the 16 tool definitions (see "Earlier task" below; merged as pull request #1).

Goal: run every file under `examples/` against the sandbox, fix anything an SDK rejects, and record results. Each run sends one document to the user's own address and revokes it.

## Before you start

1. Network: the environment must allow `api.boldsign.com`, `mcp.boldsign.com`, `api.openai.com` and `api.anthropic.com`, with network secrets for each: BoldSign key as `X-API-KEY` on both BoldSign hosts, OpenAI key as `Authorization: Bearer` on api.openai.com, Anthropic key as `x-api-key` on api.anthropic.com. If only the Anthropic key is present, run the two `claude-agent-sdk` examples and stop; the other six wait for the OpenAI key (decision 15 Dec 2026). Check the BoldSign one with `list_users` through the executor as before. Check the model keys by running the smallest example first. If a secret is missing, stop and tell the user which host.
2. Ask the user for `SIGNER_NAME` and `SIGNER_EMAIL` (their own address) and `BOLDSIGN_REGION` (REST only; the MCP server has one URL for every region). Export them for the session.
3. The OpenAI SDK reads `OPENAI_API_KEY`; in a cloud session where the secret is attached at the proxy, set it to any non-empty placeholder such as `proxy`. Anthropic hosts cannot take a network secret and bypass the proxy, so the two Claude examples need a real `ANTHROPIC_API_KEY` environment variable on the environment; use a short-lived key with a small spending cap, because every user of the environment can read environment variables. Node's built-in fetch ignores `HTTPS_PROXY` unless `NODE_USE_ENV_PROXY=1` is set (Node 22.21 or later); set it before running the TypeScript examples or their MCP calls get 401.
4. Confirm the sandbox has a template named `Template_Test_NDA` with one role (`list_templates` through the executor).

## The run

Create a branch `verify/examples-run`. For each of the eight files, in this order: openai-agents-sdk function_calling, openai-agents-sdk mcp, langchain function_calling, langchain mcp, vercel-ai-sdk function_calling, vercel-ai-sdk mcp, claude-agent-sdk function_calling, claude-agent-sdk mcp:

1. Install that folder's dependencies (`pip install -r requirements.txt` or `npm install` in the folder). Record the resolved versions (`pip freeze | grep -i` the package, or `npm ls --depth=0`).
2. Ask the user for approval before running, since each run sends one document.
3. Run it. Capture the final output and the tool calls made (most SDKs can print them; if not, read the document list afterwards).
4. PASS means: the run finished without an exception, the output names a document ID, the document's signer matches `SIGNER_EMAIL` (verify with `get_document_properties` through the executor, do not trust the model's claim), and the document is revoked. Revoke it yourself through the executor if the agent did not.
5. If an SDK API has changed since the file was written (import path, parameter name, class name), fix the file against that SDK's current documentation, pin the version that works, and note the change in the results.
6. Never change `src/` or `dist/` for an examples problem. If a tool definition itself is wrong, stop and report.

Write `examples/RESULTS.md`: a table with File, SDK version, Status, Tool calls made, Notes. Then update `HANDOVER.md` open items, commit on the branch, and open a pull request titled "Verification of the eight framework examples" with the table in the description. Tell the user which examples needed a change.

---

# Earlier task (done): verify all 16 tools against the BoldSign API sandbox

Goal: prove that every tool definition in `dist/` produces a REST request the BoldSign API accepts, fix any that do not, and record the results.

## Where this runs

This task is meant for a Claude Code cloud session. The user sets up the cloud environment before starting the session (see "Cloud environment setup" at the end of this file). In that setup the API key is a network secret: Anthropic's proxy adds the `X-API-KEY` header to requests for api.boldsign.com after they leave the VM, so the key is never inside the session. Construct the executor with `api_key=None`.

If instead `BOLDSIGN_API_KEY` is set in the environment (a local run), pass it to the executor. Never print its value either way.

## Before you start

Check, in this order, and stop with a clear message if any is missing:

1. `python3 --version` is 3.10 or later and `python3 -c "import jsonschema"` succeeds (`pip install jsonschema` if not).
2. Ask the user two things and keep the answers for the run: the region of their sandbox account (US, EU, CA or AU) and the email address to use as the test signer (their own). Also ask for a publicly reachable PDF URL for the `send_document` step; any small public PDF is fine.
3. `python3 src/validate.py` prints `OK` and `python3 src/executor.py` prints four request lines.
4. Connectivity and credentials: run `list_users` with `{"pageSize": 1}` through the executor. A 200 means the domain is allowed and the key is being attached. A connection error or 403 from the proxy means the domain is not in the environment's allowed list; a 401 from BoldSign means the secret is missing or on the wrong host. In either case stop and tell the user which one, with the fix from the setup section below.

## The run

Create a branch `verify/sandbox-run`. Write a script `scripts/sandbox_run.py` that:

- Imports `BoldSignExecutor` from `src/executor.py` with `api_key=None` (cloud, network secret) or the key from the environment (local), and the region from the pre-start questions.
- Runs the tools in the order below, using IDs discovered from earlier calls (template ID from `list_templates`, user ID from `list_users`, and so on).
- Prints, per tool: the tool name, the HTTP status, and on failure the request method and URL plus the response body. Strip the `X-API-KEY` header before printing anything.
- Writes the same results to `scripts/sandbox_run_results.md` as a table with columns Tool, Status, Result, Notes.

Order and inputs:

| # | Tool | Input | Expected |
|---|---|---|---|
| 1 | `list_templates` | `{"pageSize": 5}` | 200. If the list is empty, stop and ask the user to create a template named "Agent test NDA" with one signer role and one signature field. |
| 2 | `get_template_properties` | template ID from 1 | 200 with roles and form fields |
| 3 | `list_documents` | `{"pageSize": 5}` | 200 |
| 4 | `list_team_documents` | `{"pageSize": 5}` | 200, or 401 if the sandbox user is not an admin (record which) |
| 5 | `list_behalf_documents` | `{"pageSize": 5}` | 200, list may be empty |
| 6 | `list_contacts` | `{"pageSize": 5}` | 200 |
| 7 | `get_contact` | contact ID from 6, skip with a note if none | 200 |
| 8 | `list_users` | `{"pageSize": 5}` | 200 |
| 9 | `get_user` | user ID from 8 | 200 |
| 10 | `list_teams` | `{"pageSize": 5}` | 200 |
| 11 | `get_team` | team ID from 10 | 200 |
| 12 | `send_document_from_template` | template ID from 1, title "Agent test", one role with `roleIndex` 1 and the user's name and email | 201 with `documentId`. Ask the user to confirm the signing email arrived. |
| 13 | `get_document_properties` | document ID from 12 | 200, status InProgress or similar, signer listed |
| 14 | `send_reminder_for_document_sign` | document ID from 12, message "Test reminder" | 204 |
| 15 | `revoke_document` | document ID from 12, message "Test revoke" | 204 |
| 16 | `send_document` | title "Agent test upload", `fileUrls` with the PDF URL from step 3, one signer with the user's name and email and one Signature field at page 1, bounds x 50 y 50 width 150 height 40 | 201 with `documentId`; then revoke it with `revoke_document` so the sandbox stays clean |

## When a call fails

1. Read the response body. BoldSign returns validation messages that name the field.
2. Compare the field names and shapes in `src/tools_source.py` (the `parameters` block and the `rest` block) with the API reference page linked in that tool's `rest.docs`.
3. Fix the source, not `dist/`. Regenerate and validate. Re-run only the failed tool.
4. If the fix changes the shape of what the model sends (for example a field moves from body to query), note it under "Decisions taken" in `HANDOVER.md`.
5. Two places most likely to need a fix: the `signerDetails` fold in `executor.py` for template sends, and the `formFields` shape and `fieldType` enum for `send_document`.

## When done

1. All 16 rows in `scripts/sandbox_run_results.md` have a status.
2. Update `HANDOVER.md`: mark open item 1 (sandbox run) as done with the date and region, and record any mapping changes.
3. Commit `src/`, `dist/`, `scripts/` and `HANDOVER.md` on the branch and open a pull request titled "Sandbox verification of the 16 tool definitions" with the results table in the description.
4. Tell the user which tools needed a change and which did not, in one short list.

## Cloud environment setup (done by the user before the session starts)

At claude.ai/code, open or create a cloud environment for this repository and set:

1. Network access: Limited, with `api.boldsign.com` in Allowed domains (use `api-eu.boldsign.com`, `api-ca.boldsign.com` or `api-au.boldsign.com` instead if the sandbox account is in that region). Keep package managers allowed so `pip install jsonschema` works.
2. Network secrets: Add secret. Host `api.boldsign.com` (or the regional host). Secret type Token (or Bearer in the longer form, with the prefix cleared). Header name `X-API-KEY`. Value: the sandbox API key.
3. Environment variables: none needed. Do not put the key here; anyone who uses the environment can read variables.

Start the session on this repository in that environment and paste the prompt from the README section "Verify in a Claude Code cloud session".
