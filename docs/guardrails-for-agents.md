---
title: "Guardrails for agents that send documents for signature"
description: "What to put between an AI agent and the BoldSign API so a wrong tool call cannot send the wrong contract to the wrong person."
---

An agent that can send documents can send the wrong document, to the wrong person, many times. None of these failures is exotic; most come from a model filling a parameter with a plausible guess. The controls below are the ones we apply to our own agents, in the order you should add them.

## 1. Give the agent only the tools the task needs

The hosted MCP server and the tool definitions expose 16 actions. A status bot needs the read-only ones; a sending agent needs three more; almost nothing needs user and team administration. With function calling, pass a filtered list. With MCP, use your client's tool allow-list. The agent tools repository marks each tool `readOnly` and `destructive` in its manifest so you can filter by flag rather than by name.

## 2. Put a human approval in front of sending and revoking

`send_document`, `send_document_from_template` and `revoke_document` change the world outside your system: a real person gets an email, and a revoke cannot be undone. Have the agent prepare the call, show the person what will be sent and to whom, and only then execute. In function calling that is a check in your executor before the request. In MCP clients it is usually a per-tool confirmation setting. Autonomous sending without a person in the loop is reasonable only for a fixed template to an address that came from a system of record, not from the conversation.

## 3. Read the document back after every send

A 2xx from a send call proves the request was accepted, not who will receive it. During our own verification, a malformed request (signer details nested under the wrong key) was accepted with 201 and the document went to the template's default signer; the status code gave no sign. After every send, call `get_document_properties` and compare `signerDetails[].emailAddress` with what you intended before reporting success. Make this part of the agent's instructions and of your executor, not something the model may skip.

## 4. Treat sending as asynchronous

The send endpoints return before the document is actually sent. Two consequences:

- Confirm with the `Sent` or `SendFailed` webhook event, not with the response.
- A `revoke_document` issued in the seconds after an upload can return 403 while the document is still processing. Retry after a short wait rather than treating it as a permissions error.

## 5. Never poll for completion

Signing takes minutes to days. A loop on `get_document_properties` burns the production limit of 2,000 requests an hour and keeps an agent run alive that should have ended. Use a webhook to resume the agent on `Completed`, `Declined`, `Expired` or `SendFailed`. See the companion page on completion by webhook.

## 6. Sandbox first, and keep sandbox events out of production

Build and test against a sandbox account with a sandbox API key. Nothing sent there reaches real signers' inboxes except the addresses you choose. Every webhook event carries `event.environment`, `Test` or `Live`; a worker that resumes agents must check it, or a sandbox test will advance a production workflow.

## 7. Scope the API key, keep it out of the model

Create one API key per agent, named for it, so you can revoke one without touching the others. The key belongs in your executor's environment, never in the prompt, the tool definitions or the model's context. With function calling the model only ever sees tool names and arguments. In Claude Code cloud sessions, store the key as a network secret so it is attached at the proxy and never enters the session.

## 8. Make retries safe

Agent frameworks retry on timeouts, and a retried send is a duplicate document to a real person. Before sending, check whether a document with the same title and signer already exists in progress (`list_documents` with `searchKey` and `status`), or keep your own record keyed by the business identifier, and skip the send if it is there. Revoke duplicates rather than leaving them for the signer to find.

## 9. Validate what the model fills in

The tool schemas enforce types and required fields, not business rules. Check in the executor, before the request:

- the signer email is on an allow-list or came from a system of record, not from free text
- the template ID is one the agent is allowed to send
- `expiryDays` and `reminderSettings` are inside your policy
- `disableEmails` is only true when you also use embedded signing

A rejected call returns a clear error to the model, which usually corrects itself on the next turn.

## 10. Keep a trail you can read later

BoldSign keeps the signing audit trail for every document. Keep the agent's side too: which prompt led to which tool call with which arguments, who approved it, and the document ID that came back. When a customer asks why they received a contract, the answer should take one query, not a forensic exercise.

## What the agent may never do

- Sign on anyone's behalf. The signer signs; the agent only sends, reminds, reads and revokes.
- Send to an address the person did not see and approve, unless it came from a system of record and the flow was approved as a whole.
- Report success from a status code alone.

## Checklist for a sending agent

- [ ] Tool list filtered to the task; destructive tools behind approval
- [ ] Read-back after every send, signer compared to intent
- [ ] Webhook for completion; no polling
- [ ] Sandbox key in development; `event.environment` checked in production
- [ ] One API key per agent, held in the executor only
- [ ] Duplicate check before every send
- [ ] Business-rule validation in the executor
- [ ] Agent-side log of prompt, tool calls, approvals and document IDs
