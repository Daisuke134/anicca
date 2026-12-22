import assert from "node:assert/strict";
import { spawn } from "node:child_process";
import path from "node:path";
import test from "node:test";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const SERVER_PATH = path.join(__dirname, "mcp_server.mjs");

function sendBatch(requests) {
  return new Promise((resolve, reject) => {
    const child = spawn(process.execPath, [SERVER_PATH], {
      stdio: ["pipe", "pipe", "pipe"],
    });
    let stdout = "";
    let stderr = "";
    child.stdout.on("data", (chunk) => {
      stdout += chunk.toString("utf8");
    });
    child.stderr.on("data", (chunk) => {
      stderr += chunk.toString("utf8");
    });
    child.on("error", reject);
    child.on("close", (code) => {
      if (code !== 0) {
        reject(new Error(`MCP server exited with code ${code}: ${stderr}`));
        return;
      }
      const lines = stdout
        .split("\n")
        .map((l) => l.trim())
        .filter(Boolean)
        .map((l) => JSON.parse(l));
      resolve(lines);
    });
    for (const req of requests) {
      child.stdin.write(`${JSON.stringify(req)}\n`);
    }
    child.stdin.end();
  });
}

test("MCP stdio server handles initialize, tools/list, tools/call, and unknown tool error", async () => {
  const responses = await sendBatch([
    { jsonrpc: "2.0", id: 1, method: "initialize", params: {} },
    { jsonrpc: "2.0", method: "notifications/initialized" },
    { jsonrpc: "2.0", id: 2, method: "tools/list", params: {} },
    { jsonrpc: "2.0", id: 3, method: "tools/call", params: { name: "anicca_eval_list", arguments: {} } },
    { jsonrpc: "2.0", id: 4, method: "tools/call", params: { name: "anicca_eval_stack", arguments: {} } },
    {
      jsonrpc: "2.0",
      id: 5,
      method: "tools/call",
      params: { name: "anicca_outreach_audit", arguments: { target: "acme/model-v1" } },
    },
    { jsonrpc: "2.0", id: 6, method: "tools/call", params: { name: "nonexistent_tool", arguments: {} } },
  ]);

  const byId = new Map(responses.map((r) => [r.id, r]));

  assert.equal(byId.get(1)?.result?.serverInfo?.name, "anicca-company-cli");

  const toolNames = byId.get(2)?.result?.tools?.map((t) => t.name) || [];
  assert.ok(toolNames.includes("anicca_eval_list"));
  assert.ok(toolNames.includes("anicca_eval_stack"));
  assert.ok(toolNames.includes("anicca_outreach_audit"));

  const evalListPayload = JSON.parse(byId.get(3).result.content[0].text);
  assert.equal(evalListPayload.ok, true);
  assert.equal(evalListPayload.count, 4);
  assert.equal(evalListPayload.verifiers_adapter, true);

  const stackPayload = JSON.parse(byId.get(4).result.content[0].text);
  assert.equal(stackPayload.ok, true);
  assert.equal(stackPayload.connectors.length, 5);

  const auditPayload = JSON.parse(byId.get(5).result.content[0].text);
  assert.equal(auditPayload.ok, true);
  assert.equal(auditPayload.target, "acme/model-v1");

  assert.equal(byId.get(6)?.error?.code, -32602);
});
