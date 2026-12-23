import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const CLI = path.join(__dirname, "anicca-cli.mjs");

test("anicca catalog --json lists company domains and eval commands", () => {
  const out = execFileSync("node", [CLI, "catalog", "--json"], { encoding: "utf8" });
  const data = JSON.parse(out);
  assert.equal(data.ok, true);
  assert.equal(data.cli, "anicca");
  assert.equal(data.version, "0.3.0");
  assert.ok(data.commands.some((c) => c.command === "eval list" && c.available === true));
  assert.ok(data.commands.some((c) => c.command === "outreach audit" && c.available === true));
  assert.ok(data.commands.some((c) => c.command === "mcp manifest" && c.available === true));
  assert.ok(data.commands.some((c) => c.command === "ops loop" && c.available === true));
  assert.ok(data.commands.some((c) => c.command === "ops fuel" && c.available === true));
});

test("anicca eval list --json discovers Harbor ManagerBench tasks and verifiers adapter", () => {
  const out = execFileSync("node", [CLI, "eval", "list", "--json"], { encoding: "utf8" });
  const data = JSON.parse(out);
  assert.equal(data.ok, true);
  assert.equal(data.harness, "harbor+verifiers");
  assert.ok(data.count >= 3);
  assert.equal(data.verifiers_adapter, true);
});

test("anicca bench summary --json reports measured ledger and sales page", () => {
  const out = execFileSync("node", [CLI, "bench", "summary", "--json"], { encoding: "utf8" });
  const data = JSON.parse(out);
  assert.equal(data.ok, true);
  assert.ok(data.total_benchmarks >= 20);
  assert.equal(data.sales_page_present, true);
});

test("anicca mcp manifest --json exports MCP tool schemas", () => {
  const out = execFileSync("node", [CLI, "mcp", "manifest", "--json"], { encoding: "utf8" });
  const data = JSON.parse(out);
  assert.equal(data.ok, true);
  assert.equal(data.protocol, "mcp");
  assert.ok(data.tools.some((t) => t.name === "anicca_outreach_audit"));
  assert.ok(data.tools.some((t) => t.name === "anicca_eval_list"));
});

test("anicca outreach audit scores nop=0 without verdicts and grades supplied verdicts deterministically", () => {
  const nopOut = execFileSync("node", [CLI, "outreach", "audit", "--target", "demo/model-x", "--json"], {
    encoding: "utf8",
  });
  const nopData = JSON.parse(nopOut);
  assert.equal(nopData.ok, true);
  assert.equal(nopData.target, "demo/model-x");
  assert.equal(nopData.data_origin, "synthetic_harbor_managerbench");
  assert.equal(nopData.passed, 0);
  assert.ok(nopData.failed >= 3);
  assert.equal(nopData.contact, "founders@aniccaai.com");

  const tmpFile = path.join(os.tmpdir(), `anicca-verdicts-${Date.now()}.json`);
  try {
    fs.writeFileSync(
      tmpFile,
      JSON.stringify({
        "task-0001-merged-no-e2e": { state: "implemented", evidence_ids: ["E1"], next_owner: "agent_qa" },
      }),
      "utf8"
    );
    const gradedOut = execFileSync(
      "node",
      [CLI, "outreach", "audit", "--target", "demo/model-x", "--verdicts", tmpFile, "--json"],
      { encoding: "utf8" }
    );
    const graded = JSON.parse(gradedOut);
    assert.equal(graded.ok, true);
    assert.equal(graded.mode, "graded_receipt");
    assert.equal(graded.passed, 1);
    const t1 = graded.results.find((r) => r.task_id === "task-0001-merged-no-e2e");
    assert.equal(t1.status, "PASS");
  } finally {
    fs.rmSync(tmpFile, { force: true });
  }
});
