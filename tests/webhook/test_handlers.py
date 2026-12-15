"""Local tests for the webhook handlers and worker in docs/webhooks-for-agents.md.

Run from the repository root:
    pip install -r tests/webhook/requirements.txt
    (cd tests/webhook && npm ci)
    python3 -m pytest tests/webhook -v

No API key and no network: each handler runs on 127.0.0.1 with a made-up secret.
"""
import importlib.util
import json
import os
import re
import socket
import subprocess
import sys
import time
from pathlib import Path
from unittest import mock

import httpx
import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent
DOCS_PAGE = ROOT / "docs" / "webhooks-for-agents.md"
SAMPLES = HERE / "samples"
SECRET = "testsecret"
URL_PATH = "/boldsign/webhook"

sys.path.insert(0, str(HERE))
from sign import sign, signature  # noqa: E402


def sample(name: str) -> bytes:
    return (SAMPLES / f"{name}.json").read_bytes()


# ---------------------------------------------------------------- the code is the page's code

def test_extracted_code_matches_docs_page():
    blocks = re.findall(r"```(python|ts)\n(.*?)```", DOCS_PAGE.read_text(), re.S)
    assert [lang for lang, _ in blocks] == ["python", "python", "ts"]
    assert (HERE / "handler.py").read_text() == blocks[0][1]
    assert (HERE / "worker.py").read_text() == blocks[1][1]
    assert (HERE / "handler.ts").read_text() == blocks[2][1]


def test_samples_are_the_docs_samples_with_only_json_syntax_repaired():
    # The docs page's samples are not valid JSON (trailing and missing commas). The
    # *.docs.json files are the exact copies; *.json differ only in commas.
    for name in ("sent", "completed", "declined"):
        docs = (SAMPLES / f"{name}.docs.json").read_bytes()
        fixed = sample(name)
        with pytest.raises(json.JSONDecodeError):
            json.loads(docs)
        json.loads(fixed)
        assert docs.replace(b",", b"") == fixed.replace(b",", b"")


# ---------------------------------------------------------------- servers

def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def start(cmd, port, cwd):
    env = {**os.environ, "BOLDSIGN_WEBHOOK_SECRET": SECRET, "PORT": str(port)}
    proc = subprocess.Popen(cmd, cwd=cwd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    deadline = time.time() + 30
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"{cmd} exited: {proc.stderr.read().decode()}")
        try:
            socket.create_connection(("127.0.0.1", port), timeout=0.2).close()
            return proc
        except OSError:
            time.sleep(0.1)
    proc.kill()
    raise RuntimeError(f"{cmd} did not start on port {port}")


@pytest.fixture(scope="module", params=["python", "node"])
def base_url(request):
    port = free_port()
    if request.param == "python":
        cmd = [sys.executable, "-m", "uvicorn", "handler:app", "--host", "127.0.0.1", "--port", str(port)]
    else:
        cmd = [str(HERE / "node_modules" / ".bin" / "tsx"), "handler.ts"]
    proc = start(cmd, port, HERE)
    yield f"http://127.0.0.1:{port}"
    proc.terminate()
    proc.wait(timeout=10)


def post(base_url, body: bytes, headers: dict) -> int:
    headers = {"Content-Type": "application/json", **headers}
    return httpx.post(base_url + URL_PATH, content=body, headers=headers, timeout=10).status_code


def signed(body: bytes, age: int = 0, secret: str = SECRET) -> dict:
    return {"X-BoldSign-Signature": sign(secret, int(time.time()) - age, body)}


# ---------------------------------------------------------------- handler tests (both handlers)

def test_signed_completed_sample_returns_200(base_url):
    body = sample("completed")
    assert post(base_url, body, signed(body)) == 200


def test_one_byte_changed_returns_403(base_url):
    body = sample("completed")
    headers = signed(body)
    tampered = body.replace(b'"Completed"', b'"Completex"', 1)
    assert len(tampered) == len(body) and tampered != body
    assert post(base_url, tampered, headers) == 403


