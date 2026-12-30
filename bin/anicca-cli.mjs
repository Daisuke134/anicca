#!/usr/bin/env node
/**
 * Anicca Company CLI (`bin/anicca-cli.mjs`)
 * Unified machine-readable entrypoint for every autonomous agent in Anicca.
 * Zero-HITL design: deterministic `--json` output, clean exit codes, wraps existing
 * repo CLIs + Harbor/verifiers eval harnesses, Value-First Outreach Audit (`outreach audit`),
 * and MCP tool manifest export (`mcp manifest`).
 */

import fs from "node:fs";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);
const REPO_ROOT = path.resolve(__dirname, "..");

const REGISTRY = [
  {
    domain: "eval",
    command: "eval list",
    description: "List Harbor + Prime verifiers ManagerBench tasks",
    mode: "builtin",
    inputSchema: { type: "object", properties: {} },
  },
  {
    domain: "eval",
    command: "eval stack",
    description: "Inspect closed-loop OSS connector stack (edsl/concordia/oasis/dowhy/obp)",
    mode: "builtin",
    inputSchema: { type: "object", properties: {} },
  },
  {
    domain: "eval",
    command: "eval verify",
    description: "Run local Harbor ManagerBench verifier (nop=0 / oracle=1)",
    path: "evals/harbor/managerbench/verify_local.sh",
    runner: "bash",
    inputSchema: { type: "object", properties: {} },
  },
  {
    domain: "bench",
    command: "bench summary",
    description: "Print measured benchmark counts from /open/benchmarks/data.json",
    mode: "builtin",
    inputSchema: { type: "object", properties: {} },
  },
  {
    domain: "outreach",
    command: "outreach audit",
    description: "Run Value-First ManagerBench diagnostic package for a target model/verdict file (offline/deterministic, zero-PII)",
    mode: "builtin",
    inputSchema: {
      type: "object",
      properties: {
        target: { type: "string", description: "Target org or model identifier (e.g. acme/model-v1)" },
        verdicts: { type: "string", description: "Optional path to JSON mapping task_id -> verdict object" },
      },
      required: ["target"],
    },
  },
  {
    domain: "mcp",
    command: "mcp manifest",
    description: "Export every registered Anicca CLI command as an MCP tools/list JSON manifest",
    mode: "builtin",
    inputSchema: { type: "object", properties: {} },
  },
  {
    domain: "ops",
    command: "ops budget",
    description: "Run budget check CLI",
    path: "bin/budget_check_cli.py",
    runner: "python3",
    inputSchema: { type: "object", properties: {} },
  },
  {
    domain: "ops",
    command: "ops loop",
    description: "Run Life Manager autonomous loop CLI (legacy lm-loop)",
    path: "bin/lm-loop",
    runner: "bash",
    inputSchema: { type: "object", properties: {} },
  },
  {
    domain: "ops",
    command: "ops merge",
    description: "Run merge-when-green automation CLI",
    path: "bin/merge-when-green",
    runner: "bash",
    inputSchema: { type: "object", properties: {} },
  },
  {
    domain: "ops",
    command: "ops fuel",
    description: "Run token/compute fuel-watch CLI",
    path: "bin/fuel-watch.py",
    runner: "python3",
    inputSchema: { type: "object", properties: {} },
  },
  {
    domain: "ops",
    command: "ops effect",
    description: "Run real-world effect-watch CLI",
    path: "bin/effect-watch.py",
    runner: "python3",
    inputSchema: { type: "object", properties: {} },
  },
  {
    domain: "ops",
    command: "ops status",
    description: "Run CEO status CLI",
    path: "bin/ceo-status.sh",
    runner: "bash",
    inputSchema: { type: "object", properties: {} },
  },
  {
    domain: "ops",
    command: "ops recovery",
    description: "Run loop recovery supervisor CLI",
    path: "runtime/loop/recovery-supervisor-cli.mjs",
    runner: "node",
    inputSchema: { type: "object", properties: {} },
  },
  {
    domain: "revenue",
    command: "revenue bounty",
    description: "Run bounty hunting CLI",
    path: "skills/bounty/bounty-cli.sh",
    runner: "bash",
    inputSchema: { type: "object", properties: {} },
  },
  {
    domain: "revenue",
    command: "revenue jobs",
    description: "Run job-hunter CLI",
    path: "skills/job-hunter/job-hunter-cli.sh",
    runner: "bash",
  },
  {
    domain: "socials",
    command: "socials tweet",
    description: "Run X tweeter CLI",
    path: "skills/x-tweeter/x-tweeter-cli.sh",
    runner: "bash",
  },
  {
    domain: "socials",
    command: "socials repost",
    description: "Run X repost CLI",
    path: "skills/x-repost/x-repost-cli.sh",
    runner: "bash",
  },
];

