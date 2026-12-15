"""
LangChain + BoldSign through function calling.

Each entry in dist/openai-tools.json becomes a StructuredTool whose args_schema
is the JSON Schema dict itself (LangChain 1.x accepts a dict). Execution goes
through src/executor.py.

    pip install -r examples/langchain/requirements.txt
    python3 examples/langchain/function_calling.py
"""
import json
import os
import sys
from pathlib import Path

from langchain.agents import create_agent
from langchain_core.tools import StructuredTool
from langchain_openai import ChatOpenAI

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from executor import BoldSignExecutor  # noqa: E402

ALLOWED = {"list_templates", "send_document_from_template", "get_document_properties", "revoke_document"}
executor = BoldSignExecutor(api_key=os.environ.get("BOLDSIGN_API_KEY") or None,
                            region=os.environ.get("BOLDSIGN_REGION", "US"))


def make_tool(spec: dict) -> StructuredTool:
    fn = spec["function"]
    tool_name = fn["name"]

    def run(**kwargs) -> str:
        return json.dumps(executor.call(tool_name, kwargs))

    return StructuredTool.from_function(
        func=run,
        name=tool_name,
        description=fn["description"],
        args_schema=fn["parameters"],
    )


tools = [make_tool(s) for s in json.loads((ROOT / "dist" / "openai-tools.json").read_text())
         if s["function"]["name"] in ALLOWED]

PROMPT = (
    'Find the template named "Template_Test_NDA". Send it to {name} at {email} with the title '
    '"Agent example". Then read the document back and confirm the signer email on it matches {email}. '
    "Report the document ID and the signer email. Finally revoke the document with the message "
    '"Example run, revoked" and confirm it is revoked.'
)

agent = create_agent(
    model=ChatOpenAI(model=os.environ.get("OPENAI_MODEL", "gpt-4.1"), temperature=0),
    tools=tools,
    system_prompt="You manage eSignature documents in BoldSign. Use the tools; never guess IDs. "
                  "After sending, always read the document back before reporting success.",
)

if __name__ == "__main__":
    prompt = PROMPT.format(name=os.environ["SIGNER_NAME"], email=os.environ["SIGNER_EMAIL"])
    result = agent.invoke({"messages": [{"role": "user", "content": prompt}]})
    print(result["messages"][-1].content)