def test_other_secret_returns_403(base_url):
    body = sample("completed")
    assert post(base_url, body, signed(body, secret="not-the-secret")) == 403


def test_timestamp_301_seconds_old_returns_403(base_url):
    body = sample("completed")
    assert post(base_url, body, signed(body, age=301)) == 403


def test_timestamp_299_seconds_old_returns_200(base_url):
    body = sample("completed")
    assert post(base_url, body, signed(body, age=299)) == 200


def test_rotation_valid_s1_and_wrong_s0_returns_200(base_url):
    body = sample("completed")
    t = int(time.time())
    header = f"t={t}, s0={signature('old-or-wrong', t, body)}, s1={signature(SECRET, t, body)}"
    assert post(base_url, body, {"X-BoldSign-Signature": header}) == 200


def test_verification_event_without_signature_returns_200(base_url):
    assert post(base_url, b"{}", {"X-BoldSign-Event": "Verification"}) == 200


def test_reserialised_body_does_not_verify(base_url):
    # Why the handler must read raw bytes: the same JSON with other whitespace has
    # a different HMAC, so a framework that parses and re-serialises breaks verification.
    body = sample("completed")
    headers = signed(body)
    reserialised = json.dumps(json.loads(body), separators=(",", ":")).encode()
    assert json.loads(reserialised) == json.loads(body) and reserialised != body
    assert post(base_url, reserialised, headers) == 403


def test_missing_signature_returns_403(base_url):
    assert post(base_url, sample("completed"), {}) == 403


def test_malformed_signature_header_returns_403(base_url):
    body = sample("completed")
    assert post(base_url, body, {"X-BoldSign-Signature": "garbage"}) == 403
    assert post(base_url, body, {"X-BoldSign-Signature": f"t=abc, s0={signature(SECRET, 0, body)}"}) == 403


# ---------------------------------------------------------------- worker tests

@pytest.fixture
def worker(monkeypatch):
    spec = importlib.util.spec_from_file_location("worker_under_test", HERE / "worker.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    # The page's worker block continues the handler block, which imports os, and
    # leaves load_state and resume_agent to the reader. Supply them here.
    mod.os = os
    mod.load_state = lambda document_id: {"documentId": document_id, "deal": "D-1"}
    mod.resume_agent = mock.Mock()
    monkeypatch.setenv("BOLDSIGN_ENV", "Live")
    return mod


def event(name: str) -> dict:
    return json.loads(sample(name))


def test_worker_completed_resumes_with_signers(worker):
    ev = event("completed")
    worker.handle(ev)
    worker.resume_agent.assert_called_once_with(
        {"documentId": ev["data"]["documentId"], "deal": "D-1"},
        outcome="completed",
        signers=ev["data"]["signerDetails"],
    )


def test_worker_declined_resumes_with_decline_reason(worker):
    ev = event("declined")
    worker.handle(ev)
    worker.resume_agent.assert_called_once_with(
        {"documentId": ev["data"]["documentId"], "deal": "D-1"},
        outcome="declined",
        detail="declined",  # data.signerDetails[0].declineMessage in the sample
    )


def test_worker_sent_does_not_resume(worker, monkeypatch):
    monkeypatch.setenv("BOLDSIGN_ENV", "Test")  # the Sent sample is a Test event
    worker.handle(event("sent"))
    worker.resume_agent.assert_not_called()


def test_worker_ignores_duplicate_event_id(worker):
    ev = event("completed")
    worker.handle(ev)
    worker.handle(json.loads(json.dumps(ev)))
    assert worker.resume_agent.call_count == 1


def test_worker_ignores_other_environment(worker, monkeypatch):
    monkeypatch.setenv("BOLDSIGN_ENV", "Test")  # Completed sample is Live
    worker.handle(event("completed"))
    worker.resume_agent.assert_not_called()


def test_worker_ignores_unknown_document(worker):
    worker.load_state = lambda document_id: None
    worker.handle(event("completed"))
    worker.resume_agent.assert_not_called()