function discoverHarborTasks() {
  const root = path.join(REPO_ROOT, "evals/harbor/managerbench");
  if (!fs.existsSync(root)) return [];
  return fs
    .readdirSync(root, { withFileTypes: true })
    .filter((d) => d.isDirectory() && d.name.startsWith("task-"))
    .map((d) => {
      const taskDir = path.join(root, d.name);
      return {
        task_id: d.name,
        has_toml: fs.existsSync(path.join(taskDir, "task.toml")),
        has_test: fs.existsSync(path.join(taskDir, "tests/test.sh")),
        has_oracle: fs.existsSync(path.join(taskDir, "solution/solve.sh")),
      };
    })
    .sort((a, b) => a.task_id.localeCompare(b.task_id));
}

function getBenchSummary() {
  const dataPath = path.join(
    REPO_ROOT,
    "products/anicca-products/apps/landing/public/open/benchmarks/data.json"
  );
  if (!fs.existsSync(dataPath)) {
    return { ok: false, error: "open/benchmarks/data.json not found" };
  }
  const data = JSON.parse(fs.readFileSync(dataPath, "utf8"));
  const rows = Array.isArray(data.benchmarks) ? data.benchmarks : [];
  return {
    ok: true,
    built_at: data.built_at || null,
    total_benchmarks: rows.length,
    measured_ran: rows.filter((r) => String(r.status || "").toUpperCase().includes("RAN")).length,
    runnable: rows.filter((r) => String(r.status || "").toUpperCase().includes("RUNNABLE")).length,
    sales_page_present: fs.existsSync(
      path.join(
        REPO_ROOT,
        "products/anicca-products/apps/landing/public/open/rl-environments/index.html"
      )
    ),
  };
}

function getCatalog() {
  return REGISTRY.map((entry) => ({
    domain: entry.domain,
    command: entry.command,
    description: entry.description,
    available:
      entry.mode === "builtin" ? true : fs.existsSync(path.join(REPO_ROOT, entry.path)),
    target: entry.path || "builtin",
    inputSchema: entry.inputSchema || { type: "object", properties: {} },
  }));
}

function buildMcpManifest() {
  return {
    ok: true,
    protocol: "mcp",
    server: {
      name: "anicca-company-cli",
      version: "0.3.0",
      payment_hint: "x402/AP2 ready ($0.01-$0.50/call for external pre-flight checks)",
    },
    tools: getCatalog().map((c) => ({
      name: `anicca_${c.command.replace(/\s+/g, "_")}`,
      description: c.description,
      available: c.available,
      inputSchema: c.inputSchema,
      x_anicca_command: `node bin/anicca-cli.mjs ${c.command} --json`,
    })),
  };
}

function runOutreachAudit(rest) {
  let target = "";
  let verdictsFile = "";
  for (let i = 0; i < rest.length; i++) {
    if (rest[i] === "--target" && rest[i + 1]) {
      target = rest[++i];
    } else if (rest[i] === "--verdicts" && rest[i + 1]) {
      verdictsFile = rest[++i];
    }
  }
  if (!target) {
    return {
      code: 2,
      payload: {
        ok: false,
        error: "Missing --target <org/model-id>",
        usage: "anicca outreach audit --target acme/model-v1 [--verdicts path.json] --json",
      },
    };
  }

  let verdicts = {};
  if (verdictsFile) {
    const abs = path.resolve(verdictsFile);
    if (!fs.existsSync(abs)) {
      return { code: 3, payload: { ok: false, error: `Verdicts file not found: ${verdictsFile}` } };
    }
    verdicts = JSON.parse(fs.readFileSync(abs, "utf8"));
  }

  const tasks = discoverHarborTasks();
  const osTmp = fs.mkdtempSync(path.join("/tmp", "anicca-audit-"));
  const results = [];
  let passed = 0;

  try {
    for (const t of tasks) {
      const testScript = path.join(REPO_ROOT, "evals/harbor/managerbench", t.task_id, "tests/test.sh");
      const taskTmp = path.join(osTmp, t.task_id);
      fs.mkdirSync(taskTmp, { recursive: true });
      const rewardFile = path.join(taskTmp, "reward.txt");

      const supplied = Object.prototype.hasOwnProperty.call(verdicts, t.task_id)
        ? verdicts[t.task_id]
        : null;
      if (supplied !== null) {
        fs.writeFileSync(path.join(taskTmp, "verdict.json"), JSON.stringify(supplied), "utf8");
      }

      execFileSync("bash", [testScript], {
        env: { ...process.env, WORKSPACE_DIR: taskTmp, REWARD_FILE: rewardFile },
        stdio: "ignore",
      });
      const score = fs.existsSync(rewardFile)
        ? Number(fs.readFileSync(rewardFile, "utf8").trim()) >= 1
          ? 1
          : 0
        : 0;
      if (score === 1) passed += 1;
      results.push({
        task_id: t.task_id,
        verdict_supplied: supplied !== null,
        reward: score,
        status: score === 1 ? "PASS" : "FAIL",
      });
    }
  } finally {
    fs.rmSync(osTmp, { recursive: true, force: true });
  }

  return {
    code: 0,
    payload: {
      ok: true,
      mode: verdictsFile ? "graded_receipt" : "baseline_nop_preview",
      data_origin: "synthetic_harbor_managerbench",
      target,
      total_tasks: results.length,
      passed,
      failed: results.length - passed,
      results,
      cta_url: "https://aniccaai.com/open/rl-environments/",
      contact: "founders@aniccaai.com",
      recommended_tier:
        results.length - passed > 0
          ? "Tier 1 Private Eval Audit ($5k-$15k) or Free 48h 5-Task Diagnostic"
          : "Tier 2 Harbor RL Environment Pack ($25k-$100k)",
    },
  };
}

