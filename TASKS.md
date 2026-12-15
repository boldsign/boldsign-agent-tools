# Current task: verify all 16 tools against the BoldSign API sandbox

Goal: prove that every tool definition in `dist/` produces a REST request the BoldSign API accepts, fix any that do not, and record the results.

## Before you start

Check, in this order, and stop with a clear message if any is missing:

1. `python3 --version` is 3.10 or later and `python3 -c "import jsonschema"` succeeds (`pip install jsonschema` if not).
2. `BOLDSIGN_API_KEY` is set in the environment. Never print its value. If unset, ask the user to set it and wait.
3. Ask the user two things and keep the answers for the run: the region of their sandbox account (US, EU, CA or AU) and the email address to use as the test signer (their own). Also ask for a publicly reachable PDF URL for the `send_document` step; any small public PDF is fine.
4. `python3 src/validate.py` prints `OK` and `python3 src/executor.py` prints four request lines.

## The run

Create a branch `verify/sandbox-run`. Write a script `scripts/sandbox_run.py` that:

- Imports `BoldSignExecutor` from `src/executor.py` with the key from the environment and the region from step 3.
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
