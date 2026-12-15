# Sandbox run log

Every step of the sandbox verification, in order, with its result. Times in IST.

## Pre-start checks

- 15 Dec 2026 18:23 IST: Cloned boldsign/boldsign-agent-tools (main @ dcc97bf).
- 15 Dec 2026 18:23 IST: Check 1: Python 3.13.18, `import jsonschema` OK. PASS
- 15 Dec 2026 18:23 IST: Check 2: Region US, signer is the user's own address (from the user). PDF URL not yet given (placeholder in the prompt).
- 15 Dec 2026 18:23 IST: Check 3: `python3 src/validate.py` printed `OK: 16 tools, schemas valid, strict-mode clean, samples validate, OpenAI == Anthropic`. `python3 src/executor.py` printed four request lines. PASS
- 15 Dec 2026 18:23 IST: Check 4: `list_users {"pageSize": 1}` with api_key=None returned 401 from BoldSign (empty body). Same 401 on `list_templates`, `list_documents` and raw curl. Network secret existed on api.boldsign.com with header X-API-KEY, so the stored key value was rejected. FAIL, stopped.
- 15 Dec 2026 18:24 IST: Retried check 4: still 401.
- User added a new key as an environment variable `BoldSign_sandbox_API_key`. Not visible to the running session (variables load at session start) and not the network secret, so check 4 still returned 401.
- User saved the new key as the network secret for api.boldsign.com (header X-API-KEY) through the secure credential form.
- Check 4 retried: `list_users` returned 200. PASS

## Run

