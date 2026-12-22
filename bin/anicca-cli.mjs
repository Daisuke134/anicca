#!/usr/bin/env node
/**
 * Anicca Company CLI (`bin/anicca-cli.mjs`)
 * Unified machine-readable entrypoint for every autonomous agent in Anicca.
 * Zero-HITL design: deterministic `--json` output, clean exit codes, wraps existing
 * repo CLIs + Harbor/verifiers eval harnesses without duplicating business logic.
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
  },
  {
    domain: "eval",
    command: "eval verify",
    description: "Run local Harbor ManagerBench verifier (nop=0 / oracle=1)",
    path: "evals/harbor/managerbench/verify_local.sh",
    runner: "bash",
  },
  {
    domain: "bench",
    command: "bench summary",
    description: "Print measured benchmark counts from /open/benchmarks/data.json",
    mode: "builtin",
  },
  {
    domain: "ops",
    command: "ops budget",
    description: "Run budget check CLI",
    path: "bin/budget_check_cli.py",
    runner: "python3",
  },
  {
    domain: "ops",
    command: "ops recovery",
    description: "Run loop recovery supervisor CLI",
    path: "runtime/loop/recovery-supervisor-cli.mjs",
    runner: "node",
  },
  {
    domain: "revenue",
    command: "revenue bounty",
    description: "Run bounty hunting CLI",
    path: "skills/bounty/bounty-cli.sh",
    runner: "bash",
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
  }));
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
    const payload = {
      ok: true,
      cli: "anicca",
      version: "0.1.0",
      commands: getCatalog(),
    };
    printOut(payload, asJson);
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

  if (domain === "bench" && action === "summary") {
    const summary = getBenchSummary();
    printOut(summary, asJson);
    return summary.ok ? 0 : 1;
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
