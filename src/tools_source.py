"""
Single source of truth for BoldSign agent tool definitions.

Every tool here mirrors one of the 16 tools the hosted BoldSign MCP server
exposes (https://developers.boldsign.com/boldsign-mcp-server/tools/) and maps
to one BoldSign REST API v1 endpoint. The generator emits the OpenAI,
Anthropic and plain JSON Schema formats from this file, so the three never
drift from each other.

Conventions
- Schemas are plain JSON Schema (draft 2020-12 compatible). Optional fields are
  simply absent from "required"; no anyOf/null unions, so the OpenAI strict mode
  and Anthropic tool use both accept them unchanged.
- Property names use the camelCase the MCP server uses. The REST mapping says
  where each goes (query string or JSON body) and what the API calls it.
- "rest.query" lists properties sent in the query string. Everything else goes
  in the JSON body, unless "rest.body" is "none".
"""

EMAIL = {"type": "string", "format": "email"}
DATE_TIME = {"type": "string", "format": "date-time"}

PAGINATION = {
    "page": {"type": "integer", "minimum": 1, "default": 1,
             "description": "Page number to return. Starts at 1."},
    "pageSize": {"type": "integer", "minimum": 1, "maximum": 100, "default": 20,
                 "description": "Number of items per page, 1 to 100."},
}

DOCUMENT_STATUS = ["None", "WaitingForMe", "WaitingForOthers", "NeedAttention",
                   "Completed", "Declined", "Revoked", "Expired", "Scheduled", "Draft"]

DOCUMENT_LIST_FILTERS = {
    "searchKey": {"type": "string",
                  "description": "Free-text filter matched against document title, document ID, sender name or recipient name."},
    "status": {"type": "array", "items": {"type": "string", "enum": DOCUMENT_STATUS},
               "description": "Only return documents in these statuses. Omit for all."},
    "labels": {"type": "array", "items": {"type": "string"},
               "description": "Only return documents carrying these labels (tags)."},
    "startDate": {**DATE_TIME, "description": "Start of the sent-date range, ISO 8601."},
    "endDate": {**DATE_TIME, "description": "End of the sent-date range, ISO 8601."},
    "dateFilterType": {"type": "string", "enum": ["SentBetween", "Expiring"],
                       "description": "What startDate and endDate filter on: when the document was sent, or when it expires."},
    "brandIds": {"type": "array", "items": {"type": "string"},
                 "description": "Only return documents linked to these brand IDs."},
    "nextCursor": {"type": "number",
                   "description": "Cursor for paging past 10,000 records. Set to the cursor value of the last document retrieved."},
}

REMINDER_SETTINGS = {
    "type": "object",
    "description": "Automatic reminder settings for pending signers.",
    "properties": {
        "enableAutoReminder": {"type": "boolean", "default": False},
        "reminderDays": {"type": "integer", "minimum": 1,
                         "description": "Days between reminders."},
        "reminderCount": {"type": "integer", "minimum": 1,
                          "description": "Maximum number of reminders to send."},
    },
}

AUTH_TYPE = {"type": "string", "enum": ["None", "EmailOTP", "AccessCode", "SMSOTP"], "default": "None",
             "description": "Extra verification the signer must pass before opening the document."}

PHONE = {
    "type": "object",
    "description": "Signer phone number. Required when authenticationType is SMSOTP or deliveryMode is SMS.",
    "properties": {
        "countryCode": {"type": "string", "description": "Country dialling code, for example +1 or +91."},
        "number": {"type": "string", "description": "Phone number without the country code."},
    },
    "required": ["countryCode", "number"],
}

CC = {
    "type": "array",
    "description": "Carbon-copy recipients. They receive a copy of the completed document but do not sign.",
    "items": {"type": "object", "properties": {"emailAddress": EMAIL}, "required": ["emailAddress"]},
}

