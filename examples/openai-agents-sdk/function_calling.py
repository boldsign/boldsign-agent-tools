"""
OpenAI Agents SDK + BoldSign through function calling.

The tool definitions come from dist/openai-tools.json; execution goes through
src/executor.py, so the API key never reaches the model. Only a subset of the
16 tools is handed to the agent: the four the scenario needs.

    pip install "openai-agents==0.4.*"
    python3 examples/openai-agents-sdk/function_calling.py
"""
import asyncio
import json
import os
import sys
from pathlib import Path

from agents import Agent, FunctionTool, RunContextWrapper, Runner

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from executor import BoldSignExecutor  # noqa: E402

TOOLS_FILE = ROOT / "dist" / "openai-tools.json"
ALLOWED = {"list_templates", "send_document_from_template", "get_document_properties", "revoke_document"}

executor = BoldSignExecutor(api_key=os.environ.get("BOLDSIGN_API_KEY") or None,
                            region=os.environ.get("BOLDSIGN_REGION", "US"))


def make_tool(spec: dict) -> FunctionTool:
    fn = spec["function"]

    async def on_invoke(ctx: RunContextWrapper, arguments: str) -> str:
        result = executor.call(fn["name"], json.loads(arguments or "{}"))
        return json.dumps(result)

    return FunctionTool(
        name=fn["name"],
        description=fn["description"],
        params_json_schema=fn["parameters"],
        on_invoke_tool=on_invoke,
        strict_json_schema=False,
    )


def load_tools() -> list[FunctionTool]:
    specs = json.loads(TOOLS_FILE.read_text())
    return [make_tool(s) for s in specs if s["function"]["name"] in ALLOWED]


PROMPT = (
    'Find the template named "Template_Test_NDA". Send it to {name} at {email} with the title '
    '"Agent example". Then read the document back and confirm the signer email on it matches {email}. '
    "Report the document ID and the signer email. Finally revoke the document with the message "
    '"Example run, revoked" and confirm it is revoked.'
)


async def main() -> None:
    agent = Agent(
        name="BoldSign agent",
        instructions="You manage eSignature documents in BoldSign. Use the tools; never guess IDs. "
                     "After sending, always read the document back before reporting success.",
        tools=load_tools(),
        model=os.environ.get("OPENAI_MODEL", "gpt-4.1"),
    )
    prompt = PROMPT.format(name=os.environ["SIGNER_NAME"], email=os.environ["SIGNER_EMAIL"])
    result = await Runner.run(agent, prompt, max_turns=12)
    print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
