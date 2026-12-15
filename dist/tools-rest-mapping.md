# BoldSign agent tools: REST mapping

Version 1.0.0. 16 tools, matching the hosted MCP server's tool list.

Base URL by data region: US `https://api.boldsign.com`, EU `https://api-eu.boldsign.com`, CA `https://api-ca.boldsign.com`, AU `https://api-au.boldsign.com`.
Authentication: `X-API-KEY: <api key>` header on every request.

| Tool | Category | Read only | REST endpoint | Query string | Body | Docs |
|---|---|---|---|---|---|---|
| `list_documents` | documents | yes | `GET /v1/document/list` | all properties | none | [docs](https://developers.boldsign.com/documents/list-documents) |
| `list_team_documents` | documents | yes | `GET /v1/document/teamlist` | all properties | none | [docs](https://developers.boldsign.com/documents/list-team-documents) |
| `list_behalf_documents` | documents | yes | `GET /v1/document/behalfList` | all properties | none | [docs](https://developers.boldsign.com/documents/behalf-list-documents) |
| `get_document_properties` | documents | yes | `GET /v1/document/properties` | documentId | none | [docs](https://developers.boldsign.com/documents/document-details-and-status) |
| `send_document` | documents | no | `POST /v1/document/send` | none | json | [docs](https://developers.boldsign.com/documents/send-document) |
| `send_document_from_template` | templates | no | `POST /v1/template/send` | templateId | json | [docs](https://developers.boldsign.com/documents/send-document-from-template) |
| `send_reminder_for_document_sign` | documents | no | `POST /v1/document/remind` | documentId, receiverEmails | json | [docs](https://developers.boldsign.com/documents/send-reminder) |
| `revoke_document` | documents | no | `POST /v1/document/revoke` | documentId | json | [docs](https://developers.boldsign.com/documents/revoke-document) |
| `list_templates` | templates | yes | `GET /v1/template/list` | all properties | none | [docs](https://developers.boldsign.com/template/list-templates) |
| `get_template_properties` | templates | yes | `GET /v1/template/properties` | templateId | none | [docs](https://developers.boldsign.com/template/template-details) |
| `list_contacts` | contacts | yes | `GET /v1/contacts/list` | all properties | none | [docs](https://developers.boldsign.com/contacts/list-contacts) |
| `get_contact` | contacts | yes | `GET /v1/contacts/get` | id | none | [docs](https://developers.boldsign.com/contacts/get-contact-details) |
| `list_users` | users | yes | `GET /v1/users/list` | all properties | none | [docs](https://developers.boldsign.com/users/list-users) |
| `get_user` | users | yes | `GET /v1/users/get` | userId | none | [docs](https://developers.boldsign.com/users/get-user-details) |
| `list_teams` | teams | yes | `GET /v1/teams/list` | all properties | none | [docs](https://developers.boldsign.com/teams/list-teams) |
| `get_team` | teams | yes | `GET /v1/teams/get` | teamId | none | [docs](https://developers.boldsign.com/teams/get-team-details) |
