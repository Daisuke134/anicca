#!/usr/bin/env node
/**
 * Zero-dependency Streamable HTTP MCP (Model Context Protocol) JSON-RPC 2.0 server
 * with optional x402 HTTP 402 paywall gating + settlement for paid diagnostic tools.
 *
 * Endpoints:
 *   GET  /healthz              -> liveness & tool inventory
 *   GET  /.well-known/mcp.json -> MCP discovery & x402 pricing manifest
 *   POST /mcp                  -> JSON-RPC 2.0 (initialize, ping, tools/list, tools/call)
 *
 * Usage:
 *   node evals/connectors/mcp_http_server.mjs --port 8787
 *   ANICCA_X402_ENABLED=1 ANICCA_X402_PAY_TO=0x... node evals/connectors/mcp_http_server.mjs
 */

import http from "node:http";
import { execFile } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..", "..");
const CLI_PATH = path.join(REPO_ROOT, "bin", "anicca-cli.mjs");

export const PROTOCOL_VERSION = "2024-11-05";
export const SERVER_INFO = {
  name: "anicca-company-cli-http",
  version: "0.4.0",
};

const MAX_BODY_BYTES = 256 * 1024;
const DEFAULT_PAID_PRICE_USDC_ATOMIC = "50000"; // $0.05 USDC (6 decimals)
// Same asset as the live aniccaai.com x402 seller (products/anicca-products/apps/landing/netlify/functions/_x402.js):
// the x402 "exact" scheme needs the token contract address and its EIP-712 name/version, not a ticker.
const USDC_BASE = "0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913";
const USDC_EIP712 = { name: "USD Coin", version: "2" };

// Safe allowlist of deterministic, non-destructive CLI tools exposed over MCP HTTP.
export const TOOL_RUNNERS = {
  anicca_eval_list: {
    description: "List Harbor + Prime verifiers ManagerBench tasks",
    tier: "free",
    inputSchema: { type: "object", properties: {} },
    buildArgs: () => ["eval", "list", "--json"],
  },
  anicca_eval_stack: {
    description: "Inspect closed-loop OSS connector stack (edsl/concordia/oasis/dowhy/obp)",
    tier: "free",
    inputSchema: { type: "object", properties: {} },
    buildArgs: () => ["eval", "stack", "--json"],
  },
  anicca_bench_summary: {
    description: "Print measured benchmark counts from /open/benchmarks/data.json",
    tier: "free",
    inputSchema: { type: "object", properties: {} },
    buildArgs: () => ["bench", "summary", "--json"],
  },
  anicca_outreach_audit: {
    description:
      "Run Value-First ManagerBench diagnostic package for a target model (offline/deterministic, zero-PII)",
    tier: "paid",
    priceUsdcAtomic: DEFAULT_PAID_PRICE_USDC_ATOMIC,
    inputSchema: {
      type: "object",
      properties: {
        // No `verdicts` path over HTTP: a caller-chosen server path lets anyone read files on the host.
        target: { type: "string", description: "Target org or model identifier" },
      },
      required: ["target"],
    },
    buildArgs: (args = {}) => {
      if (typeof args.target !== "string" || !args.target.trim()) {
        throw new Error("Parameter 'target' must be a non-empty string");
      }
      return ["outreach", "audit", "--target", args.target.trim(), "--json"];
    },
  },
  anicca_mcp_manifest: {
    description: "Export every registered Anicca CLI command as an MCP tools/list JSON manifest",
    tier: "free",
    inputSchema: { type: "object", properties: {} },
    buildArgs: () => ["mcp", "manifest", "--json"],
  },
};

// Async so one slow tool call does not block every other HTTP request for up to 30 s.
function runCli(args) {
  return new Promise((resolve, reject) => {
    execFile(
      process.execPath,
      [CLI_PATH, ...args],
      { cwd: REPO_ROOT, encoding: "utf8", timeout: 30_000, maxBuffer: 4 * 1024 * 1024 },
      (err, stdout) => (err ? reject(err) : resolve(String(stdout).trim()))
    );
  });
}

// MCP Streamable HTTP: servers MUST validate Origin to stop DNS rebinding
// (https://modelcontextprotocol.io/specification/2025-06-18/basic/transports#security-warning).
// Requests without Origin (server-to-server agents) pass; browser origins must be allow-listed.
function originAllowed(req, allowedOrigins) {
  const origin = req.headers.origin;
  if (!origin) return true;
  return allowedOrigins.includes(origin);
}

function corsHeaders(req, allowedOrigins) {
  const origin = req.headers.origin;
  if (!origin || !allowedOrigins.includes(origin)) return {};
  return {
    "Access-Control-Allow-Origin": origin,
    Vary: "Origin",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization, X-Payment, Mcp-Protocol-Version",
    "Access-Control-Expose-Headers": "X-Payment-Required, X-Payment-Response",
  };
}

function sendJson(res, statusCode, payload, extraHeaders = {}) {
  const body = JSON.stringify(payload);
  res.writeHead(statusCode, {
    "Content-Type": "application/json; charset=utf-8",
    ...extraHeaders,
  });
  res.end(body);
}

