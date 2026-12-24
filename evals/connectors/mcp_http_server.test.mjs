import test from "node:test";
import assert from "node:assert/strict";
import { createMcpHttpServer } from "./mcp_http_server.mjs";

async function startServer(options = {}) {
  const server = createMcpHttpServer(options);
  await new Promise((resolve) => server.listen(0, "127.0.0.1", resolve));
  const { port } = server.address();
  return {
    baseUrl: `http://127.0.0.1:${port}`,
    close: () => new Promise((resolve) => server.close(resolve)),
  };
}

test("MCP HTTP server exposes /healthz, /.well-known/mcp.json, and free JSON-RPC tools", async () => {
  const srv = await startServer({ x402Enabled: false });
  try {
    const healthRes = await fetch(`${srv.baseUrl}/healthz`);
    assert.equal(healthRes.status, 200);
    const health = await healthRes.json();
    assert.equal(health.ok, true);
    assert.ok(health.tools.includes("anicca_eval_list"));

    const manifestRes = await fetch(`${srv.baseUrl}/.well-known/mcp.json`);
    assert.equal(manifestRes.status, 200);
    const manifest = await manifestRes.json();
    assert.equal(manifest.transport, "streamable-http");
    assert.equal(manifest.endpoint, "/mcp");
    assert.ok(manifest.tools.some((t) => t.name === "anicca_outreach_audit" && t.tier === "paid"));

    const initRes = await fetch(`${srv.baseUrl}/mcp`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ jsonrpc: "2.0", id: 1, method: "initialize", params: {} }),
    });
    assert.equal(initRes.status, 200);
    const initJson = await initRes.json();
    assert.equal(initJson.result.serverInfo.name, "anicca-company-cli-http");

    const evalListRes = await fetch(`${srv.baseUrl}/mcp`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        jsonrpc: "2.0",
        id: 2,
        method: "tools/call",
        params: { name: "anicca_eval_list", arguments: {} },
      }),
    });
    assert.equal(evalListRes.status, 200);
    const evalListJson = await evalListRes.json();
    assert.equal(evalListJson.result.isError, false);
    const parsedPayload = JSON.parse(evalListJson.result.content[0].text);
    assert.equal(parsedPayload.ok, true);
    assert.ok(parsedPayload.count >= 5);
  } finally {
    await srv.close();
  }
});

test("MCP HTTP server enforces x402 HTTP 402 on paid tool and allows verified payment", async () => {
  const srv = await startServer({
    x402Enabled: true,
    x402PayTo: "0x000000000000000000000000000000000000dEaD",
    verifyPayment: async (header) => ({
      valid: header === "valid-x402-receipt-token",
      reason: header === "valid-x402-receipt-token" ? "ok" : "bad_receipt",
    }),
  });

  try {
    // Free tool remains HTTP 200 even with x402 enabled.
    const freeRes = await fetch(`${srv.baseUrl}/mcp`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        jsonrpc: "2.0",
        id: 10,
        method: "tools/call",
        params: { name: "anicca_bench_summary", arguments: {} },
      }),
    });
    assert.equal(freeRes.status, 200);

    // Paid tool without X-Payment returns HTTP 402 + X-Payment-Required.
    const unpaidRes = await fetch(`${srv.baseUrl}/mcp`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        jsonrpc: "2.0",
        id: 11,
        method: "tools/call",
        params: { name: "anicca_outreach_audit", arguments: { target: "test-model" } },
      }),
    });
    assert.equal(unpaidRes.status, 402);
    assert.ok(unpaidRes.headers.get("x-payment-required"));
    const unpaidBody = await unpaidRes.json();
    assert.equal(unpaidBody.x402Version, 1);
    assert.equal(unpaidBody.accepts[0].network, "base");
    assert.equal(unpaidBody.accepts[0].asset, "USDC");

    // Paid tool with invalid X-Payment still returns HTTP 402.
    const badPayRes = await fetch(`${srv.baseUrl}/mcp`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Payment": "tampered" },
      body: JSON.stringify({
        jsonrpc: "2.0",
        id: 12,
        method: "tools/call",
        params: { name: "anicca_outreach_audit", arguments: { target: "test-model" } },
      }),
    });
    assert.equal(badPayRes.status, 402);

    // Paid tool with verified X-Payment succeeds with deterministic audit output.
    const paidRes = await fetch(`${srv.baseUrl}/mcp`, {
      method: "POST",
      headers: { "Content-Type": "application/json", "X-Payment": "valid-x402-receipt-token" },
      body: JSON.stringify({
        jsonrpc: "2.0",
        id: 13,
        method: "tools/call",
        params: { name: "anicca_outreach_audit", arguments: { target: "test-model" } },
      }),
    });
    assert.equal(paidRes.status, 200);
    const paidJson = await paidRes.json();
    assert.equal(paidJson.result.isError, false);
    const audit = JSON.parse(paidJson.result.content[0].text);
    assert.equal(audit.ok, true);
    assert.equal(audit.target, "test-model");
    assert.ok(audit.total_tasks >= 5);
  } finally {
    await srv.close();
  }
});
