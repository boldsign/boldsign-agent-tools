/**
 * Claude Agent SDK + BoldSign through the hosted MCP server.
 *
 * The SDK discovers the tools from https://mcp.boldsign.com/mcp. Only the four
 * tools the scenario needs are allowed. The API key goes in the X-API-Key
 * header, or is attached by a proxy when BOLDSIGN_API_KEY is unset.
 *
 *   npm install
 *   npx tsx examples/claude-agent-sdk/mcp.ts
 */
import { query } from "@anthropic-ai/claude-agent-sdk";

const MCP_URLS: Record<string, string> = {
  US: "https://mcp.boldsign.com/mcp",
  EU: "https://mcp-eu.boldsign.com/mcp",
  CA: "https://mcp-ca.boldsign.com/mcp",
  AU: "https://mcp-au.boldsign.com/mcp",
};

const name = process.env.SIGNER_NAME!;
const email = process.env.SIGNER_EMAIL!;
const prompt =
  `Find the template named "Template_Test_NDA". Send it to ${name} at ${email} with the title ` +
  `"Agent example". Then read the document back and confirm the signer email on it matches ${email}. ` +
  `Report the document ID and the signer email. Finally revoke the document with the message ` +
  `"Example run, revoked" and confirm it is revoked.`;

const headers: Record<string, string> = {};
if (process.env.BOLDSIGN_API_KEY) headers["X-API-Key"] = process.env.BOLDSIGN_API_KEY;

const allowed = ["list_templates", "send_document_from_template", "get_document_properties", "revoke_document"]
  .map((t) => `mcp__boldsign__${t}`);

for await (const message of query({
  prompt,
  options: {
    systemPrompt:
      "You manage eSignature documents in BoldSign. Use the tools; never guess IDs. " +
      "After sending, always read the document back before reporting success.",
    mcpServers: {
      boldsign: { type: "http", url: MCP_URLS[process.env.BOLDSIGN_REGION ?? "US"], headers },
    },
    allowedTools: allowed,
    permissionMode: "bypassPermissions",
    maxTurns: 12,
  },
})) {
  if (message.type === "result") {
    console.log(message.subtype === "success" ? message.result : `Stopped: ${message.subtype}`);
  }
}
