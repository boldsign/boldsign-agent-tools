/**
 * Vercel AI SDK + BoldSign through function calling.
 *
 * dist/openai-tools.json entries become AI SDK tools with jsonSchema() as the
 * input schema; execute() calls the TypeScript executor. Works with any
 * provider the AI SDK supports; this file uses OpenAI.
 *
 *   npm install
 *   npx tsx examples/vercel-ai-sdk/function_calling.ts
 */
import { generateText, tool, jsonSchema, stepCountIs } from "ai";
import { openai } from "@ai-sdk/openai";
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";
import { BoldSignExecutor } from "../shared/executor.js";

const here = dirname(fileURLToPath(import.meta.url));
const ALLOWED = new Set(["list_templates", "send_document_from_template", "get_document_properties", "revoke_document"]);

type Spec = { function: { name: string; description: string; parameters: Record<string, unknown> } };
const specs: Spec[] = JSON.parse(readFileSync(join(here, "..", "..", "dist", "openai-tools.json"), "utf8"));
const executor = new BoldSignExecutor(process.env.BOLDSIGN_API_KEY, process.env.BOLDSIGN_REGION ?? "US");

const tools = Object.fromEntries(
  specs
    .filter((s) => ALLOWED.has(s.function.name))
    .map((s) => [
      s.function.name,
      tool({
        description: s.function.description,
        inputSchema: jsonSchema<Record<string, unknown>>(s.function.parameters as never),
        execute: async (input) => executor.call(s.function.name, input),
      }),
    ]),
);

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