- Created branch `verify/sandbox-run`.
- Wrote `scripts/sandbox_run.py` (phases: read = steps 1-11, template = steps 12-15, upload = step 16).
- 15 Dec 2026 18:30:40 IST: phase `read` started, region US, api_key=None (network secret)
- 15 Dec 2026 18:30:40 IST: `list_templates` 200 PASS, request `GET https://api.boldsign.com/v1/template/list?pageSize=5`
- 15 Dec 2026 18:30:40 IST: `get_template_properties` 200 PASS, request `GET https://api.boldsign.com/v1/template/properties?templateId=257850eb-8f1b-41dc-b464-45c20239250e`
- 15 Dec 2026 18:30:41 IST: `list_documents` 200 PASS, request `GET https://api.boldsign.com/v1/document/list?pageSize=5`
- 15 Dec 2026 18:30:41 IST: `list_team_documents` 200 PASS, request `GET https://api.boldsign.com/v1/document/teamlist?pageSize=5`
- 15 Dec 2026 18:30:41 IST: `list_behalf_documents` 200 PASS, request `GET https://api.boldsign.com/v1/document/behalfList?pageSize=5`
- 15 Dec 2026 18:30:41 IST: `list_contacts` 200 PASS, request `GET https://api.boldsign.com/v1/contacts/list?pageSize=5`
- 15 Dec 2026 18:30:41 IST: `get_contact` 200 PASS, request `GET https://api.boldsign.com/v1/contacts/get?id=59c4862e-9b4a-4378-93b6-4c523fefb9a3c_u8GyB`
- 15 Dec 2026 18:30:42 IST: `list_users` 200 PASS, request `GET https://api.boldsign.com/v1/users/list?pageSize=5`
- 15 Dec 2026 18:30:42 IST: `get_user` 200 PASS, request `GET https://api.boldsign.com/v1/users/get?userId=59c4862e-9b4a-4378-93b6-4c523fefb9a3`
- 15 Dec 2026 18:30:42 IST: `list_teams` 200 PASS, request `GET https://api.boldsign.com/v1/teams/list?pageSize=5`
- 15 Dec 2026 18:30:43 IST: `get_team` 200 PASS, request `GET https://api.boldsign.com/v1/teams/get?teamId=ec01e677-36a5-422a-9ae3-b9bef2888e94`
- Found the first template is a two-role offer letter; step 12 sends one role. Changed the script to prefer a one-role template (Template_Test_NDA) and re-ran steps 1-2.
- 15 Dec 2026 18:31:06 IST: phase `only` list_templates started, region US, api_key=None (network secret)
- 15 Dec 2026 18:31:06 IST: `list_templates` 200 PASS, request `GET https://api.boldsign.com/v1/template/list?pageSize=5`
- 15 Dec 2026 18:31:06 IST: phase `only` get_template_properties started, region US, api_key=None (network secret)
- 15 Dec 2026 18:31:07 IST: `get_template_properties` 200 PASS, request `GET https://api.boldsign.com/v1/template/properties?templateId=558ce36f-2a24-4c26-b84f-6536c5f81193`
- User approved steps 12-15: signer "Meikanda Nayanar I", the user's own address.
- 15 Dec 2026 18:34:44 IST: phase `template` started, region US, api_key=None (network secret)
- 15 Dec 2026 18:34:46 IST: `send_document_from_template` 201 PASS, request `POST https://api.boldsign.com/v1/template/send?templateId=558ce36f-2a24-4c26-b84f-6536c5f81193`
- 15 Dec 2026 18:34:47 IST: `get_document_properties` 200 PASS, request `GET https://api.boldsign.com/v1/document/properties?documentId=d51c2de0-e3bf-45ba-b760-b0aa9d30605b`
- 15 Dec 2026 18:34:47 IST: `send_reminder_for_document_sign` 204 PASS, request `POST https://api.boldsign.com/v1/document/remind?documentId=d51c2de0-e3bf-45ba-b760-b0aa9d30605b`
- 15 Dec 2026 18:34:47 IST: `revoke_document` 204 PASS, request `POST https://api.boldsign.com/v1/document/revoke?documentId=d51c2de0-e3bf-45ba-b760-b0aa9d30605b`
- First attempt at steps 12-15 (18:34 IST) returned 201/200/204/204, but the sent document's signer was the template's default signer (a different address), not the requested one. The executor folded signerName/signerEmail into `roles[].signerDetails`; the API ignores that object and falls back to the template default. Result: the signing, reminder and revoke emails went to the template's default signer address. Document d51c2de0-e3bf-45ba-b760-b0aa9d30605b is revoked.
- Fix: checked https://developers.boldsign.com/documents/send-document-from-template (via llms-full.txt): roles take signerName/signerEmail flat. Removed the fold from `src/executor.py`, updated `body_shape_notes` in `src/tools_source.py` and the README note. `python3 src/generate.py` and `python3 src/validate.py` OK.
- Added a signer check to step 13 so a fallback to the template default now fails the step.
- Re-running steps 12-15 with the fix:
- 15 Dec 2026 18:35:45 IST: phase `template` started, region US, api_key=None (network secret)
- 15 Dec 2026 18:35:48 IST: `send_document_from_template` 201 PASS, request `POST https://api.boldsign.com/v1/template/send?templateId=558ce36f-2a24-4c26-b84f-6536c5f81193`
- 15 Dec 2026 18:35:48 IST: `get_document_properties` 200 PASS, request `GET https://api.boldsign.com/v1/document/properties?documentId=4aac43d0-e2bf-45e4-9686-3df1123977ac`
- 15 Dec 2026 18:35:48 IST: `send_reminder_for_document_sign` 204 PASS, request `POST https://api.boldsign.com/v1/document/remind?documentId=4aac43d0-e2bf-45e4-9686-3df1123977ac`
- 15 Dec 2026 18:35:49 IST: `revoke_document` 204 PASS, request `POST https://api.boldsign.com/v1/document/revoke?documentId=4aac43d0-e2bf-45e4-9686-3df1123977ac`
- Re-run of steps 12-15 passed (201/200/204/204); signer matches the requested address. Document revoked.
- Updated HANDOVER.md (open item 1: 15 of 16 done; signerDetails decision reversed) and wrote scripts/sandbox_run_report.md.
- User approved step 16 with PDF URL https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf, signer: the user's own address, revoke right after sending.
- 15 Dec 2026 19:33:40 IST: phase `upload` started, region US, api_key=None (network secret)
- 15 Dec 2026 19:33:41 IST: `send_document` 201 PASS, request `POST https://api.boldsign.com/v1/document/send`
- 15 Dec 2026 19:33:41 IST: `revoke_document` (cleanup of send_document) 403
- Step 16 detail: `send_document` 201, document 1b405d3f-52cd-4953-93a8-4cb2b422acea, signer matches the requested address (checked with `get_document_properties`, status InProgress). The cleanup `revoke_document` sent straight after returned 403 `{"error": "Forbidden"}`; a retry a few seconds later returned 204 and the document is Revoked. No mapping change: the revoke request was correct, the document was still processing.
- Changed the script's step 16 cleanup to retry the revoke on 403 (up to 5 attempts with backoff).
- All 16 tools verified. Both test documents from steps 12 and 16 are revoked.
- Updated scripts/sandbox_run_results.md, scripts/sandbox_run_report.md and HANDOVER.md to show all 16 done.
