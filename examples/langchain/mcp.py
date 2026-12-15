"""
LangChain + BoldSign through the hosted MCP server.

langchain-mcp-adapters turns the server's tools into LangChain tools. The API
key goes in the X-API-Key header, or is attached by a proxy when unset.

    pip install -r examples/langchain/requirements.txt
    python3 examples/langchain/mcp.py
"""
import asyncio
import os

from langchain.agents import create_agent
from langchain_mcp_adapters.client import MultiServerMCPClient
from langchain_openai import ChatOpenAI

MCP_URLS = {
    "US": "https://mcp.boldsign.com/mcp",
    "EU": "https://mcp-eu.boldsign.com/mcp",
    "CA": "https://mcp-ca.boldsign.com/mcp",
    "AU": "https://mcp-au.boldsign.com/mcp",
}
ALLOWED = {"list_templates", "send_document_from_template", "get_document_properties", "revoke_document"}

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
    client = MultiServerMCPClient({
        "boldsign": {
            "transport": "streamable_http",
            "url": MCP_URLS[os.environ.get("BOLDSIGN_REGION", "US")],
            "headers": headers,
        }
    })
    tools = [t for t in await client.get_tools() if t.name in ALLOWED]

    agent = create_agent(
        model=ChatOpenAI(model=os.environ.get("OPENAI_MODEL", "gpt-4.1"), temperature=0),
        tools=tools,
        system_prompt="You manage eSignature documents in BoldSign. Use the tools; never guess IDs. "
                      "After sending, always read the document back before reporting success.",
    )
    prompt = PROMPT.format(name=os.environ["SIGNER_NAME"], email=os.environ["SIGNER_EMAIL"])
    result = await agent.ainvoke({"messages": [{"role": "user", "content": prompt}]})
    print(result["messages"][-1].content)


if __name__ == "__main__":
    asyncio.run(main())
