"""
Validate the generated files.

    python3 -I src/validate.py

Checks
1. Every schema is a valid JSON Schema (draft 2020-12 metaschema).
2. Every schema is OpenAI strict-mode friendly: no anyOf/oneOf, every object
   has "type": "object" and "properties".
3. The OpenAI and Anthropic files carry the same tool names and parameter sets.
4. A realistic sample call for each tool validates against its schema.
5. Tool names match the 16 tools the MCP docs list (send_document stands in
   for the interactive start_sending_a_document).
"""
import json
import os
import sys

from jsonschema import Draft202012Validator

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")

MCP_DOCS_TOOLS = {
    "list_documents", "list_team_documents", "list_behalf_documents", "get_document_properties",
    "start_sending_a_document", "send_reminder_for_document_sign", "revoke_document",
    "list_templates", "get_template_properties", "send_document_from_template",
    "list_contacts", "get_contact", "list_users", "get_user", "list_teams", "get_team",
}

SAMPLES = {
    "list_documents": {"pageSize": 10, "status": ["WaitingForOthers"], "transmitType": "Sent"},
    "list_team_documents": {"pageSize": 10, "teamId": ["t1"]},
    "list_behalf_documents": {"pageSize": 10, "pageType": "BehalfOfMe"},
    "get_document_properties": {"documentId": "d1"},
    "send_document": {
        "title": "Order form",
        "fileUrls": ["https://example.com/order.pdf"],
        "signers": [{"name": "Ada", "emailAddress": "ada@example.com",
                     "formFields": [{"id": "sig1", "fieldType": "Signature", "pageNumber": 1,
                                     "bounds": {"x": 50, "y": 50, "width": 150, "height": 40}}]}],
        "expiryDays": 30,
    },
    "send_document_from_template": {
        "templateId": "tpl",
        "roles": [{"roleIndex": 1, "signerName": "Ada", "signerEmail": "ada@example.com",
                   "existingFormFields": [{"id": "amount", "value": "1200", "isReadOnly": True}]}],
        "reminderSettings": {"enableAutoReminder": True, "reminderDays": 3, "reminderCount": 2},
    },
    "send_reminder_for_document_sign": {"documentId": "d1", "receiverEmails": ["ada@example.com"]},
    "revoke_document": {"documentId": "d1", "message": "Superseded by v2"},
    "list_templates": {"pageSize": 5},
    "get_template_properties": {"templateId": "tpl"},
    "list_contacts": {"pageSize": 20, "contactType": "MyContacts"},
    "get_contact": {"id": "c1"},
    "list_users": {"pageSize": 20, "search": "ada"},
    "get_user": {"userId": "u1"},
    "list_teams": {"pageSize": 20},
    "get_team": {"teamId": "t1"},
}


def walk(node, path, problems):
    if isinstance(node, dict):
        for bad in ("anyOf", "oneOf", "allOf"):
            if bad in node:
                problems.append(f"{path}: uses {bad}")
        if node.get("type") == "object" and "properties" not in node:
            problems.append(f"{path}: object without properties")
        for k, v in node.items():
            walk(v, f"{path}/{k}", problems)
    elif isinstance(node, list):
        for i, v in enumerate(node):
            walk(v, f"{path}[{i}]", problems)


def main():
    with open(os.path.join(DIST, "openai-tools.json"), encoding="utf-8") as fh:
        openai_tools = json.load(fh)
    with open(os.path.join(DIST, "anthropic-tools.json"), encoding="utf-8") as fh:
        anthropic_tools = json.load(fh)

    failures = []

    oa = {t["function"]["name"]: t["function"]["parameters"] for t in openai_tools}
    an = {t["name"]: t["input_schema"] for t in anthropic_tools}
    if set(oa) != set(an):
        failures.append(f"name mismatch: {set(oa) ^ set(an)}")
    for name in oa:
        if oa[name] != an.get(name):
            failures.append(f"{name}: OpenAI and Anthropic schemas differ")

    expected = (MCP_DOCS_TOOLS - {"start_sending_a_document"}) | {"send_document"}
    if set(oa) != expected:
        failures.append(f"tool set differs from MCP docs: {set(oa) ^ expected}")

    for name, schema in oa.items():
        try:
            Draft202012Validator.check_schema(schema)
        except Exception as exc:  # noqa: BLE001
            failures.append(f"{name}: invalid schema: {exc}")
            continue
        problems = []
        walk(schema, name, problems)
        failures.extend(problems)
        sample = SAMPLES.get(name)
        if sample is None:
            failures.append(f"{name}: no sample call")
            continue
        errors = sorted(Draft202012Validator(schema).iter_errors(sample), key=str)
        for err in errors:
            failures.append(f"{name}: sample invalid: {err.message} at {list(err.path)}")

    for name in os.listdir(os.path.join(DIST, "json-schema")):
        if name == "index.json":
            continue
        with open(os.path.join(DIST, "json-schema", name), encoding="utf-8") as fh:
            Draft202012Validator.check_schema(json.load(fh))

    if failures:
        print("FAILED")
        for f in failures:
            print(" -", f)
        sys.exit(1)
    print(f"OK: {len(oa)} tools, schemas valid, strict-mode clean, samples validate, OpenAI == Anthropic")


if __name__ == "__main__":
    main()
