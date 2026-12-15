# Current task (done, pull request "Local tests for the webhook handlers"): test the webhook handlers locally

Status of the work so far: the 16 tool definitions are verified (pull request #1, merged). The eight framework examples are written but blocked on an OpenAI key (draft pull request #2 on branch `examples/v1`, with its own task in that branch's TASKS.md). The two docs pages are merged unverified (pull request #3).

Goal: prove that the Python and Node webhook handlers in `docs/webhooks-for-agents.md` verify signatures the way BoldSign signs, and that the worker logic reads the documented payload fields. No API key, no network beyond fetching two docs pages, and no document sends are needed; everything runs locally with a made-up secret.

## Steps

1. Create a branch `test/webhook-handlers`.
2. Extract the Python handler and worker from the docs page into `tests/webhook/handler.py` (FastAPI) and `tests/webhook/worker.py`, and the Node handler into `tests/webhook/handler.ts` (Express). Keep the code identical to the page; if you must change it to run, change the page too in the same commit.
3. Write `tests/webhook/sign.py`: given a secret, a timestamp and a body, return the `X-BoldSign-Signature` header value `t=<ts>, s0=<hex HMAC-SHA256 over ts + "." + body>`. This is the documented scheme at https://developers.boldsign.com/webhooks/verify-webhook-events.
4. Fetch three sample payloads from https://developers.boldsign.com/webhooks/sample-event-data.md (Sent, Completed, Declined) and save them under `tests/webhook/samples/`. Do not retype them; copy the JSON exactly, because the signature is over the raw bytes.
5. Write `tests/webhook/test_handlers.py` (pytest) that starts each handler on a local port with `BOLDSIGN_WEBHOOK_SECRET=testsecret` and checks, for both handlers:
   - a correctly signed Completed sample returns 200
   - the same body with one byte changed returns 403
   - a signature made with a different secret returns 403
   - a timestamp 301 seconds old returns 403, 299 seconds old returns 200
   - a header carrying `s1` with the valid signature and `s0` with a wrong one returns 200 (secret rotation)
   - a request with header `X-BoldSign-Event: Verification` and no signature returns 200
   - a body re-serialised with different whitespace does not verify (this documents why raw-body reading matters)
6. Test the worker: feed it the three samples and assert it calls `resume_agent` with the right outcome for Completed and Declined, ignores a duplicate `event.id`, and ignores an event whose `environment` differs from `BOLDSIGN_ENV`.
7. Add `tests/webhook/requirements.txt` (fastapi, uvicorn, pytest, httpx) and `tests/webhook/package.json` (express, tsx). Record the versions that ran.
8. Commit, open a pull request titled "Local tests for the webhook handlers", and put the test results in its description. If a test fails because the page's code is wrong, fix the page and say so in the description.

What this does not cover: a real delivery from BoldSign to a public endpoint. That is done separately by an engineer with a reachable URL, using the "test webhooks" feature in the BoldSign app, and recorded on ticket 310031.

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