SEND_OPTIONS = {
    "title": {"type": "string",
              "description": "Document title shown in BoldSign and in the signature request email."},
    "message": {"type": "string",
                "description": "Message shown to every recipient. Put signing instructions here."},
    "cc": CC,
    "brandId": {"type": "string", "description": "Brand ID to apply to the document's emails and signing page."},
    "labels": {"type": "array", "items": {"type": "string"},
               "description": "Labels (tags) to attach to the document for filtering later."},
    "expiryDays": {"type": "integer", "minimum": 1, "default": 60,
                   "description": "Days until the document expires. Default 60."},
    "enableSigningOrder": {"type": "boolean", "default": False,
                           "description": "When true, signers sign one after another in signerOrder. When false, in parallel."},
    "enableReassign": {"type": "boolean", "default": True,
                       "description": "Allow a signer to reassign the request to someone else."},
    "enablePrintAndSign": {"type": "boolean", "default": False,
                           "description": "Allow the signer to print, sign on paper and upload."},
    "disableEmails": {"type": "boolean", "default": False,
                      "description": "Suppress all document emails. Use with embedded signing."},
    "disableSMS": {"type": "boolean", "default": False, "description": "Suppress all document SMS."},
    "disableExpiryAlert": {"type": "boolean", "default": False,
                           "description": "Suppress the alert sent one day before expiry."},
    "hideDocumentId": {"type": "boolean", "default": False,
                       "description": "Hide the document ID on the signed pages."},
    "reminderSettings": REMINDER_SETTINGS,
    "scheduledSendTime": {"type": "integer",
                          "description": "Unix timestamp (seconds) to send the document later. Must be at least 30 minutes ahead and before expiry."},
    "onBehalfOf": {**EMAIL,
                   "description": "Sender identity email to send on behalf of. Leave out to send as the API key owner."},
}

