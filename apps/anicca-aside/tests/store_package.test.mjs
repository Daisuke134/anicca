import { execFileSync } from "node:child_process";
import test from "node:test";
import assert from "node:assert/strict";
import { cpSync, existsSync, mkdtempSync, readFileSync, rmSync, symlinkSync, writeFileSync } from "node:fs";
import { fileURLToPath } from "node:url";
import { tmpdir } from "node:os";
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

test("16, 32, 48 and 128 icons are declared and the PNG files match their size", () => {
  for (const size of ["16", "32", "48", "128"]) {
    assert.ok(manifest.icons?.[size], `manifest.icons.${size} missing`);
    assert.equal(manifest.action?.default_icon?.[size], manifest.icons[size]);
    const path = join(ROOT, manifest.icons[size]);
    assert.ok(existsSync(path), `${path} missing`);
    assert.deepEqual(pngSize(path), [Number(size), Number(size)]);
  }
});

test("the packaged code carries no remote code and no eval", () => {
  const files = ["background.js", "intervention_policy.js", "sidepanel.js", "sidepanel.html", "anicca.tokens.css"];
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

test("the store builder validates the current extension without packaging it", () => {
  execFileSync("python3", ["store/build_store_zip.py", "--check"], { cwd: ROOT });
});

function copyExtension(t) {
  const repo = mkdtempSync(join(tmpdir(), "aside-store-"));
  t.after(() => rmSync(repo, { recursive: true, force: true }));
  const cwd = join(repo, "apps", "anicca-aside");
  cpSync(ROOT, cwd, { recursive: true, filter: path => path !== join(ROOT, "store/dist") });
  return { repo, cwd };
}

test("local-only package rejects request APIs with variable destinations without running them", (t) => {
  const { repo, cwd } = copyExtension(t);
  cpSync(join(ROOT, "../../LICENSE"), join(repo, "LICENSE"));
  const script = join(cwd, "sidepanel.js");
  const original = readFileSync(script, "utf8");
  for (const call of ["fetch(url)", "navigator.sendBeacon(url, data)", "new XMLHttpRequest()", "new WebSocket(url)", "new EventSource(url)"]) {
    writeFileSync(script, original + "\n" + call);
    assert.throws(() => execFileSync("python3", ["store/build_store_zip.py", "--check"], { cwd }),
      error => /sidepanel.js: network request API/.test(error.stdout), call);
  }
});

test("the store ZIP requires and includes the repository LICENSE verbatim", (t) => {
  const { repo, cwd } = copyExtension(t);
  const license = join(repo, "LICENSE");
  const source = join(ROOT, "../../LICENSE");
  const build = (...args) => execFileSync("python3", ["store/build_store_zip.py", ...args], { cwd });
  const rejectsLicense = () => assert.throws(() => build("--check"), error => /LICENSE/.test(error.stdout));
  rejectsLicense();
  symlinkSync(source, license);
  rejectsLicense();
  rmSync(license);
  writeFileSync(license, "  \n");
  rejectsLicense();
  cpSync(source, license);
  build();
  const zip = join(cwd, "store/dist", `anicca-aside-${manifest.version}.zip`);
  const entry = execFileSync("python3", ["-c",
    "import sys, zipfile; sys.stdout.buffer.write(zipfile.ZipFile(sys.argv[1]).read('LICENSE'))", zip]);
  assert.deepEqual(entry, readFileSync(source));
});
