import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync, existsSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { dirname, join } from "node:path";

const ROOT = dirname(dirname(fileURLToPath(import.meta.url)));
const manifest = JSON.parse(readFileSync(join(ROOT, "manifest.json"), "utf8"));
const pkg = JSON.parse(readFileSync(join(ROOT, "package.json"), "utf8"));

function pngSize(path) {
  const head = readFileSync(path).subarray(0, 24);
  assert.deepEqual([...head.subarray(0, 8)], [137, 80, 78, 71, 13, 10, 26, 10], "PNG signature");
  return [head.readUInt32BE(16), head.readUInt32BE(20)];
}

test("the store manifest is MV3 with a semver version that matches package.json", () => {
  assert.equal(manifest.manifest_version, 3);
  assert.match(manifest.version, /^\d+\.\d+\.\d+$/);
  assert.equal(manifest.version, pkg.version);
  assert.ok(Number(manifest.minimum_chrome_version) >= 114, "sidePanel needs Chrome 114+");
});

test("16, 48 and 128 icons are declared and the PNG files match their size", () => {
  for (const size of ["16", "48", "128"]) {
    assert.ok(manifest.icons?.[size], `manifest.icons.${size} missing`);
    assert.ok(manifest.action?.default_icon?.[size], `action.default_icon.${size} missing`);
    const path = join(ROOT, manifest.icons[size]);
    assert.ok(existsSync(path), `${path} missing`);
    assert.deepEqual(pngSize(path), [Number(size), Number(size)]);
  }
});

test("the packaged code carries no remote code and no eval", () => {
  const files = ["background.js", "intervention_policy.js", "sidepanel.js", "sidepanel.html"];
  const remote = [
    /(?:src|href)\s*=\s*["']https?:\/\//,
    /\bfetch\s*\(\s*["']https?:\/\//,
    /\bimport\s*\(\s*["']https?:\/\//,
    /\beval\s*\(/,
    /\bnew\s+Function\s*\(/,
    /(?:unpkg|jsdelivr|cdnjs|googleapis|gstatic)\.(?:com|net)/,
  ];
  for (const name of files) {
    const text = readFileSync(join(ROOT, name), "utf8");
    for (const pattern of remote) {
      assert.ok(!pattern.test(text), `${name} matches ${pattern}`);
    }
  }
});

test("the extension asks only for sidePanel and no page access", () => {
  assert.deepEqual(manifest.permissions, ["sidePanel"]);
  assert.deepEqual(manifest.host_permissions ?? [], []);
  assert.equal(manifest.content_scripts, undefined);
});

test("listing short descriptions fit the Chrome Web Store 132-character field", () => {
  const lines = readFileSync(join(ROOT, "store", "LISTING.md"), "utf8").split("\n");
  const section = (heading) => {
    const start = lines.findIndex((line) => line.startsWith(heading));
    assert.ok(start >= 0, `${heading} missing`);
    const body = [];
    for (const line of lines.slice(start + 1)) {
      if (line.startsWith("#")) break;
      if (line.trim()) body.push(line.trim());
    }
    return body.join(" ");
  };
  const en = section("## Short description");
  const ja = section("### 短い説明");
  assert.ok(en.length > 0 && [...en].length <= 132, `EN short description is ${[...en].length} chars`);
  assert.ok([...ja].length > 0 && [...ja].length <= 132, `JA short description is ${[...ja].length} chars`);
});
