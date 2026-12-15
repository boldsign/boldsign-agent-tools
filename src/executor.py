"""
Reference executor: turn a tool call (name + arguments) into a BoldSign REST
request, using only the mapping in dist/json-schema/index.json.

No third-party dependencies. Use it as-is in a function-calling loop, or copy
the build_request() logic into your own HTTP client.

    from executor import BoldSignExecutor
    ex = BoldSignExecutor(api_key=os.environ["BOLDSIGN_API_KEY"], region="US")
    result = ex.call("list_templates", {"pageSize": 5})

Set region to the data region of the BoldSign account (US, EU, CA, AU).

api_key may be None. Use that when the key is attached outside the process,
for example by a Claude Code cloud environment network secret that injects the
X-API-KEY header at the proxy; the executor then sends no key header itself.
"""
import json
import os
import urllib.error
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
INDEX_PATH = os.path.join(os.path.dirname(HERE), "dist", "json-schema", "index.json")


def _fold_template_roles(args):
    """send_document_from_template: lift flat signer fields into signerDetails,
    which is the shape the REST endpoint expects."""
    args = dict(args)
    roles = []
    for role in args.get("roles", []):
        role = dict(role)
        details = {}
        for key in ("signerName", "signerEmail", "signerOrder"):
            if key in role:
                details[key] = role.pop(key)
        if details:
            role["signerDetails"] = details
        roles.append(role)
    args["roles"] = roles
    return args


BODY_TRANSFORMS = {
    "send_document_from_template": _fold_template_roles,
}


class BoldSignExecutor:
    def __init__(self, api_key=None, region="US", index_path=INDEX_PATH, timeout=30):
        with open(index_path, encoding="utf-8") as fh:
            index = json.load(fh)
        self.base_url = index["base_urls"][region]
        self.tools = {t["name"]: t for t in index["tools"]}
        self.api_key = api_key
        self.timeout = timeout

    def build_request(self, name, arguments):
        tool = self.tools[name]
        rest = tool["rest"]
        args = dict(arguments or {})
        if name in BODY_TRANSFORMS:
            args = BODY_TRANSFORMS[name](args)

        if rest["query"] == "all":
            query_keys = list(args.keys())
        else:
            query_keys = [k for k in rest["query"] if k in args]

        query = []
        for k in query_keys:
            v = args.pop(k)
            if isinstance(v, list):
                query.extend((k, str(item)) for item in v)
            elif v is not None:
                query.append((k, str(v).lower() if isinstance(v, bool) else str(v)))

        url = self.base_url + rest["path"]
        if query:
            url += "?" + urllib.parse.urlencode(query)

        body = None
        headers = {"accept": "application/json"}
        if self.api_key:
            headers["X-API-KEY"] = self.api_key
        if rest["body"] == "json":
            body = json.dumps(args).encode("utf-8")
            headers["Content-Type"] = "application/json"
        return rest["method"], url, headers, body

    def call(self, name, arguments):
        method, url, headers, body = self.build_request(name, arguments)
        req = urllib.request.Request(url, data=body, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                raw = resp.read().decode("utf-8")
                return {"status": resp.status, "body": json.loads(raw) if raw else None}
        except urllib.error.HTTPError as err:
            raw = err.read().decode("utf-8", errors="replace")
            try:
                parsed = json.loads(raw)
            except ValueError:
                parsed = raw
            return {"status": err.code, "error": parsed}


if __name__ == "__main__":
    # Dry run: print the request that would be sent, without calling the API.
    ex = BoldSignExecutor(api_key="demo", region="US")
    for name, args in [
        ("list_templates", {"pageSize": 5, "templateType": "mytemplates"}),
        ("get_document_properties", {"documentId": "abc-123"}),
        ("send_reminder_for_document_sign", {"documentId": "abc-123", "receiverEmails": ["a@example.com"], "message": "Please sign"}),
        ("send_document_from_template", {
            "templateId": "tpl-1",
            "roles": [{"roleIndex": 1, "signerName": "Ada", "signerEmail": "ada@example.com"}],
            "title": "NDA",
        }),
    ]:
        method, url, headers, body = ex.build_request(name, args)
        print(method, url)
        if body:
            print("  body:", body.decode())
