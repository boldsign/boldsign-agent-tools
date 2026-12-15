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
