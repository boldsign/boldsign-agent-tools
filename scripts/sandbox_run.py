"""
Sandbox verification of the 16 tool definitions against the BoldSign API.

Runs each tool through src/executor.py and records the result in
scripts/sandbox_run_results.md.

The run is split into phases so that a person can confirm before anything is
sent:

    python3 scripts/sandbox_run.py read                      # steps 1-11, read only
    python3 scripts/sandbox_run.py template --signer-email you@example.com
                                                             # steps 12-15, sends one document
    python3 scripts/sandbox_run.py upload --signer-email you@example.com --pdf-url https://...
                                                             # step 16, sends one document, then revokes it
    python3 scripts/sandbox_run.py only TOOL [--signer-email ...] [--pdf-url ...]
                                                             # re-run one tool after a fix

Options: --region US|EU|CA|AU (default US), --signer-name (default: the name of
the account user whose email matches --signer-email).

API key: by default api_key=None, for a cloud environment where a network
secret adds the X-API-KEY header at the proxy. For a local run pass
--use-env-key to read BOLDSIGN_API_KEY. The key is never printed or logged.

Every call is also appended, with an IST timestamp, to
scripts/sandbox_run_log.md.

IDs discovered in earlier phases are kept in scripts/.sandbox_run_state.json
(git-ignored).
"""
import argparse
import datetime
import json
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, "src"))

from executor import BoldSignExecutor  # noqa: E402

STATE_PATH = os.path.join(HERE, ".sandbox_run_state.json")
RESULTS_PATH = os.path.join(HERE, "sandbox_run_results.md")
LOG_PATH = os.path.join(HERE, "sandbox_run_log.md")
IST = datetime.timezone(datetime.timedelta(hours=5, minutes=30))


def log(text):
    stamp = datetime.datetime.now(IST).strftime("%d %b %Y %H:%M:%S IST")
    with open(LOG_PATH, "a", encoding="utf-8") as fh:
        fh.write(f"- {stamp}: {text}\n")

ORDER = [
    "list_templates", "get_template_properties", "list_documents",
    "list_team_documents", "list_behalf_documents", "list_contacts",
    "get_contact", "list_users", "get_user", "list_teams", "get_team",
    "send_document_from_template", "get_document_properties",
    "send_reminder_for_document_sign", "revoke_document", "send_document",
]
PHASES = {"read": ORDER[:11], "template": ORDER[11:15], "upload": ORDER[15:]}


def load_json(path, default):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as fh:
            return json.load(fh)
    return default


def save_json(path, data):
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)


def first(body, *keys):
    """Return the first item of a list response, trying common wrapper keys."""
    if isinstance(body, list):
        return body[0] if body else None
    if isinstance(body, dict):
        for k in keys + ("result", "results", "data", "items"):
            if isinstance(body.get(k), list):
                return body[k][0] if body[k] else None
    return None


def pick(obj, *keys):
    if not isinstance(obj, dict):
        return None
    for k in keys:
        if obj.get(k):
            return obj[k]
    return None


