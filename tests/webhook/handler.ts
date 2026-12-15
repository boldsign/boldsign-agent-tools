import { createHmac, timingSafeEqual } from "node:crypto";
import express from "express";

const SECRET = process.env.BOLDSIGN_WEBHOOK_SECRET!;
const app = express();

function verify(header: string, raw: Buffer): boolean {
  const parts = Object.fromEntries(header.split(",").map((p) => p.trim().split("=", 2) as [string, string]));
  const t = parts.t;
  if (!t || Math.abs(Date.now() / 1000 - Number(t)) > 300) return false;
  const expected = createHmac("sha256", SECRET).update(`${t}.`).update(raw).digest("hex");
  return ["s0", "s1"].some((k) => parts[k] && safeEqual(expected, parts[k]));
}

function safeEqual(a: string, b: string): boolean {
  const x = Buffer.from(a), y = Buffer.from(b);
  return x.length === y.length && timingSafeEqual(x, y);
}

app.post("/boldsign/webhook", express.raw({ type: "*/*" }), (req, res) => {
  if (req.header("X-BoldSign-Event") === "Verification") return res.sendStatus(200);
  if (!verify(req.header("X-BoldSign-Signature") ?? "", req.body)) return res.sendStatus(403);
  enqueue(JSON.parse(req.body.toString("utf8")));
  res.sendStatus(200);
});

function enqueue(event: unknown): void {
  // Put the event on your queue. Keep this fast; the 200 must go out within 10 seconds.
}

app.listen(Number(process.env.PORT ?? 3000));
