/**
 * TypeScript port of src/executor.py. No dependencies beyond Node 18+ (global fetch).
 *
 * Turns a tool call (name + arguments) into a BoldSign REST request using the
 * mapping in dist/json-schema/index.json. Pass apiKey undefined when a proxy
 * attaches the X-API-KEY header for you (Claude Code cloud network secret).
 */
import { readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

type Rest = { method: string; path: string; query: "all" | string[]; body: "json" | "none" };
type ToolEntry = { name: string; rest: Rest; annotations: { readOnly: boolean } };
type Index = { base_urls: Record<string, string>; tools: ToolEntry[] };

const here = dirname(fileURLToPath(import.meta.url));
const INDEX_PATH = join(here, "..", "..", "dist", "json-schema", "index.json");

export class BoldSignExecutor {
  private baseUrl: string;
  private tools: Map<string, ToolEntry>;

  constructor(private apiKey?: string, region = "US", indexPath = INDEX_PATH) {
    const index: Index = JSON.parse(readFileSync(indexPath, "utf8"));
    this.baseUrl = index.base_urls[region];
    this.tools = new Map(index.tools.map((t) => [t.name, t]));
  }

  buildRequest(name: string, args: Record<string, unknown>) {
    const tool = this.tools.get(name);
    if (!tool) throw new Error(`unknown tool ${name}`);
    const rest = tool.rest;
    const a: Record<string, unknown> = { ...(args ?? {}) };
    const queryKeys = rest.query === "all" ? Object.keys(a) : rest.query.filter((k) => k in a);
    const params = new URLSearchParams();
    for (const k of queryKeys) {
      const v = a[k];
      delete a[k];
      if (Array.isArray(v)) v.forEach((item) => params.append(k, String(item)));
      else if (v !== undefined && v !== null) params.append(k, String(v));
    }
    let url = this.baseUrl + rest.path;
    const qs = params.toString();
    if (qs) url += "?" + qs;
    const headers: Record<string, string> = { accept: "application/json" };
    if (this.apiKey) headers["X-API-KEY"] = this.apiKey;
    let body: string | undefined;
    if (rest.body === "json") {
      headers["Content-Type"] = "application/json";
      body = JSON.stringify(a);
    }
    return { method: rest.method, url, headers, body };
  }

  async call(name: string, args: Record<string, unknown>) {
    const { method, url, headers, body } = this.buildRequest(name, args);
    const res = await fetch(url, { method, headers, body });
    const text = await res.text();
    let parsed: unknown = text;
    try { parsed = text ? JSON.parse(text) : null; } catch { /* keep text */ }
    return res.ok ? { status: res.status, body: parsed } : { status: res.status, error: parsed };
  }
}
