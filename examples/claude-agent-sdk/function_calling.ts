/**
 * Claude + BoldSign through function calling.
 *
 * The Claude Agent SDK takes tools as MCP servers, so the clean way to use the
 * JSON definitions with Claude is the Anthropic Messages API tool loop: load
 * dist/anthropic-tools.json, pass the subset the task needs, and execute each
 * tool_use block with the TypeScript executor. The key never reaches the model.
 *
 *   npm install
 *   npx tsx examples/claude-agent-sdk/function_calling.ts
 */
import Anthropic from "@anthropic-ai/sdk";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { BoldSignExecutor } from "../shared/executor.js";

const here = dirname(fileURLToPath(import.meta.url));
const ALLOWED = new Set(["list_templates", "send_document_from_template", "get_document_properties", "revoke_document"]);

const allTools = JSON.parse(readFileSync(join(here, "..", "..", "dist", "anthropic-tools.json"), "utf8"));
const tools = allTools.filter((t: { name: string }) => ALLOWED.has(t.name));

const executor = new BoldSignExecutor(process.env.BOLDSIGN_API_KEY, process.env.BOLDSIGN_REGION ?? "US");
const client = new Anthropic();

const name = process.env.SIGNER_NAME!;
const email = process.env.SIGNER_EMAIL!;
const prompt =
  `Find the template named "Template_Test_NDA". Send it to ${name} at ${email} with the title ` +
  `"Agent example". Then read the document back and confirm the signer email on it matches ${email}. ` +
  `Report the document ID and the signer email. Finally revoke the document with the message ` +
  `"Example run, revoked" and confirm it is revoked.`;

const messages: Anthropic.MessageParam[] = [{ role: "user", content: prompt }];

for (let turn = 0; turn < 12; turn++) {
  const response = await client.messages.create({
    model: process.env.ANTHROPIC_MODEL ?? "claude-sonnet-4-5",
    max_tokens: 1024,
    system:
      "You manage eSignature documents in BoldSign. Use the tools; never guess IDs. " +
      "After sending, always read the document back before reporting success.",
    tools,
    messages,
  });
  messages.push({ role: "assistant", content: response.content });

  if (response.stop_reason !== "tool_use") {
    const text = response.content.find((b) => b.type === "text");
    console.log(text && text.type === "text" ? text.text : "(no text)");
    break;
  }

  const results: Anthropic.ToolResultBlockParam[] = [];
  for (const block of response.content) {
    if (block.type === "tool_use") {
      const out = await executor.call(block.name, block.input as Record<string, unknown>);
      results.push({ type: "tool_result", tool_use_id: block.id, content: JSON.stringify(out) });
    }
  }
  messages.push({ role: "user", content: results });
}