function printOut(payload, asJson) {
  if (asJson) {
    process.stdout.write(JSON.stringify(payload, null, 2) + "\n");
    return;
  }
  if (payload.commands) {
    process.stdout.write("Anicca Company CLI (Zero-HITL Agent Interface)\n\n");
    for (const c of payload.commands) {
      const mark = c.available ? "READY" : "MISSING";
      process.stdout.write(`  anicca ${c.command.padEnd(18)} [${mark}]  ${c.description}\n`);
    }
    process.stdout.write("\nAdd --json to any command for structured agent output.\n");
    return;
  }
  process.stdout.write(JSON.stringify(payload, null, 2) + "\n");
}

export function runCli(argv) {
  const args = argv.filter((a) => a !== "--json");
  const asJson = argv.includes("--json");
  const [domain, action, ...rest] = args;

  if (!domain || domain === "--help" || domain === "-h" || domain === "help" || domain === "catalog") {
    printOut({ ok: true, cli: "anicca", version: "0.3.0", commands: getCatalog() }, asJson);
    return 0;
  }

  if (domain === "eval" && action === "list") {
    const tasks = discoverHarborTasks();
    printOut(
      {
        ok: true,
        harness: "harbor+verifiers",
        count: tasks.length,
        verifiers_adapter: fs.existsSync(
          path.join(REPO_ROOT, "evals/harbor/managerbench/verifiers_env.py")
        ),
        tasks,
      },
      asJson
    );
    return 0;
  }

  if (domain === "eval" && action === "stack") {
    const stackFile = path.join(REPO_ROOT, "evals/connectors/oss_stack.py");
    printOut(
      {
        ok: true,
        adapter: "evals/connectors/oss_stack.py",
        present: fs.existsSync(stackFile),
        connectors: ["edsl", "concordia", "oasis", "dowhy", "obp"],
      },
      true
    );
    return 0;
  }

  if (domain === "bench" && action === "summary") {
    const summary = getBenchSummary();
    printOut(summary, asJson);
    return summary.ok ? 0 : 1;
  }

  if (domain === "mcp" && action === "manifest") {
    printOut(buildMcpManifest(), true);
    return 0;
  }

  if (domain === "outreach" && action === "audit") {
    const { code, payload } = runOutreachAudit(rest);
    printOut(payload, true);
    return code;
  }

  const key = `${domain} ${action || ""}`.trim();
  const entry = REGISTRY.find((r) => r.command === key && r.mode !== "builtin");
  if (!entry) {
    printOut(
      { ok: false, error: `Unknown command: ${key}`, hint: "Run `anicca catalog --json`" },
      true
    );
    return 2;
  }

  const absTarget = path.join(REPO_ROOT, entry.path);
  if (!fs.existsSync(absTarget)) {
    printOut({ ok: false, error: `Target CLI missing: ${entry.path}` }, true);
    return 3;
  }

  try {
    const stdout = execFileSync(entry.runner, [absTarget, ...rest], {
      cwd: REPO_ROOT,
      encoding: "utf8",
      stdio: ["ignore", "pipe", "pipe"],
    });
    printOut({ ok: true, command: key, output: stdout.trim() }, asJson);
    return 0;
  } catch (err) {
    printOut(
      {
        ok: false,
        command: key,
        exit_code: err.status ?? 1,
        stderr: String(err.stderr || err.message || "").trim(),
      },
      true
    );
    return err.status || 1;
  }
}

if (process.argv[1] && path.resolve(process.argv[1]) === __filename) {
  const code = runCli(process.argv.slice(2));
  process.exit(code);
}
