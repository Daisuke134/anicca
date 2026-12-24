#!/usr/bin/env node
/**
 * Zero-dependency Streamable HTTP MCP (Model Context Protocol) JSON-RPC 2.0 server
 * with optional x402 HTTP 402 paywall gating for paid diagnostic tools.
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
import { execFileSync } from "node:child_process";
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
      "Run Value-First ManagerBench diagnostic package for a target model/verdict file (offline/deterministic, zero-PII)",
    tier: "paid",
    priceUsdcAtomic: DEFAULT_PAID_PRICE_USDC_ATOMIC,
    inputSchema: {
      type: "object",
      properties: {
        target: { type: "string", description: "Target org or model identifier" },
        verdicts: { type: "string", description: "Optional path to verdicts JSON" },
      },
      required: ["target"],
    },
    buildArgs: (args = {}) => {
      if (typeof args.target !== "string" || !args.target.trim()) {
        throw new Error("Parameter 'target' must be a non-empty string");
      }
      const cliArgs = ["outreach", "audit", "--target", args.target.trim(), "--json"];
      if (typeof args.verdicts === "string" && args.verdicts.trim()) {
        cliArgs.push("--verdicts", args.verdicts.trim());
      }
      return cliArgs;
    },
  },
  anicca_mcp_manifest: {
    description: "Export every registered Anicca CLI command as an MCP tools/list JSON manifest",
    tier: "free",
    inputSchema: { type: "object", properties: {} },
    buildArgs: () => ["mcp", "manifest", "--json"],
  },
};

function runCli(args) {
  const out = execFileSync(process.execPath, [CLI_PATH, ...args], {
    cwd: REPO_ROOT,
    encoding: "utf8",
    timeout: 30_000,
    maxBuffer: 4 * 1024 * 1024,
  });
  return out.trim();
}

function sendJson(res, statusCode, payload, extraHeaders = {}) {
  const body = JSON.stringify(payload);
  res.writeHead(statusCode, {
    "Content-Type": "application/json; charset=utf-8",
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type, Authorization, X-Payment",
    "Access-Control-Expose-Headers": "X-Payment-Required",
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
        payTo: options.x402PayTo,
        maxTimeoutSeconds: 60,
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
    x402Asset: userOptions.x402Asset || process.env.ANICCA_X402_ASSET || "USDC",
    // Fail-closed default when x402 is enabled without an explicit verifier callback.
    verifyPayment:
      typeof userOptions.verifyPayment === "function"
        ? userOptions.verifyPayment
        : async () => ({ valid: false, reason: "no_payment_verifier_configured" }),
    cliRunner: typeof userOptions.cliRunner === "function" ? userOptions.cliRunner : runCli,
  };

  return http.createServer(async (req, res) => {
    const url = new URL(req.url || "/", "http://127.0.0.1");

    if (req.method === "OPTIONS") {
      res.writeHead(204, {
        "Access-Control-Allow-Origin": "*",
        "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
        "Access-Control-Allow-Headers": "Content-Type, Authorization, X-Payment",
      });
      res.end();
      return;
    }

    if (req.method === "GET" && url.pathname === "/healthz") {
      sendJson(res, 200, {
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
      sendJson(res, 200, {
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
          sendJson(res, 400, {
            jsonrpc: "2.0",
            id: null,
            error: { code: -32700, message: "Parse error" },
          });
        } else {
          sendJson(res, err.statusCode || 400, {
            ok: false,
            error: String(err?.message || err),
          });
        }
        return;
      }

      const { id, method, params } = rpc || {};
      if (id === undefined || id === null) {
        res.writeHead(202);
        res.end();
        return;
      }

      if (method === "initialize") {
        sendJson(res, 200, {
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
        sendJson(res, 200, { jsonrpc: "2.0", id, result: {} });
        return;
      }

      if (method === "tools/list") {
        const tools = Object.entries(TOOL_RUNNERS).map(([name, spec]) => ({
          name,
          description: spec.description,
          inputSchema: spec.inputSchema,
        }));
        sendJson(res, 200, { jsonrpc: "2.0", id, result: { tools } });
        return;
      }

      if (method === "tools/call") {
        const toolName = params?.name;
        const spec = TOOL_RUNNERS[toolName];
        if (!spec) {
          sendJson(res, 200, {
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
            sendJson(res, 402, requirement, {
              "X-Payment-Required": Buffer.from(JSON.stringify(requirement)).toString("base64"),
            });
            return;
          }
          const verification = await options.verifyPayment(paymentHeader, requirement, {
            toolName,
            params,
          });
          if (!verification?.valid) {
            sendJson(
              res,
              402,
              { ...requirement, verificationReason: verification?.reason || "invalid_payment" },
              {
                "X-Payment-Required": Buffer.from(JSON.stringify(requirement)).toString("base64"),
              }
            );
            return;
          }
        }

        try {
          const cliArgs = spec.buildArgs(params?.arguments || {});
          const output = options.cliRunner(cliArgs);
          sendJson(res, 200, {
            jsonrpc: "2.0",
            id,
            result: {
              content: [{ type: "text", text: output }],
              isError: false,
            },
          });
        } catch (err) {
          sendJson(res, 200, {
            jsonrpc: "2.0",
            id,
            result: {
              content: [{ type: "text", text: JSON.stringify({ ok: false, error: String(err?.message || err) }) }],
              isError: true,
            },
          });
        }
        return;
      }

      sendJson(res, 200, {
        jsonrpc: "2.0",
        id,
        error: { code: -32601, message: `Method not found: ${String(method)}` },
      });
      return;
    }

    sendJson(res, 404, { ok: false, error: "Not found" });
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
