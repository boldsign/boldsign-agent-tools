# Sandbox verification report: BoldSign agent tool definitions

Run on 15 Dec 2026, 18:23 IST onwards. BoldSign sandbox account, region US. Branch `verify/sandbox-run`.

## Summary

- **All 16 tools verified against the live API.**
- **15 tools worked with no change.**
- **1 tool needed a fix:** `send_document_from_template`. The executor nested the signer under `roles[].signerDetails`. BoldSign accepts that with 201 but ignores it and sends to the template's default signer. Roles now carry `signerName` and `signerEmail` flat, as the API reference shows. After the fix the document goes to the requested signer.
- **Side effect of the bug:** the first test send (document `d51c2de0-e3bf-45ba-b760-b0aa9d30605b`) went to the template's default signer address, not the requested one. That person got one signing email, one reminder and one revoke notice. The document is revoked.
- **API behavior noted (no mapping change):** a `revoke_document` sent the moment after a `send_document` upload returned 403 while the document was still processing. A retry a few seconds later returned 204. The run script now retries the cleanup revoke.
- All test documents (steps 12 and 16) are revoked. Nothing is left in progress in the sandbox.

## Results

| # | Tool | Status | Result | Notes |
|---|---|---|---|---|
| 1 | `list_templates` | 200 | PASS | 2 template(s); using "Template_Test_NDA" (one role) |
| 2 | `get_template_properties` | 200 | PASS | 1 role(s), 3 form field(s) |
| 3 | `list_documents` | 200 | PASS |  |
| 4 | `list_team_documents` | 200 | PASS | sandbox user is admin |
| 5 | `list_behalf_documents` | 200 | PASS | empty list |
| 6 | `list_contacts` | 200 | PASS |  |
| 7 | `get_contact` | 200 | PASS |  |
| 8 | `list_users` | 200 | PASS |  |
| 9 | `get_user` | 200 | PASS |  |
| 10 | `list_teams` | 200 | PASS |  |
| 11 | `get_team` | 200 | PASS |  |
| 12 | `send_document_from_template` | 201 | PASS | documentId returned. Needed a fix: signer fields must be flat on the role, not under signerDetails (first attempt went to the template's default signer) |
| 13 | `get_document_properties` | 200 | PASS | status InProgress, 1 signer(s), signer matches the requested address |
| 14 | `send_reminder_for_document_sign` | 204 | PASS | reminder sent to the signer |
| 15 | `revoke_document` | 204 | PASS | document revoked, sandbox clean |
| 16 | `send_document` | 201 | PASS | documentId returned, signer matches the requested address. Cleanup revoke returned 403 when sent at once (document still processing), 204 on retry; document revoked |

## Changes made

| File | Change |
|---|---|
| `src/executor.py` | Removed `_fold_template_roles`; `BODY_TRANSFORMS` is now empty, so every tool's arguments go to the API unchanged |
| `src/tools_source.py` | `send_document_from_template` `body_shape_notes` now describes the flat role shape |
| `dist/` | Regenerated; `src/validate.py` OK |
| `README.md` | The note on template roles now says to send them unchanged |
| `HANDOVER.md` | Open item 1 marked done; the `signerDetails` decision is reversed, with the reason; the revoke timing noted |
| `scripts/sandbox_run.py` | New run script with three phases (`read`, `template`, `upload`) a step 13 check that the document signer matches the requested signer, and a retry on the step 16 cleanup revoke |

The tool schema the model sees did not change. Only the REST body the executor builds changed.

## How the run went

1. Pre-start checks: Python and `jsonschema` OK; `validate.py` and the executor dry run OK.
2. Connectivity check failed with 401 because the stored network secret was stale. The user saved a fresh sandbox key as the network secret for `api.boldsign.com` (header `X-API-KEY`) and the check passed.
3. Steps 1 to 11 (read only): all 200. The first template was a two-role offer letter, so the script now prefers a one-role template (`Template_Test_NDA`).
4. Steps 12 to 15, first attempt: all 2xx, but the signer was the template's default signer. Diagnosed and fixed as above.
5. Steps 12 to 15, second attempt: all 2xx, and the signer matches the requested address.
6. Step 16 with the W3C test PDF (https://www.w3.org/WAI/ER/tests/xhtml/testfiles/resources/pdf/dummy.pdf): 201, signer matches. The immediate cleanup revoke returned 403; the retry returned 204 and the document is revoked.

The full step-by-step log with timestamps and request URLs is in `scripts/sandbox_run_log.md`.

## Still open

Nothing for the sandbox run. The other open items in `HANDOVER.md` (16 vs 61 tools, region endpoints, form-field enum, plan wording) are unchanged.
