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

const rpc = (baseUrl, body, headers = {}) =>
  fetch(`${baseUrl}/mcp`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...headers },
    body: JSON.stringify(body),
  });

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

    const initRes = await rpc(srv.baseUrl, { jsonrpc: "2.0", id: 1, method: "initialize", params: {} });
    assert.equal(initRes.status, 200);
    const initJson = await initRes.json();
    assert.equal(initJson.result.serverInfo.name, "anicca-company-cli-http");

    const evalListRes = await rpc(srv.baseUrl, {
      jsonrpc: "2.0",
      id: 2,
      method: "tools/call",
      params: { name: "anicca_eval_list", arguments: {} },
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

test("MCP HTTP server enforces x402 HTTP 402 on paid tool and settles verified payment", async () => {
  const srv = await startServer({
    x402Enabled: true,
    x402PayTo: "0x000000000000000000000000000000000000dEaD",
    verifyPayment: async (header) => ({
      valid: header === "valid-x402-receipt-token",
      reason: header === "valid-x402-receipt-token" ? "ok" : "bad_receipt",
    }),
    settlePayment: async (header) => ({
      success: header === "valid-x402-receipt-token",
      transaction: "0xsettled",
    }),
  });

  try {
    const freeRes = await rpc(srv.baseUrl, {
      jsonrpc: "2.0",
      id: 10,
      method: "tools/call",
      params: { name: "anicca_bench_summary", arguments: {} },
    });
    assert.equal(freeRes.status, 200);

    const unpaidRes = await rpc(srv.baseUrl, {
      jsonrpc: "2.0",
      id: 11,
      method: "tools/call",
      params: { name: "anicca_outreach_audit", arguments: { target: "test-model" } },
    });
    assert.equal(unpaidRes.status, 402);
    assert.ok(unpaidRes.headers.get("x-payment-required"));
    const unpaidBody = await unpaidRes.json();
    assert.equal(unpaidBody.x402Version, 1);
    assert.equal(unpaidBody.accepts[0].network, "base");
    assert.equal(unpaidBody.accepts[0].asset, "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913");
    assert.deepEqual(unpaidBody.accepts[0].extra, { name: "USD Coin", version: "2" });

    const badPayRes = await rpc(
      srv.baseUrl,
      {
        jsonrpc: "2.0",
        id: 12,
        method: "tools/call",
        params: { name: "anicca_outreach_audit", arguments: { target: "test-model" } },
      },
      { "X-Payment": "tampered" }
    );
    assert.equal(badPayRes.status, 402);

    const paidRes = await rpc(
      srv.baseUrl,
      {
        jsonrpc: "2.0",
        id: 13,
        method: "tools/call",
        params: { name: "anicca_outreach_audit", arguments: { target: "test-model" } },
      },
      { "X-Payment": "valid-x402-receipt-token" }
    );
    assert.equal(paidRes.status, 200);
    const paidJson = await paidRes.json();
    assert.equal(paidJson.result.isError, false);
    const audit = JSON.parse(paidJson.result.content[0].text);
    assert.equal(audit.ok, true);
    assert.equal(audit.target, "test-model");
    assert.ok(audit.total_tasks >= 5);
    assert.ok(paidRes.headers.get("x-payment-response"));
  } finally {
    await srv.close();
  }
});

test("remote callers cannot make the server read a host file via verdicts", async () => {
  const srv = await startServer({ x402Enabled: false });
  try {
    const listJson = await (await rpc(srv.baseUrl, { jsonrpc: "2.0", id: 1, method: "tools/list" })).json();
    const audit = listJson.result.tools.find((t) => t.name === "anicca_outreach_audit");
    assert.equal(audit.inputSchema.properties.verdicts, undefined);

    const res = await rpc(srv.baseUrl, {
      jsonrpc: "2.0",
      id: 2,
      method: "tools/call",
      params: { name: "anicca_outreach_audit", arguments: { target: "x", verdicts: "/etc/hostname" } },
    });
    const text = (await res.json()).result.content[0].text;
    assert.equal(JSON.parse(text).ok, true, "verdicts must be ignored, so the audit runs on defaults");
    assert.doesNotMatch(text, /etc\/hostname|SyntaxError/);
  } finally {
    await srv.close();
  }
});

test("tool failures return a generic error, not stderr, host paths or file contents", async () => {
  const srv = await startServer({
    x402Enabled: false,
    cliRunner: async () => {
      throw Object.assign(new Error("Command failed: /srv/secret/path\nSyntaxError: Unexpected token 's', \"secret-value\""), {
        code: 1,
        stderr: "secret-value",
      });
    },
  });
  try {
    const res = await rpc(srv.baseUrl, {
      jsonrpc: "2.0",
      id: 3,
      method: "tools/call",
      params: { name: "anicca_eval_list", arguments: {} },
    });
    const body = await res.json();
    assert.equal(body.result.isError, true);
    assert.doesNotMatch(body.result.content[0].text, /secret|\/srv\//);
  } finally {
    await srv.close();
  }
});

test("Origin is validated (DNS rebinding) and CORS is not wildcard", async () => {
  const srv = await startServer({ x402Enabled: false, allowedOrigins: ["https://aniccaai.com"] });
  try {
    const evil = await rpc(srv.baseUrl, { jsonrpc: "2.0", id: 4, method: "tools/list" }, { Origin: "http://evil.example" });
    assert.equal(evil.status, 403);

    const ok = await rpc(srv.baseUrl, { jsonrpc: "2.0", id: 5, method: "tools/list" }, { Origin: "https://aniccaai.com" });
    assert.equal(ok.status, 200);
    assert.equal(ok.headers.get("access-control-allow-origin"), "https://aniccaai.com");

    const noOrigin = await rpc(srv.baseUrl, { jsonrpc: "2.0", id: 6, method: "tools/list" });
    assert.equal(noOrigin.status, 200);
    assert.equal(noOrigin.headers.get("access-control-allow-origin"), null);
  } finally {
    await srv.close();
  }
});

test("paid tool is not served when settlement fails, and batches are rejected", async () => {
  const srv = await startServer({
    x402Enabled: true,
    x402PayTo: "0x000000000000000000000000000000000000dEaD",
    verifyPayment: async () => ({ valid: true }),
  });
  try {
    const res = await rpc(
      srv.baseUrl,
      { jsonrpc: "2.0", id: 7, method: "tools/call", params: { name: "anicca_outreach_audit", arguments: { target: "t" } } },
      { "X-Payment": "verified-but-unsettled" }
    );
    assert.equal(res.status, 402);
    assert.equal((await res.json()).settlementReason, "no_payment_settler_configured");

    const batch = await fetch(`${srv.baseUrl}/mcp`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify([{ jsonrpc: "2.0", id: 8, method: "ping" }]),
    });
    assert.equal(batch.status, 400);
  } finally {
    await srv.close();
  }
});
