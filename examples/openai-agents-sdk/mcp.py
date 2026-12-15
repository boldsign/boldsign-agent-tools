"""
OpenAI Agents SDK + BoldSign through the hosted MCP server.

The agent connects to https://mcp.boldsign.com/mcp over streamable HTTP. The
tools are discovered from the server; nothing is imported from dist/. The API
key goes in the X-API-KEY header (or is attached by a proxy when unset).

    pip install "openai-agents==0.4.*"
    python3 examples/openai-agents-sdk/mcp.py
"""
import asyncio
import os

from agents import Agent, Runner
from agents.mcp import MCPServerStreamableHttp, create_static_tool_filter

MCP_URL = "https://mcp.boldsign.com/mcp"  # one hosted URL; the account region is picked at sign-in

# The hosted MCP server is a gateway: it exposes search_tools, describe_tool,
# call_read_tool and call_tool, and the BoldSign operations (list_templates,
# send_document_from_template, ...) are found and run through them. So the
# agent must be allowed the gateway tools, and the operation-level limit is
# set in the instructions. For a hard, enforced limit to a few operations,
# use the function-calling example instead.
GATEWAY_TOOLS = ["search_tools", "describe_tool", "call_read_tool", "call_tool"]

INSTRUCTIONS = (
    "You manage eSignature documents in BoldSign. "
    "Use the tools; never guess IDs. "
    "Through the BoldSign gateway you may run only these operations: list_templates, send_document_from_template, get_document_properties and revoke_document. "
    "Use search_tools and describe_tool to find them, call_read_tool for the read-only ones and call_tool for the others. "
    "Do not run any other operation. "
    "After sending, always read the document back before reporting success."
)

PROMPT = (
    'Find the template named "Template_Test_NDA". Send it to {name} at {email} with the title '
    '"Agent example". Then read the document back and confirm the signer email on it matches {email}. '
    "Report the document ID and the signer email. Finally revoke the document with the message "
    '"Example run, revoked" and confirm it is revoked.'
)


async def main() -> None:
    headers = {}
    if os.environ.get("BOLDSIGN_API_KEY"):
        headers["X-API-Key"] = os.environ["BOLDSIGN_API_KEY"]
    url = MCP_URL

    async with MCPServerStreamableHttp(
        name="boldsign",
        params={"url": url, "headers": headers, "timeout": 60},
        cache_tools_list=True,
        tool_filter=create_static_tool_filter(allowed_tool_names=GATEWAY_TOOLS),
    ) as server:
        agent = Agent(
            name="BoldSign agent",
            instructions=INSTRUCTIONS,
            mcp_servers=[server],
            model=os.environ.get("OPENAI_MODEL", "gpt-4.1"),
        )
        prompt = PROMPT.format(name=os.environ["SIGNER_NAME"], email=os.environ["SIGNER_EMAIL"])
        result = await Runner.run(agent, prompt, max_turns=12)
        print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