class Runner:
    def __init__(self, args):
        key = os.environ.get("BOLDSIGN_API_KEY") if args.use_env_key else None
        self.ex = BoldSignExecutor(api_key=key or None, region=args.region)
        self.args = args
        self.state = load_json(STATE_PATH, {})
        self.results = load_json(STATE_PATH + ".results", {})

    # ---- recording ----
    def record(self, tool, status, result, notes="", request=None, body=None):
        self.results[tool] = {"status": status, "result": result, "notes": notes}
        line = f"{tool}: {status} {result}" + (f" ({notes})" if notes else "")
        print(line)
        log(f"`{tool}` {status} {result}" + (f", {notes}" if notes else "")
            + (f", request `{request[0]} {request[1]}`" if request else ""))
        if result == "FAIL" and request:
            method, url = request
            print(f"  request: {method} {url}")
            print(f"  response: {json.dumps(body)[:2000]}")
            log(f"response body: `{json.dumps(body)[:1000]}`")

    def call(self, tool, arguments, ok=(200,), notes=""):
        method, url, _headers, _body = self.ex.build_request(tool, arguments)  # headers never printed
        resp = self.ex.call(tool, arguments)
        status = resp["status"]
        body = resp.get("body") if "body" in resp else resp.get("error")
        result = "PASS" if status in ok else "FAIL"
        self.record(tool, status, result, notes, (method, url), body)
        return status, body

    def skip(self, tool, notes):
        self.record(tool, "-", "SKIPPED", notes)

    # ---- signer ----
    def signer(self):
        email = self.args.signer_email
        if not email:
            sys.exit("--signer-email is required for this phase")
        name = self.args.signer_name or self.state.get("signer_names", {}).get(email.lower())
        return name or email.split("@")[0], email

    # ---- steps ----
    def list_templates(self):
        status, body = self.call("list_templates", {"pageSize": 5})
        if status != 200:
            return
        item = first(body)
        if status == 200 and not item:
            self.results["list_templates"]["notes"] = "empty list"
            self.save()
            sys.exit('No templates. Create a template named "Agent test NDA" with one signer role and one signature field, then re-run.')
        # Step 12 sends with one role, so prefer a template that has exactly one.
        items = body.get("result", []) if isinstance(body, dict) else []
        single = [t for t in items if len(t.get("signerDetails") or t.get("roles") or []) == 1]
        chosen = single[0] if single else item
        self.state["template_id"] = pick(chosen, "documentId", "templateId", "id")
        title = chosen.get("messageTitle") or chosen.get("title") if isinstance(chosen, dict) else None
        self.results["list_templates"]["notes"] = (
            f"{len(items)} template(s); using \"{title}\" ({'one role' if single else 'first in list'})")

    def get_template_properties(self):
        tid = self.state.get("template_id")
        if not tid:
            return self.skip("get_template_properties", "no template ID")
        status, body = self.call("get_template_properties", {"templateId": tid})
        if status == 200 and isinstance(body, dict):
            roles = body.get("roles") or []
            fields = sum(len(r.get("formFields") or []) for r in roles if isinstance(r, dict))
            self.results["get_template_properties"]["notes"] = f"{len(roles)} role(s), {fields} form field(s)"

    def list_documents(self):
        self.call("list_documents", {"pageSize": 5})

    def list_team_documents(self):
        status, _ = self.call("list_team_documents", {"pageSize": 5}, ok=(200, 401))
        self.results["list_team_documents"]["notes"] = (
            "sandbox user is admin" if status == 200 else "401: sandbox user is not an admin (expected)" if status == 401 else "")

    def list_behalf_documents(self):
        status, body = self.call("list_behalf_documents", {"pageSize": 5})
        if status == 200 and first(body) is None:
            self.results["list_behalf_documents"]["notes"] = "empty list"

    def list_contacts(self):
        status, body = self.call("list_contacts", {"pageSize": 5})
        self.state["contact_id"] = pick(first(body), "id", "contactId")
        if status == 200 and not self.state["contact_id"]:
            self.results["list_contacts"]["notes"] = "empty list"

    def get_contact(self):
        cid = self.state.get("contact_id")
        if not cid:
            return self.skip("get_contact", "no contacts in the sandbox account")
        self.call("get_contact", {"id": cid})

    def list_users(self):
        status, body = self.call("list_users", {"pageSize": 5})
        users = body.get("result") if isinstance(body, dict) else body
        names = {}
        for u in users or []:
            if isinstance(u, dict) and u.get("email"):
                full = " ".join(x for x in (u.get("firstName"), u.get("lastName")) if x) or u.get("name")
                if full:
                    names[u["email"].lower()] = full
        self.state["signer_names"] = names
        self.state["user_id"] = pick(first(body), "userId", "id")

    def get_user(self):
        uid = self.state.get("user_id")
        if not uid:
            return self.skip("get_user", "no user ID")
        self.call("get_user", {"userId": uid})

    def list_teams(self):
        _, body = self.call("list_teams", {"pageSize": 5})
        self.state["team_id"] = pick(first(body), "teamId", "id")

    def get_team(self):
        tid = self.state.get("team_id")
        if not tid:
            return self.skip("get_team", "no team ID")
        self.call("get_team", {"teamId": tid})

    def send_document_from_template(self):
        tid = self.state.get("template_id")
        if not tid:
            return self.skip("send_document_from_template", "no template ID, run the read phase first")
        name, email = self.signer()
        status, body = self.call("send_document_from_template", {
            "templateId": tid, "title": "Agent test",
            "roles": [{"roleIndex": 1, "signerName": name, "signerEmail": email}],
        }, ok=(200, 201))
        self.state["template_doc_id"] = pick(body, "documentId")
        if self.state["template_doc_id"]:
            self.results["send_document_from_template"]["notes"] = "documentId returned"

    def get_document_properties(self):
        did = self.state.get("template_doc_id")
        if not did:
            return self.skip("get_document_properties", "no document ID from step 12")
        status, body = self.call("get_document_properties", {"documentId": did})
        if status == 200 and isinstance(body, dict):
            signers = body.get("signerDetails") or []
            emails = [str(s.get("signerEmail", "")).lower() for s in signers]
            intended = (self.args.signer_email or "").lower()
            note = f"status {body.get('status')}, {len(signers)} signer(s)"
            if intended and intended not in emails:
                r = self.results["get_document_properties"]
                r["result"] = "FAIL"
                note += "; signer is NOT the address sent in step 12 (template default used)"
                log("`get_document_properties` signer check FAILED: document signer differs from the requested signer")
            else:
                note += ", signer matches the requested address"
            self.results["get_document_properties"]["notes"] = note

    def send_reminder_for_document_sign(self):
        did = self.state.get("template_doc_id")
        if not did:
            return self.skip("send_reminder_for_document_sign", "no document ID from step 12")
        self.call("send_reminder_for_document_sign", {"documentId": did, "message": "Test reminder"}, ok=(200, 204))

    def revoke_document(self):
        did = self.state.get("template_doc_id")
        if not did:
            return self.skip("revoke_document", "no document ID from step 12")
        self.call("revoke_document", {"documentId": did, "message": "Test revoke"}, ok=(200, 204))

    def send_document(self):
        if not self.args.pdf_url:
            sys.exit("--pdf-url is required for send_document")
        name, email = self.signer()
        status, body = self.call("send_document", {
            "title": "Agent test upload",
            "fileUrls": [self.args.pdf_url],
            "signers": [{
                "name": name, "emailAddress": email,
                "formFields": [{
                    "id": "sign1", "fieldType": "Signature", "pageNumber": 1,
                    "bounds": {"x": 50, "y": 50, "width": 150, "height": 40},
                }],
            }],
        }, ok=(200, 201))
        did = pick(body, "documentId")
        self.state["upload_doc_id"] = did
        if did:
            method, url, _h, _b = self.ex.build_request("revoke_document", {"documentId": did, "message": "Test revoke"})
            # Right after an upload send, BoldSign can answer 403 to a revoke while
            # the document is still being processed. Retry a few times.
            for attempt in range(1, 6):
                r = self.ex.call("revoke_document", {"documentId": did, "message": "Test revoke"})
                if r["status"] != 403:
                    break
                log(f"`revoke_document` (cleanup) attempt {attempt}: 403, retrying")
                time.sleep(3 * attempt)
            note = f"documentId returned; cleanup revoke_document {r['status']}"
            if r["status"] not in (200, 204):
                print(f"  cleanup revoke failed: {method} {url} {json.dumps(r.get('error'))[:1000]}")
            self.results["send_document"]["notes"] = note
            print(f"  {note}")
            log(f"`revoke_document` (cleanup of send_document) {r['status']}")

    # ---- output ----
    def save(self):
        save_json(STATE_PATH, self.state)
        save_json(STATE_PATH + ".results", self.results)
        lines = [
            "# Sandbox run results",
            "",
            f"Region: {self.args.region}. Executor built with the API key attached by the environment's network secret.",
            "",
            "| # | Tool | Status | Result | Notes |",
            "|---|---|---|---|---|",
        ]
        for i, tool in enumerate(ORDER, 1):
            r = self.results.get(tool, {"status": "", "result": "NOT RUN", "notes": ""})
            lines.append(f"| {i} | `{tool}` | {r['status']} | {r['result']} | {r['notes']} |")
        with open(RESULTS_PATH, "w", encoding="utf-8") as fh:
            fh.write("\n".join(lines) + "\n")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("phase", choices=list(PHASES) + ["only"])
    p.add_argument("tool", nargs="?")
    p.add_argument("--region", default="US", choices=["US", "EU", "CA", "AU"])
    p.add_argument("--signer-email")
    p.add_argument("--signer-name")
    p.add_argument("--pdf-url")
    p.add_argument("--use-env-key", action="store_true",
                   help="pass BOLDSIGN_API_KEY to the executor (local run); default api_key=None")
    args = p.parse_args()

    log(f"phase `{args.phase}`{' ' + args.tool if args.tool else ''} started, region {args.region}, "
        f"api_key={'from BOLDSIGN_API_KEY' if args.use_env_key else 'None (network secret)'}")
    runner = Runner(args)
    tools = [args.tool] if args.phase == "only" else PHASES[args.phase]
    try:
        for tool in tools:
            getattr(runner, tool)()
    finally:
        runner.save()


if __name__ == "__main__":
    main()