function readJsonBody(req) {
  return new Promise((resolve, reject) => {
    let size = 0;
    const chunks = [];
    req.on("data", (chunk) => {
      size += chunk.length;
      if (size > MAX_BODY_BYTES) {
        reject(Object.assign(new Error("Request body too large"), { statusCode: 413 }));
        req.destroy();
        return;
      }
      chunks.push(chunk);
    });
    req.on("end", () => {
      const raw = Buffer.concat(chunks).toString("utf8").trim();
      if (!raw) {
        reject(Object.assign(new Error("Empty JSON-RPC request body"), { statusCode: 400 }));
        return;
      }
      try {
        resolve(JSON.parse(raw));
      } catch {
        reject(Object.assign(new Error("Parse error"), { statusCode: 400, jsonRpcCode: -32700 }));
      }
    });
    req.on("error", reject);
  });
}

function buildPaymentRequirement(toolName, spec, options) {
  return {
    x402Version: 1,
    error: `Payment required to invoke paid MCP tool '${toolName}'`,
    accepts: [
      {
        scheme: "exact",
        network: options.x402Network,
        asset: options.x402Asset,
        maxAmountRequired: spec.priceUsdcAtomic || DEFAULT_PAID_PRICE_USDC_ATOMIC,
        resource: `/mcp#${toolName}`,
        description: spec.description,
        mimeType: "application/json",
        payTo: options.x402PayTo,
        maxTimeoutSeconds: 60,
        extra: USDC_EIP712,
      },
    ],
  };
}

