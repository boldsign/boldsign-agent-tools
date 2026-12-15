/**
 * Vercel AI SDK + BoldSign through the hosted MCP server.
 *
 * The AI SDK's MCP client discovers the tools from https://mcp.boldsign.com/mcp
 * over streamable HTTP. The API key goes in the X-API-Key header, or is
 * attached by a proxy when BOLDSIGN_API_KEY is unset.
 *
 *   npm install
 *   npx tsx examples/vercel-ai-sdk/mcp.ts
 */
import { generateText, stepCountIs } from "ai";
import { openai } from "@ai-sdk/openai";
import { experimental_createMCPClient as createMCPClient } from "@ai-sdk/mcp";
import { StreamableHTTPClientTransport } from "@modelcontextprotocol/sdk/client/streamableHttp.js";

const MCP_URL = "https://mcp.boldsign.com/mcp"; // one hosted URL; the account region is picked at sign-in
// The hosted MCP server is a gateway: it exposes search_tools, describe_tool,
// call_read_tool and call_tool, and the BoldSign operations (list_templates,
// send_document_from_template, ...) are found and run through them. So the
// agent must be allowed the gateway tools, and the operation-level limit is
// set in the instructions. For a hard, enforced limit to a few operations,
// use the function-calling example instead.
const GATEWAY_TOOLS = new Set(["search_tools", "describe_tool", "call_read_tool", "call_tool"]);

const INSTRUCTIONS =
  "You manage eSignature documents in BoldSign. " +
  "Use the tools; never guess IDs. " +
  "Through the BoldSign gateway you may run only these operations: list_templates, send_document_from_template, get_document_properties and revoke_document. " +
  "Use search_tools and describe_tool to find them, call_read_tool for the read-only ones and call_tool for the others. " +
  "Do not run any other operation. " +
  "After sending, always read the document back before reporting success.";

const headers: Record<string, string> = {};
if (process.env.BOLDSIGN_API_KEY) headers["X-API-Key"] = process.env.BOLDSIGN_API_KEY;

const mcp = await createMCPClient({
  transport: new StreamableHTTPClientTransport(new URL(MCP_URL), {
    requestInit: { headers },
  }),
});

try {
  const all = await mcp.tools();
  const tools = Object.fromEntries(Object.entries(all).filter(([n]) => GATEWAY_TOOLS.has(n)));

  const name = process.env.SIGNER_NAME!;
  const email = process.env.SIGNER_EMAIL!;
  const prompt =
    `Find the template named "Template_Test_NDA". Send it to ${name} at ${email} with the title ` +
    `"Agent example". Then read the document back and confirm the signer email on it matches ${email}. ` +
    `Report the document ID and the signer email. Finally revoke the document with the message ` +
    `"Example run, revoked" and confirm it is revoked.`;

  const { text } = await generateText({
    model: openai(process.env.OPENAI_MODEL ?? "gpt-4.1"),
    system: INSTRUCTIONS,
    prompt,
    tools,
    stopWhen: stepCountIs(12),
  });
  console.log(text);
} finally {
  await mcp.close();
}