TOOLS = [
    # ------------------------------------------------------------------ documents
    {
        "name": "list_documents",
        "category": "documents",
        "title": "List documents",
        "description": "List documents in the caller's My Documents section, with status, sender, recipients, labels and dates. Supports filtering by status, sender, recipient, labels, date range and free text, and pagination.",
        "annotations": {"readOnly": True, "destructive": False, "idempotent": True},
        "parameters": {
            "type": "object",
            "properties": {
                **PAGINATION,
                "transmitType": {"type": "string", "enum": ["Sent", "Received", "Both"], "default": "Both",
                                 "description": "Documents the caller sent, received, or both."},
                "sentBy": {"type": "array", "items": EMAIL, "description": "Only documents sent by these email addresses."},
                "recipients": {"type": "array", "items": EMAIL, "description": "Only documents with these signer email addresses."},
                **DOCUMENT_LIST_FILTERS,
            },
            "required": ["pageSize"],
        },
        "rest": {"method": "GET", "path": "/v1/document/list", "query": "all", "body": "none",
                 "docs": "https://developers.boldsign.com/documents/list-documents"},
    },
    {
        "name": "list_team_documents",
        "category": "documents",
        "title": "List team documents",
        "description": "List documents in the Team Documents section. Team admins see their team's documents; account admins see all teams. Returns 401 for other users.",
        "annotations": {"readOnly": True, "destructive": False, "idempotent": True},
        "parameters": {
            "type": "object",
            "properties": {
                **PAGINATION,
                "transmitType": {"type": "string", "enum": ["Sent", "Received", "Both"], "default": "Both"},
                "userId": {"type": "array", "items": {"type": "string"}, "description": "Only documents belonging to these team member user IDs."},
                "teamId": {"type": "array", "items": {"type": "string"}, "description": "Only documents belonging to these team IDs."},
                **DOCUMENT_LIST_FILTERS,
            },
            "required": ["pageSize"],
        },
        "rest": {"method": "GET", "path": "/v1/document/teamlist", "query": "all", "body": "none",
                 "docs": "https://developers.boldsign.com/documents/list-team-documents"},
    },
    {
        "name": "list_behalf_documents",
        "category": "documents",
        "title": "List behalf documents",
        "description": "List documents sent on behalf of others through sender identities (default), or documents others sent on the caller's behalf (pageType BehalfOfMe). Call once per request; do not call both page types for one question.",
        "annotations": {"readOnly": True, "destructive": False, "idempotent": True},
        "parameters": {
            "type": "object",
            "properties": {
                **PAGINATION,
                "pageType": {"type": "string", "enum": ["BehalfOfOthers", "BehalfOfMe"], "default": "BehalfOfOthers",
                             "description": "BehalfOfOthers: documents the caller sent as a sender identity. BehalfOfMe: documents others sent on the caller's behalf."},
                "emailAddress": {"type": "array", "items": EMAIL, "description": "Only documents sent on behalf of these sender identity emails."},
                "signers": {"type": "array", "items": EMAIL, "description": "Only documents with these signer emails."},
                **{k: v for k, v in DOCUMENT_LIST_FILTERS.items() if k != "dateFilterType"},
            },
            "required": ["pageSize"],
        },
        "rest": {"method": "GET", "path": "/v1/document/behalfList", "query": "all", "body": "none",
                 "docs": "https://developers.boldsign.com/documents/behalf-list-documents"},
    },
    {
        "name": "get_document_properties",
        "category": "documents",
        "title": "Get document properties",
        "description": "Get full details of one document: status, sender, signers and their individual status, form fields, metadata, expiry and history. Use this to check whether a document has been signed.",
        "annotations": {"readOnly": True, "destructive": False, "idempotent": True},
        "parameters": {
            "type": "object",
            "properties": {
                "documentId": {"type": "string", "description": "Document ID, as returned by send_document, send_document_from_template or list_documents."},
            },
            "required": ["documentId"],
        },
        "rest": {"method": "GET", "path": "/v1/document/properties", "query": ["documentId"], "body": "none",
                 "docs": "https://developers.boldsign.com/documents/document-details-and-status"},
    },
    {
        "name": "send_document",
        "category": "documents",
        "title": "Send document",
        "description": "Upload one or more files by URL and send them for signature to named signers, with optional form fields, signing order, authentication, reminders and expiry. Returns a documentId. Sending is asynchronous: confirm with get_document_properties or the Sent / SendFailed webhook events. Prefer send_document_from_template when a template exists. Note: the hosted MCP server exposes this as an interactive tool (start_sending_a_document); this definition is the non-interactive REST equivalent.",
        "annotations": {"readOnly": False, "destructive": True, "idempotent": False},
        "parameters": {
            "type": "object",
            "properties": {
                "title": SEND_OPTIONS["title"],
                "fileUrls": {
                    "type": "array", "minItems": 1, "maxItems": 25,
                    "items": {"type": "string", "format": "uri"},
                    "description": "Publicly reachable URLs of the files to sign. PDF preferred; PNG, JPG, DOCX, XLSX and PPTX accepted. Up to 25 files, 1000 pages and 25 MB per document.",
                },
                "signers": {
                    "type": "array", "minItems": 1,
                    "description": "People who must sign or review. Each signer needs form fields unless useTextTags or autoDetectFields is set.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "name": {"type": "string"},
                            "emailAddress": EMAIL,
                            "signerOrder": {"type": "integer", "minimum": 1,
                                            "description": "Position in the signing order. Used only when enableSigningOrder is true."},
                            "signerType": {"type": "string", "enum": ["Signer", "Reviewer"], "default": "Signer"},
                            "privateMessage": {"type": "string", "description": "Message shown only to this signer."},
                            "authenticationType": AUTH_TYPE,
                            "authenticationCode": {"type": "string", "description": "Access code the signer must enter. Required when authenticationType is AccessCode. Share it with the signer privately."},
                            "phoneNumber": PHONE,
                            "deliveryMode": {"type": "string", "enum": ["Email", "SMS"], "default": "Email"},
                            "formFields": {
                                "type": "array",
                                "description": "Fields placed on the document for this signer. Omit when useTextTags or autoDetectFields is true.",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "id": {"type": "string", "description": "Your own identifier for the field, unique within the document."},
                                        "fieldType": {"type": "string",
                                                      "enum": ["Signature", "Initial", "CheckBox", "TextBox", "Label", "DateSigned",
                                                               "RadioButton", "Image", "Attachment", "EditableDate", "Hyperlink", "Dropdown", "Title", "Company"]},
                                        "pageNumber": {"type": "integer", "minimum": 1},
                                        "bounds": {"type": "object",
                                                   "properties": {"x": {"type": "number"}, "y": {"type": "number"},
                                                                  "width": {"type": "number"}, "height": {"type": "number"}},
                                                   "required": ["x", "y", "width", "height"],
                                                   "description": "Position and size in points from the page's top-left corner."},
                                        "isRequired": {"type": "boolean", "default": True},
                                        "value": {"type": "string", "description": "Pre-filled value for text, date or label fields."},
                                        "placeholder": {"type": "string"},
                                    },
                                    "required": ["id", "fieldType", "pageNumber", "bounds"],
                                },
                            },
                        },
                        "required": ["name", "emailAddress"],
                    },
                },
                "message": SEND_OPTIONS["message"],
                "cc": CC,
                "useTextTags": {"type": "boolean", "default": False,
                                "description": "Place fields from text tags such as {{signature:signer1}} embedded in the file instead of formFields."},
                "autoDetectFields": {"type": "boolean", "default": False,
                                     "description": "Let BoldSign detect fillable fields in the file instead of formFields."},
                "enableEmbeddedSigning": {"type": "boolean", "default": False,
                                          "description": "Sign inside your own app via an embedded link instead of email. Usually paired with disableEmails."},
                "brandId": SEND_OPTIONS["brandId"],
                "labels": SEND_OPTIONS["labels"],
                "expiryDays": SEND_OPTIONS["expiryDays"],
                "enableSigningOrder": SEND_OPTIONS["enableSigningOrder"],
                "enableReassign": SEND_OPTIONS["enableReassign"],
                "enablePrintAndSign": SEND_OPTIONS["enablePrintAndSign"],
                "disableEmails": SEND_OPTIONS["disableEmails"],
                "disableSMS": SEND_OPTIONS["disableSMS"],
                "disableExpiryAlert": SEND_OPTIONS["disableExpiryAlert"],
                "hideDocumentId": SEND_OPTIONS["hideDocumentId"],
                "reminderSettings": REMINDER_SETTINGS,
                "scheduledSendTime": SEND_OPTIONS["scheduledSendTime"],
                "onBehalfOf": SEND_OPTIONS["onBehalfOf"],
            },
            "required": ["title", "fileUrls", "signers"],
        },
        "rest": {"method": "POST", "path": "/v1/document/send", "query": [], "body": "json",
                 "content_type": "application/json",
                 "docs": "https://developers.boldsign.com/documents/send-document",
                 "notes": "The endpoint also accepts multipart/form-data with Files uploads. This definition uses FileUrls so the call stays pure JSON."},
    },
    {
        "name": "send_document_from_template",
        "category": "templates",
        "title": "Send document from template",
        "description": "Create and send a signature request from an existing template. Assign a signer to each template role by roleIndex, optionally pre-fill form fields, and set sending options. Returns a documentId. Sending is asynchronous: confirm with get_document_properties or webhooks. Call get_template_properties first to learn the roles and fillable fields.",
        "annotations": {"readOnly": False, "destructive": True, "idempotent": False},
        "parameters": {
            "type": "object",
            "properties": {
                "templateId": {"type": "string", "description": "Template ID from list_templates."},
                "title": SEND_OPTIONS["title"],
                "message": SEND_OPTIONS["message"],
                "roles": {
                    "type": "array", "minItems": 1,
                    "description": "One entry per template role that needs a signer.",
                    "items": {
                        "type": "object",
                        "properties": {
                            "roleIndex": {"type": "integer", "minimum": 1, "maximum": 50,
                                          "description": "Index of the role in the template, starting at 1."},
                            "signerName": {"type": "string"},
                            "signerEmail": EMAIL,
                            "signerOrder": {"type": "integer", "minimum": 1,
                                            "description": "Position in the signing order. Used only when enableSigningOrder is true."},
                            "signerType": {"type": "string", "enum": ["Signer", "Reviewer"], "default": "Signer"},
                            "signerRole": {"type": "string", "description": "Role name as defined in the template, if you prefer it over roleIndex."},
                            "privateMessage": {"type": "string", "description": "Message shown only to this signer."},
                            "authenticationType": AUTH_TYPE,
                            "authenticationCode": {"type": "string", "description": "Access code for AccessCode authentication."},
                            "phoneNumber": PHONE,
                            "deliveryMode": {"type": "string", "enum": ["Email", "SMS"], "default": "Email"},
                            "allowFieldConfiguration": {"type": "boolean", "default": False,
                                                        "description": "Let the signer add their own fields while signing."},
                            "existingFormFields": {
                                "type": "array",
                                "description": "Pre-fill or lock fields already defined on the template for this role. Field IDs come from get_template_properties.",
                                "items": {
                                    "type": "object",
                                    "properties": {
                                        "id": {"type": "string", "description": "Form field ID from the template."},
                                        "value": {"type": "string"},
                                        "isReadOnly": {"type": "boolean", "default": False},
                                    },
                                    "required": ["id"],
                                },
                            },
                        },
                        "required": ["roleIndex", "signerName", "signerEmail"],
                    },
                },
                "fileUrls": {
                    "type": "array", "maxItems": 25, "items": {"type": "string", "format": "uri"},
                    "description": "Optional extra files to append to the template document.",
                },
                "cc": CC,
                "brandId": SEND_OPTIONS["brandId"],
                "labels": SEND_OPTIONS["labels"],
                "expiryDays": SEND_OPTIONS["expiryDays"],
                "enableSigningOrder": SEND_OPTIONS["enableSigningOrder"],
                "enableReassign": SEND_OPTIONS["enableReassign"],
                "enablePrintAndSign": SEND_OPTIONS["enablePrintAndSign"],
                "disableEmails": SEND_OPTIONS["disableEmails"],
                "disableSMS": SEND_OPTIONS["disableSMS"],
                "disableExpiryAlert": SEND_OPTIONS["disableExpiryAlert"],
                "hideDocumentId": SEND_OPTIONS["hideDocumentId"],
                "reminderSettings": REMINDER_SETTINGS,
                "scheduledSendTime": SEND_OPTIONS["scheduledSendTime"],
                "onBehalfOf": SEND_OPTIONS["onBehalfOf"],
            },
            "required": ["templateId", "roles"],
        },
        "rest": {"method": "POST", "path": "/v1/template/send", "query": ["templateId"], "body": "json",
                 "content_type": "application/json",
                 "docs": "https://developers.boldsign.com/documents/send-document-from-template",
                 "body_shape_notes": "Each role object is sent as-is: signerName, signerEmail and signerOrder sit flat on the role next to roleIndex, as in the API reference. Verified against the sandbox on 15 Dec 2026: a nested signerDetails object is ignored and the template's default signer is used instead."},
    },
    {
        "name": "send_reminder_for_document_sign",
        "category": "documents",
        "title": "Send reminder",
        "description": "Email a reminder to signers who have not signed yet. With no receiverEmails, every pending signer is reminded. Returns no content on success.",
        "annotations": {"readOnly": False, "destructive": False, "idempotent": False},
        "parameters": {
            "type": "object",
            "properties": {
                "documentId": {"type": "string"},
                "receiverEmails": {"type": "array", "items": EMAIL,
                                   "description": "Signers to remind. Omit to remind all pending signers."},
                "message": {"type": "string", "description": "Custom reminder text. Omit for the default message."},
                "onBehalfOf": SEND_OPTIONS["onBehalfOf"],
            },
            "required": ["documentId"],
        },
        "rest": {"method": "POST", "path": "/v1/document/remind", "query": ["documentId", "receiverEmails"], "body": "json",
                 "docs": "https://developers.boldsign.com/documents/send-reminder"},
    },
    {
        "name": "revoke_document",
        "category": "documents",
        "title": "Revoke document",
        "description": "Cancel an in-progress document. Signers can no longer open or sign it. Only the sender can revoke, and only while the document is in progress. This cannot be undone.",
        "annotations": {"readOnly": False, "destructive": True, "idempotent": True},
        "parameters": {
            "type": "object",
            "properties": {
                "documentId": {"type": "string"},
                "message": {"type": "string", "description": "Reason for revoking. Shown to recipients."},
                "onBehalfOf": SEND_OPTIONS["onBehalfOf"],
            },
            "required": ["documentId", "message"],
        },
        "rest": {"method": "POST", "path": "/v1/document/revoke", "query": ["documentId"], "body": "json",
                 "docs": "https://developers.boldsign.com/documents/revoke-document"},
    },
    # ------------------------------------------------------------------ templates
    {
        "name": "list_templates",
        "category": "templates",
        "title": "List templates",
        "description": "List templates available to the caller, with optional filters by type, creator, labels, creation date and brand.",
        "annotations": {"readOnly": True, "destructive": False, "idempotent": True},
        "parameters": {
            "type": "object",
            "properties": {
                **PAGINATION,
                "searchKey": {"type": "string", "description": "Free-text filter on template name or creator email."},
                "templateType": {"type": "string", "enum": ["all", "mytemplates", "sharedtemplate"], "default": "all"},
                "createdBy": {"type": "array", "items": EMAIL, "description": "Only templates created by these emails."},
                "templateLabels": {"type": "array", "items": {"type": "string"}},
                "startDate": {**DATE_TIME, "description": "Only templates created on or after this date."},
                "endDate": {**DATE_TIME, "description": "Only templates created on or before this date."},
                "brandIds": {"type": "array", "items": {"type": "string"}},
                "onBehalfOf": SEND_OPTIONS["onBehalfOf"],
            },
            "required": ["pageSize"],
        },
        "rest": {"method": "GET", "path": "/v1/template/list", "query": "all", "body": "none",
                 "docs": "https://developers.boldsign.com/template/list-templates"},
    },
    {
        "name": "get_template_properties",
        "category": "templates",
        "title": "Get template properties",
        "description": "Get one template's details: roles (with roleIndex), form fields and their IDs, settings and files. Call this before send_document_from_template to know which roles and fields to fill.",
        "annotations": {"readOnly": True, "destructive": False, "idempotent": True},
        "parameters": {
            "type": "object",
            "properties": {"templateId": {"type": "string", "description": "Template ID from list_templates."}},
            "required": ["templateId"],
        },
        "rest": {"method": "GET", "path": "/v1/template/properties", "query": ["templateId"], "body": "none",
                 "docs": "https://developers.boldsign.com/template/template-details"},
    },
    # ------------------------------------------------------------------ contacts
    {
        "name": "list_contacts",
        "category": "contacts",
        "title": "List contacts",
        "description": "List saved contacts (signer address book) for the caller or the whole organization.",
        "annotations": {"readOnly": True, "destructive": False, "idempotent": True},
        "parameters": {
            "type": "object",
            "properties": {
                **PAGINATION,
                "searchKey": {"type": "string", "description": "Free-text filter on contact name or email."},
                "contactType": {"type": "string", "enum": ["MyContacts", "AllContacts"], "default": "AllContacts"},
            },
            "required": ["pageSize"],
        },
        "rest": {"method": "GET", "path": "/v1/contacts/list", "query": "all", "body": "none",
                 "docs": "https://developers.boldsign.com/contacts/list-contacts"},
    },
    {
        "name": "get_contact",
        "category": "contacts",
        "title": "Get contact",
        "description": "Get one saved contact's details by contact ID.",
        "annotations": {"readOnly": True, "destructive": False, "idempotent": True},
        "parameters": {
            "type": "object",
            "properties": {"id": {"type": "string", "description": "Contact ID from list_contacts."}},
            "required": ["id"],
        },
        "rest": {"method": "GET", "path": "/v1/contacts/get", "query": ["id"], "body": "none",
                 "docs": "https://developers.boldsign.com/contacts/get-contact-details"},
    },
    # ------------------------------------------------------------------ users
    {
        "name": "list_users",
        "category": "users",
        "title": "List users",
        "description": "List users in the caller's BoldSign organization.",
        "annotations": {"readOnly": True, "destructive": False, "idempotent": True},
        "parameters": {
            "type": "object",
            "properties": {
                **PAGINATION,
                "search": {"type": "string", "description": "Free-text filter on user name or email."},
            },
            "required": ["pageSize"],
        },
        "rest": {"method": "GET", "path": "/v1/users/list", "query": "all", "body": "none",
                 "docs": "https://developers.boldsign.com/users/list-users"},
    },
    {
        "name": "get_user",
        "category": "users",
        "title": "Get user",
        "description": "Get one user's details by user ID.",
        "annotations": {"readOnly": True, "destructive": False, "idempotent": True},
        "parameters": {
            "type": "object",
            "properties": {"userId": {"type": "string", "description": "User ID from list_users."}},
            "required": ["userId"],
        },
        "rest": {"method": "GET", "path": "/v1/users/get", "query": ["userId"], "body": "none",
                 "docs": "https://developers.boldsign.com/users/get-user-details"},
    },
    # ------------------------------------------------------------------ teams
    {
        "name": "list_teams",
        "category": "teams",
        "title": "List teams",
        "description": "List teams in the caller's BoldSign organization, with their members.",
        "annotations": {"readOnly": True, "destructive": False, "idempotent": True},
        "parameters": {
            "type": "object",
            "properties": {
                **PAGINATION,
                "searchKey": {"type": "string", "description": "Free-text filter on team name."},
            },
            "required": ["pageSize"],
        },
        "rest": {"method": "GET", "path": "/v1/teams/list", "query": "all", "body": "none",
                 "docs": "https://developers.boldsign.com/teams/list-teams"},
    },
    {
        "name": "get_team",
        "category": "teams",
        "title": "Get team",
        "description": "Get one team's details by team ID, including its members.",
        "annotations": {"readOnly": True, "destructive": False, "idempotent": True},
        "parameters": {
            "type": "object",
            "properties": {"teamId": {"type": "string", "description": "Team ID from list_teams."}},
            "required": ["teamId"],
        },
        "rest": {"method": "GET", "path": "/v1/teams/get", "query": ["teamId"], "body": "none",
                 "docs": "https://developers.boldsign.com/teams/get-team-details"},
    },
]

BASE_URLS = {
    "US": "https://api.boldsign.com",
    "EU": "https://api-eu.boldsign.com",
    "CA": "https://api-ca.boldsign.com",
    "AU": "https://api-au.boldsign.com",
}
