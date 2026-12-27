#!/usr/bin/env node
/**
 * Minimal zero-dependency MCP (Model Context Protocol) stdio JSON-RPC 2.0 server
 * wrapping safe, deterministic read/audit commands from bin/anicca-cli.mjs.
 *
 * Usage:
 *   node evals/connectors/mcp_server.mjs
 */

import { execFileSync } from "node:child_process";
import readline from "node:readline";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const REPO_ROOT = path.resolve(__dirname, "..", "..");
const CLI_PATH = path.join(REPO_ROOT, "bin", "anicca-cli.mjs");

const PROTOCOL_VERSION = "2024-11-05";
const SERVER_INFO = {
  name: "anicca-company-cli",
  version: "0.3.0",
};

// Safe allowlist of deterministic, non-destructive CLI tools exposed over MCP.
const TOOL_RUNNERS = {
  anicca_eval_list: {
    description: "List Harbor + Prime verifiers ManagerBench tasks",
    inputSchema: { type: "object", properties: {} },
    buildArgs: () => ["eval", "list", "--json"],
  },
  anicca_eval_stack: {
    description: "Inspect closed-loop OSS connector stack (edsl/concordia/oasis/dowhy/obp)",
    inputSchema: { type: "object", properties: {} },
    buildArgs: () => ["eval", "stack", "--json"],
  },
  anicca_bench_summary: {
    description: "Print measured benchmark counts from /open/benchmarks/data.json",
    inputSchema: { type: "object", properties: {} },
    buildArgs: () => ["bench", "summary", "--json"],
  },
  anicca_outreach_audit: {
    description:
      "Run Value-First ManagerBench diagnostic package for a target model/verdict file (offline/deterministic, zero-PII)",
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

function send(message) {
  process.stdout.write(`${JSON.stringify(message)}\n`);
}

function handleRequest(req) {
  const { id, method, params } = req || {};

  // Notifications have no id and require no response.
  if (id === undefined || id === null) {
    return;
  }

  try {
    if (method === "initialize") {
      send({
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
      send({ jsonrpc: "2.0", id, result: {} });
      return;
    }

    if (method === "tools/list") {
      const tools = Object.entries(TOOL_RUNNERS).map(([name, spec]) => ({
        name,
        description: spec.description,
        inputSchema: spec.inputSchema,
      }));
      send({ jsonrpc: "2.0", id, result: { tools } });
      return;
    }

    if (method === "tools/call") {
      const toolName = params?.name;
      const spec = TOOL_RUNNERS[toolName];
      if (!spec) {
        send({
          jsonrpc: "2.0",
          id,
          error: { code: -32602, message: `Unknown or disabled MCP tool: ${String(toolName)}` },
        });
        return;
      }
      const cliArgs = spec.buildArgs(params?.arguments || {});
      const output = runCli(cliArgs);
      send({
        jsonrpc: "2.0",
        id,
        result: {
          content: [{ type: "text", text: output }],
          isError: false,
        },
      });
      return;
    }

    send({
      jsonrpc: "2.0",
      id,
      error: { code: -32601, message: `Method not found: ${String(method)}` },
    });
  } catch (err) {
    send({
      jsonrpc: "2.0",
      id,
      result: {
        content: [{ type: "text", text: JSON.stringify({ ok: false, error: String(err?.message || err) }) }],
        isError: true,
      },
    });
  }
}

const rl = readline.createInterface({ input: process.stdin, crlfDelay: Infinity });
rl.on("line", (line) => {
  const trimmed = line.trim();
  if (!trimmed) return;
  let parsed;
  try {
    parsed = JSON.parse(trimmed);
  } catch {
    send({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } });
    return;
  }
  handleRequest(parsed);
});
