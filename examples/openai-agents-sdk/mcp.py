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
from agents.mcp import MCPServerStreamableHttp

MCP_URLS = {
    "US": "https://mcp.boldsign.com/mcp",
    "EU": "https://mcp-eu.boldsign.com/mcp",
    "CA": "https://mcp-ca.boldsign.com/mcp",
    "AU": "https://mcp-au.boldsign.com/mcp",
}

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
    url = MCP_URLS[os.environ.get("BOLDSIGN_REGION", "US")]

    async with MCPServerStreamableHttp(
        name="boldsign",
        params={"url": url, "headers": headers, "timeout": 60},
        cache_tools_list=True,
    ) as server:
        agent = Agent(
            name="BoldSign agent",
            instructions="You manage eSignature documents in BoldSign. Use the tools; never guess IDs. "
                         "After sending, always read the document back before reporting success.",
            mcp_servers=[server],
            model=os.environ.get("OPENAI_MODEL", "gpt-4.1"),
        )
        prompt = PROMPT.format(name=os.environ["SIGNER_NAME"], email=os.environ["SIGNER_EMAIL"])
        result = await Runner.run(agent, prompt, max_turns=12)
        print(result.final_output)


if __name__ == "__main__":
    asyncio.run(main())
