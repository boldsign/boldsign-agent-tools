"""Build an X-BoldSign-Signature header value the way BoldSign documents it.

Scheme (developers.boldsign.com/webhooks/verify-webhook-events):
    t=<unix seconds>, s0=<hex HMAC-SHA256(secret, f"{t}." + raw body)>
"""
import hashlib
import hmac


def signature(secret: str, timestamp: int, body: bytes) -> str:
    """Return the hex HMAC-SHA256 over `timestamp + "." + body`."""
    return hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()


def sign(secret: str, timestamp: int, body: bytes) -> str:
    """Return the full header value `t=<ts>, s0=<hex>`."""
    return f"t={timestamp}, s0={signature(secret, timestamp, body)}"


if __name__ == "__main__":
    import sys, time
    if len(sys.argv) != 3:
        sys.exit("usage: sign.py <secret> <body-file>")
    print(sign(sys.argv[1], int(time.time()), open(sys.argv[2], "rb").read()))
