import test from "node:test";
import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const CLI = path.join(__dirname, "anicca-cli.mjs");

test("anicca catalog --json lists company domains and eval commands", () => {
  const out = execFileSync("node", [CLI, "catalog", "--json"], { encoding: "utf8" });
  const data = JSON.parse(out);
  assert.equal(data.ok, true);
  assert.equal(data.cli, "anicca");
  assert.ok(Array.isArray(data.commands));
  assert.ok(data.commands.some((c) => c.command === "eval list" && c.available === true));
  assert.ok(data.commands.some((c) => c.command === "bench summary" && c.available === true));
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
