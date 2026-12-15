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

const MCP_URL = "https://mcp.boldsign.com/mcp"; // one hosted URL; the account region is picked at sign-in

const name = process.env.SIGNER_NAME!;
const email = process.env.SIGNER_EMAIL!;
const prompt =
  `Find the template named "Template_Test_NDA". Send it to ${name} at ${email} with the title ` +
  `"Agent example". Then read the document back and confirm the signer email on it matches ${email}. ` +
  `Report the document ID and the signer email. Finally revoke the document with the message ` +
  `"Example run, revoked" and confirm it is revoked.`;

const INSTRUCTIONS =
  "You manage eSignature documents in BoldSign. " +
  "Use the tools; never guess IDs. " +
  "Through the BoldSign gateway you may run only these operations: list_templates, send_document_from_template, get_document_properties and revoke_document. " +
  "Use search_tools and describe_tool to find them, call_read_tool for the read-only ones and call_tool for the others. " +
  "Do not run any other operation. " +
  "After sending, always read the document back before reporting success.";

const headers: Record<string, string> = {};
if (process.env.BOLDSIGN_API_KEY) headers["X-API-Key"] = process.env.BOLDSIGN_API_KEY;

// The hosted MCP server is a gateway: it exposes search_tools, describe_tool,
// call_read_tool and call_tool, and the BoldSign operations (list_templates,
// send_document_from_template, ...) are found and run through them. So the
// agent must be allowed the gateway tools, and the operation-level limit is
// set in the instructions. For a hard, enforced limit to a few operations,
// use the function-calling example instead.
const allowed = ["search_tools", "describe_tool", "call_read_tool", "call_tool"].map((t) => `mcp__boldsign__${t}`);

for await (const message of query({
  prompt,
  options: {
    systemPrompt: INSTRUCTIONS,
    mcpServers: {
      boldsign: { type: "http", url: MCP_URL, headers },
    },
    allowedTools: allowed,
    // "default" means only the tools in allowedTools run without a prompt; anything else is denied in a headless run.
    permissionMode: "default",
    maxTurns: 12,
  },
})) {
  if (message.type === "result") {
    console.log(message.subtype === "success" ? message.result : `Stopped: ${message.subtype}`);
  }
}
