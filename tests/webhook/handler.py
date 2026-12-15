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
