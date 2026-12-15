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

const MCP_URLS: Record<string, string> = {
  US: "https://mcp.boldsign.com/mcp",
  EU: "https://mcp-eu.boldsign.com/mcp",
  CA: "https://mcp-ca.boldsign.com/mcp",
  AU: "https://mcp-au.boldsign.com/mcp",
};
const ALLOWED = new Set(["list_templates", "send_document_from_template", "get_document_properties", "revoke_document"]);

const headers: Record<string, string> = {};
if (process.env.BOLDSIGN_API_KEY) headers["X-API-Key"] = process.env.BOLDSIGN_API_KEY;

const mcp = await createMCPClient({
  transport: new StreamableHTTPClientTransport(new URL(MCP_URLS[process.env.BOLDSIGN_REGION ?? "US"]), {
    requestInit: { headers },
  }),
});

try {
  const all = await mcp.tools();
  const tools = Object.fromEntries(Object.entries(all).filter(([n]) => ALLOWED.has(n)));

  const name = process.env.SIGNER_NAME!;
  const email = process.env.SIGNER_EMAIL!;
  const prompt =
    `Find the template named "Template_Test_NDA". Send it to ${name} at ${email} with the title ` +
    `"Agent example". Then read the document back and confirm the signer email on it matches ${email}. ` +
    `Report the document ID and the signer email. Finally revoke the document with the message ` +
    `"Example run, revoked" and confirm it is revoked.`;

  const { text } = await generateText({
    model: openai(process.env.OPENAI_MODEL ?? "gpt-4.1"),
    system:
      "You manage eSignature documents in BoldSign. Use the tools; never guess IDs. " +
      "After sending, always read the document back before reporting success.",
    prompt,
    tools,
    stopWhen: stepCountIs(12),
  });
  console.log(text);
} finally {
  await mcp.close();
}
