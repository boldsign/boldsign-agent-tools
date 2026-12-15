# Sandbox run results

Region: US. Executor built with the API key attached by the environment's network secret.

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
