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

MCP_URL = "https://mcp.boldsign.com/mcp"  # one hosted URL; the account region is picked at sign-in

# The hosted MCP server is a gateway: it exposes search_tools, describe_tool,
# call_read_tool and call_tool, and the BoldSign operations (list_templates,
# send_document_from_template, ...) are found and run through them. So the
# agent must be allowed the gateway tools, and the operation-level limit is
# set in the instructions. For a hard, enforced limit to a few operations,
# use the function-calling example instead.
GATEWAY_TOOLS = {"search_tools", "describe_tool", "call_read_tool", "call_tool"}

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
    client = MultiServerMCPClient({
        "boldsign": {
            "transport": "streamable_http",
            "url": MCP_URL,
            "headers": headers,
        }
    })
    tools = [t for t in await client.get_tools() if t.name in GATEWAY_TOOLS]

    agent = create_agent(
        model=ChatOpenAI(model=os.environ.get("OPENAI_MODEL", "gpt-4.1"), temperature=0),
        tools=tools,
        system_prompt=INSTRUCTIONS,
    )
    prompt = PROMPT.format(name=os.environ["SIGNER_NAME"], email=os.environ["SIGNER_EMAIL"])
    result = await agent.ainvoke({"messages": [{"role": "user", "content": prompt}]})
    print(result["messages"][-1].content)


if __name__ == "__main__":
    asyncio.run(main())
