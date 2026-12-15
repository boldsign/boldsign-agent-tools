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
