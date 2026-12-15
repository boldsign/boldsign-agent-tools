---
title: "Completion by webhook: resume an agent when a document is signed"
description: "Let a BoldSign webhook wake your agent on Completed, Declined or SendFailed instead of polling document status."
---

An agent that sends a document should not wait for the signature by calling `get_document_properties` in a loop. Signing takes minutes to days, the loop burns the production rate limit (2,000 requests an hour per account), and most agent runtimes cannot stay alive that long. Register a webhook, acknowledge each event at once, and resume the agent's work from the event.

This page assumes you already send documents from an agent through the REST API, the MCP server or function calling. For the webhook basics (creating one, custom headers, testing) see the Webhooks section.

## The pattern

1. The agent sends the document and records the returned `documentId` with whatever state it needs later (the customer, the deal, the next step). Then it ends its run.
2. BoldSign posts an event to your endpoint when the document's state changes.
3. Your endpoint verifies the signature, returns 200 within 10 seconds, and queues the event.
4. A worker looks up the stored state by `documentId` and starts the next step: a new agent run with the outcome in its prompt, a workflow transition, or a plain function.

The agent never waits. It acts, stops, and is restarted by the event.

## Which events to subscribe to

Subscribe only to what changes the agent's next step. For a send-and-wait flow that is usually:

| Event | Meaning | What the worker typically does |
| --- | --- | --- |
| `Sent` | The request went out to recipients | Confirms the send really happened. Sending is asynchronous; the 201 from the send call means accepted, not sent. |
| `SendFailed` | The request could not be sent | Resume the agent with the failure so it can fix the input or alert a person |
| `Completed` | Every recipient has signed | Resume the agent: download the signed file, update the system of record, notify |
| `Declined` | A recipient refused | Resume the agent with the decline reason for a human decision |
| `Expired` | Nobody finished before expiry | Resume the agent to decide whether to resend or close |
| `Revoked` | The sender cancelled | Usually the agent itself did this; close the open state |

`Signed` fires per signer and `Viewed` fires per open; useful for progress displays, noisy for an agent. `DeliveryFailed` is worth subscribing to if signer addresses come from user input.

## The event payload

A document event has three top-level keys: `event`, `context` and `data`. For resuming an agent you need:

- `event.eventType`: one of the names above
- `event.id`: unique per delivery; use it to drop duplicates
- `event.environment`: `Test` or `Live`; never let a sandbox event resume a production flow
- `data.documentId`: the key to your stored state
- `data.status`: `InProgress`, `Completed`, `Declined`, `Revoked`, `Expired` and so on
- `data.signerDetails[]`: each signer's `status`, `emailAddress` and `name`, and `declineMessage` for a signer who declined
- `data.errorMessage` and `data.revokeMessage` when present

Sample payloads for every event are in the Webhooks section under sample event data.

## Verify before you trust

Every delivery carries an `X-BoldSign-Signature` header of the form `t=<unix seconds>, s0=<hex HMAC>` with an optional `s1=` during a secret rotation. Compute HMAC-SHA256 with your webhook's signing secret over the string `t + "." + rawBody` and compare it to `s0` (and `s1` if present) in constant time. Reject anything older than five minutes. Read the raw body before any JSON parsing; a reformatted body will not verify.

A delivery whose `X-BoldSign-Event` header is `Verification` is BoldSign checking that the endpoint exists; return 200 and ignore the body.

## Handler: Python

Dependencies: none beyond the standard library for verification; the example uses FastAPI for the route.

```python
import hashlib, hmac, json, os, time
from fastapi import FastAPI, Request, Response

SECRET = os.environ["BOLDSIGN_WEBHOOK_SECRET"].encode()
TOLERANCE = 300
app = FastAPI()


def verify(signature_header: str, raw_body: bytes) -> bool:
    try:
        parts = dict(p.strip().split("=", 1) for p in signature_header.split(","))
        t = parts["t"]
        if abs(time.time() - int(t)) > TOLERANCE:
            return False
    except (KeyError, ValueError):
        return False                               # missing or malformed header
    expected = hmac.new(SECRET, f"{t}.".encode() + raw_body, hashlib.sha256).hexdigest()
    return any(hmac.compare_digest(expected, parts[k]) for k in ("s0", "s1") if k in parts)


@app.post("/boldsign/webhook")
async def webhook(request: Request):
    if request.headers.get("X-BoldSign-Event") == "Verification":
        return Response(status_code=200)
    raw = await request.body()
    if not verify(request.headers.get("X-BoldSign-Signature", ""), raw):
        return Response(status_code=403)
    event = json.loads(raw)
    enqueue(event)               # hand off; do the work elsewhere
    return Response(status_code=200)


def enqueue(event: dict) -> None:
    """Put the event on your queue. Keep this fast; the 200 must go out within 10 seconds."""
    ...
```

