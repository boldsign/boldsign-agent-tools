"""
Generate the three distributable formats from tools_source.py.

    python3 -I src/generate.py

Outputs (all under dist/):
  openai-tools.json      list of {"type":"function","function":{...}} for the OpenAI
                         Chat Completions / Responses / Agents SDK tools array
  anthropic-tools.json   list of {"name","description","input_schema"} for the
                         Anthropic Messages API / Claude Agent SDK tools array
  json-schema/<tool>.json   one JSON Schema document per tool, with the REST
                            mapping under x-boldsign-rest
  json-schema/index.json    manifest: every tool, category, annotations, REST mapping
  tools-rest-mapping.md     human-readable mapping table
"""
import copy
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
from tools_source import TOOLS, BASE_URLS  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST = os.path.join(ROOT, "dist")
SCHEMA_DIR = os.path.join(DIST, "json-schema")
VERSION = "1.0.0"
SCHEMA_URI = "https://json-schema.org/draft/2020-12/schema"


def openai_tool(tool):
    return {
        "type": "function",
        "function": {
            "name": tool["name"],
            "description": tool["description"],
            "parameters": copy.deepcopy(tool["parameters"]),
        },
    }


def anthropic_tool(tool):
    return {
        "name": tool["name"],
        "description": tool["description"],
        "input_schema": copy.deepcopy(tool["parameters"]),
    }


def json_schema(tool):
    schema = copy.deepcopy(tool["parameters"])
    schema = {
        "$schema": SCHEMA_URI,
        "$id": f"https://developers.boldsign.com/boldsign-agent-tools/{VERSION}/{tool['name']}.json",
        "title": tool["title"],
        "description": tool["description"],
        **schema,
        "x-boldsign-category": tool["category"],
        "x-boldsign-annotations": tool["annotations"],
        "x-boldsign-rest": tool["rest"],
    }
    return schema


def rest_cell(rest):
    q = rest["query"]
    if q == "all":
        q = "all properties"
    elif not q:
        q = "none"
    else:
        q = ", ".join(q)
    return f"`{rest['method']} {rest['path']}`", q, rest["body"]


def write(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False)
        fh.write("\n")


def main():
    names = [t["name"] for t in TOOLS]
    assert len(names) == len(set(names)), "duplicate tool names"

    write(os.path.join(DIST, "openai-tools.json"), [openai_tool(t) for t in TOOLS])
    write(os.path.join(DIST, "anthropic-tools.json"), [anthropic_tool(t) for t in TOOLS])

    for t in TOOLS:
        write(os.path.join(SCHEMA_DIR, f"{t['name']}.json"), json_schema(t))

    index = {
        "version": VERSION,
        "source": "https://developers.boldsign.com/boldsign-mcp-server/tools/",
        "base_urls": BASE_URLS,
        "auth": {"header": "X-API-KEY", "docs": "https://developers.boldsign.com/authentication/api-key"},
        "tools": [
            {
                "name": t["name"],
                "title": t["title"],
                "category": t["category"],
                "annotations": t["annotations"],
                "rest": t["rest"],
                "schema": f"json-schema/{t['name']}.json",
            }
            for t in TOOLS
        ],
    }
    write(os.path.join(SCHEMA_DIR, "index.json"), index)

    lines = [
        "# BoldSign agent tools: REST mapping",
        "",
        f"Version {VERSION}. {len(TOOLS)} tools, matching the hosted MCP server's tool list.",
        "",
        "Base URL by data region: " + ", ".join(f"{k} `{v}`" for k, v in BASE_URLS.items()) + ".",
        "Authentication: `X-API-KEY: <api key>` header on every request.",
        "",
        "| Tool | Category | Read only | REST endpoint | Query string | Body | Docs |",
        "|---|---|---|---|---|---|---|",
    ]
    for t in TOOLS:
        ep, q, body = rest_cell(t["rest"])
        ro = "yes" if t["annotations"]["readOnly"] else "no"
        lines.append(f"| `{t['name']}` | {t['category']} | {ro} | {ep} | {q} | {body} | [docs]({t['rest']['docs']}) |")
    with open(os.path.join(DIST, "tools-rest-mapping.md"), "w", encoding="utf-8") as fh:
        fh.write("\n".join(lines) + "\n")

    print(f"wrote {len(TOOLS)} tools to {DIST}")


if __name__ == "__main__":
    main()