export function createMcpHttpServer(userOptions = {}) {
  const options = {
    x402Enabled:
      userOptions.x402Enabled !== undefined
        ? Boolean(userOptions.x402Enabled)
        : process.env.ANICCA_X402_ENABLED === "1",
    x402PayTo: userOptions.x402PayTo || process.env.ANICCA_X402_PAY_TO || "",
    x402Network: userOptions.x402Network || process.env.ANICCA_X402_NETWORK || "base",
    x402Asset: userOptions.x402Asset || process.env.ANICCA_X402_ASSET || USDC_BASE,
    allowedOrigins:
      userOptions.allowedOrigins ||
      (process.env.ANICCA_MCP_ALLOWED_ORIGINS || "")
        .split(",")
        .map((o) => o.trim())
        .filter(Boolean),
    // Fail-closed default when x402 is enabled without an explicit verifier callback.
    verifyPayment:
      typeof userOptions.verifyPayment === "function"
        ? userOptions.verifyPayment
        : async () => ({ valid: false, reason: "no_payment_verifier_configured" }),
    // Settle only after the tool succeeded, like the live seller; without a settler a paid call is refused.
    settlePayment:
      typeof userOptions.settlePayment === "function"
        ? userOptions.settlePayment
        : async () => ({ success: false, reason: "no_payment_settler_configured" }),
    cliRunner: typeof userOptions.cliRunner === "function" ? userOptions.cliRunner : runCli,
  };

  return http.createServer(async (req, res) => {
    const url = new URL(req.url || "/", "http://127.0.0.1");
    const cors = corsHeaders(req, options.allowedOrigins);
    const reply = (status, payload, extra = {}) => sendJson(res, status, payload, { ...cors, ...extra });

    if (!originAllowed(req, options.allowedOrigins)) {
      sendJson(res, 403, { ok: false, error: "Origin not allowed" });
      return;
    }

    if (req.method === "OPTIONS") {
      res.writeHead(204, cors);
      res.end();
      return;
    }

    if (req.method === "GET" && url.pathname === "/healthz") {
      reply(200, {
        ok: true,
        server: SERVER_INFO.name,
        version: SERVER_INFO.version,
        protocolVersion: PROTOCOL_VERSION,
        x402Enabled: options.x402Enabled,
        tools: Object.keys(TOOL_RUNNERS),
      });
      return;
    }

    if (req.method === "GET" && url.pathname === "/.well-known/mcp.json") {
      reply(200, {
        protocolVersion: PROTOCOL_VERSION,
        serverInfo: SERVER_INFO,
        transport: "streamable-http",
        endpoint: "/mcp",
        x402: {
          enabled: options.x402Enabled,
          network: options.x402Network,
          asset: options.x402Asset,
          payToConfigured: Boolean(options.x402PayTo),
        },
        tools: Object.entries(TOOL_RUNNERS).map(([name, spec]) => ({
          name,
          description: spec.description,
          tier: spec.tier,
          priceUsdcAtomic: spec.tier === "paid" ? spec.priceUsdcAtomic : "0",
          inputSchema: spec.inputSchema,
        })),
      });
      return;
    }

    if (req.method === "POST" && url.pathname === "/mcp") {
      let rpc;
      try {
        rpc = await readJsonBody(req);
      } catch (err) {
        if (err.jsonRpcCode === -32700) {
          reply(400, {
            jsonrpc: "2.0",
            id: null,
            error: { code: -32700, message: "Parse error" },
          });
        } else {
          reply(err.statusCode || 400, {
            ok: false,
            error: String(err?.message || err),
          });
        }
        return;
      }

      if (Array.isArray(rpc)) {
        // JSON-RPC batching was removed from MCP in 2025-06-18; answer instead of silently dropping it.
        reply(400, {
          jsonrpc: "2.0",
          id: null,
          error: { code: -32600, message: "Batch requests are not supported" },
        });
        return;
      }

      const { id, method, params } = rpc || {};
      if (id === undefined || id === null) {
        res.writeHead(202);
        res.end();
        return;
      }

      if (method === "initialize") {
        reply(200, {
          jsonrpc: "2.0",
          id,
          result: {
            protocolVersion: PROTOCOL_VERSION,
            capabilities: { tools: {} },
            serverInfo: SERVER_INFO,
          },
        });
        return;
      }

      if (method === "ping") {
        reply(200, { jsonrpc: "2.0", id, result: {} });
        return;
      }

      if (method === "tools/list") {
        const tools = Object.entries(TOOL_RUNNERS).map(([name, spec]) => ({
          name,
          description: spec.description,
          inputSchema: spec.inputSchema,
        }));
        reply(200, { jsonrpc: "2.0", id, result: { tools } });
        return;
      }

      if (method === "tools/call") {
        const toolName = params?.name;
        const spec = TOOL_RUNNERS[toolName];
        if (!spec) {
          reply(200, {
            jsonrpc: "2.0",
            id,
            error: { code: -32602, message: `Unknown or disabled MCP tool: ${String(toolName)}` },
          });
          return;
        }

        if (options.x402Enabled && spec.tier === "paid") {
          const paymentHeader = req.headers["x-payment"];
          const requirement = buildPaymentRequirement(toolName, spec, options);
          if (!paymentHeader || typeof paymentHeader !== "string") {
            reply(402, requirement, {
              "X-Payment-Required": Buffer.from(JSON.stringify(requirement)).toString("base64"),
            });
            return;
          }
          const verification = await options.verifyPayment(paymentHeader, requirement, {
            toolName,
            params,
          });
          if (!verification?.valid) {
            reply(
              402,
              { ...requirement, verificationReason: verification?.reason || "invalid_payment" },
              {
                "X-Payment-Required": Buffer.from(JSON.stringify(requirement)).toString("base64"),
              }
            );
            return;
          }
        }

        let output;
        try {
          const cliArgs = spec.buildArgs(params?.arguments || {});
          output = await options.cliRunner(cliArgs);
        } catch (err) {
          // Do not return stderr/stack: it leaks host paths and file contents to remote callers.
          const message = err && err.code === undefined && !err.stderr ? String(err.message || err) : "Tool execution failed";
          process.stderr.write(`${JSON.stringify({ event: "mcp_tool_error", tool: toolName, error: String(err?.message || err) })}\n`);
          reply(200, {
            jsonrpc: "2.0",
            id,
            result: {
              content: [{ type: "text", text: JSON.stringify({ ok: false, error: message }) }],
              isError: true,
            },
          });
          return;
        }

        const extra = {};
        if (options.x402Enabled && spec.tier === "paid") {
          const requirement = buildPaymentRequirement(toolName, spec, options);
          const settled = await options.settlePayment(req.headers["x-payment"], requirement, { toolName, params });
          if (!settled?.success) {
            reply(
              402,
              { ...requirement, settlementReason: settled?.reason || "settlement_failed" },
              {
                "X-Payment-Required": Buffer.from(JSON.stringify(requirement)).toString("base64"),
              }
            );
            return;
          }
          extra["X-Payment-Response"] = Buffer.from(JSON.stringify(settled)).toString("base64");
        }

        reply(
          200,
          {
            jsonrpc: "2.0",
            id,
            result: {
              content: [{ type: "text", text: output }],
              isError: false,
            },
          },
          extra
        );
        return;
      }

      reply(200, {
        jsonrpc: "2.0",
        id,
        error: { code: -32601, message: `Method not found: ${String(method)}` },
      });
      return;
    }

    reply(404, { ok: false, error: "Not found" });
  });
}

function parsePortArg(argv) {
  const idx = argv.indexOf("--port");
  if (idx !== -1 && argv[idx + 1]) {
    const parsed = Number(argv[idx + 1]);
    if (Number.isInteger(parsed) && parsed > 0 && parsed <= 65535) return parsed;
  }
  const envPort = Number(process.env.PORT || 8787);
  return Number.isInteger(envPort) && envPort > 0 ? envPort : 8787;
}

if (process.argv[1] && path.resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const port = parsePortArg(process.argv.slice(2));
  const host = process.env.HOST || "127.0.0.1";
  const server = createMcpHttpServer();
  server.listen(port, host, () => {
    process.stdout.write(
      JSON.stringify({
        ok: true,
        event: "mcp_http_server_listening",
        url: `http://${host}:${port}/mcp`,
        healthz: `http://${host}:${port}/healthz`,
        manifest: `http://${host}:${port}/.well-known/mcp.json`,
      }) + "\n"
    );
  });
}