Worker, run from the queue:

```python
SEEN = set()   # use a durable store in production, keyed by event id

def handle(event: dict) -> None:
    if event["event"]["id"] in SEEN:
        return
    SEEN.add(event["event"]["id"])
    if event["event"]["environment"] != os.environ.get("BOLDSIGN_ENV", "Live"):
        return
    kind = event["event"]["eventType"]
    doc = event["data"]
    state = load_state(doc["documentId"])         # what the agent stored when it sent
    if state is None:
        return                                     # not one of ours
    if kind == "Completed":
        resume_agent(state, outcome="completed", signers=doc["signerDetails"])
    elif kind in ("Declined", "Expired", "SendFailed"):
        reasons = [s["declineMessage"] for s in doc.get("signerDetails", []) if s.get("declineMessage")]
        resume_agent(state, outcome=kind.lower(), detail=doc.get("errorMessage") or "; ".join(reasons) or None)
```

For `Declined` the reason is each declining signer's `declineMessage`; `errorMessage` carries the reason for `SendFailed`.

`resume_agent` is wherever your agent lives: a new run of the same agent with "Document {id} is {outcome}" in the prompt and the same tools, or a direct call to the next function if no reasoning is needed.

## Handler: Node

```ts
import { createHmac, timingSafeEqual } from "node:crypto";
import express from "express";

const SECRET = process.env.BOLDSIGN_WEBHOOK_SECRET!;
const app = express();

function verify(header: string, raw: Buffer): boolean {
  const parts = Object.fromEntries(header.split(",").map((p) => p.trim().split("=", 2) as [string, string]));
  const t = parts.t;
  if (!t || Math.abs(Date.now() / 1000 - Number(t)) > 300) return false;
  const expected = createHmac("sha256", SECRET).update(`${t}.`).update(raw).digest("hex");
  return ["s0", "s1"].some((k) => parts[k] && safeEqual(expected, parts[k]));
}

function safeEqual(a: string, b: string): boolean {
  const x = Buffer.from(a), y = Buffer.from(b);
  return x.length === y.length && timingSafeEqual(x, y);
}

app.post("/boldsign/webhook", express.raw({ type: "*/*" }), (req, res) => {
  if (req.header("X-BoldSign-Event") === "Verification") return res.sendStatus(200);
  if (!verify(req.header("X-BoldSign-Signature") ?? "", req.body)) return res.sendStatus(403);
  enqueue(JSON.parse(req.body.toString("utf8")));
  res.sendStatus(200);
});

function enqueue(event: unknown): void {
  // Put the event on your queue. Keep this fast; the 200 must go out within 10 seconds.
}

app.listen(Number(process.env.PORT ?? 3000));
```

`express.raw` matters: a JSON body parser would re-serialise the body and the signature would never match.

## Delivery rules to design around

- Return 200 within 10 seconds. BoldSign treats anything slower as a failure.
- Failed deliveries are retried six times on a backoff schedule from 1 minute out to 24 hours. Because of retries, the same event can arrive more than once; drop duplicates by `event.id`.
- If every retry fails, the webhook goes into auto-disable: BoldSign watches it for 7 days, reactivates it if the endpoint responds again, and otherwise disables it and emails the admins. A dead endpoint therefore silently stops your agents a week later; alert on the admin emails.
- Order is not guaranteed across events. Decide from `data.status`, not from which event arrived last.

## Checklist

- [ ] The agent stores `documentId` with its state before its run ends
- [ ] The endpoint reads the raw body, verifies the signature and the timestamp, and returns 200 within 10 seconds
- [ ] Events are queued, deduplicated by `event.id` and checked for `environment`
- [ ] The worker resumes the agent on `Completed`, `Declined`, `Expired` and `SendFailed`
- [ ] Admin emails about webhook disablement go somewhere a person reads
- [ ] No polling loop anywhere in the agent

## Related

- Available events, sample event data and verification examples in seven languages: the Webhooks section of these docs
- Tool definitions for function calling and the agent examples: the BoldSign agent tools repository
- Guardrails for agents that send documents: the companion page
