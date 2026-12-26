import test from "node:test";
import assert from "node:assert/strict";
import fs from "node:fs";
import path from "node:path";

const pagesDir = path.resolve(process.cwd(), "apps/landing/marketing/pages");

test("public landing pages must not reference private anicca-ops release URLs", () => {
  const htmlFiles = fs.readdirSync(pagesDir).filter((f) => f.endsWith(".html"));
  assert.ok(htmlFiles.length > 0, "Expected at least one HTML page");
  const offenders = [];
  for (const file of htmlFiles) {
    const content = fs.readFileSync(path.join(pagesDir, file), "utf8");
    const matches = content.match(/https?:\/\/github\.com\/Daisuke134\/anicca-ops\/releases\/[^\s"'<>]+/gi);
    if (matches) {
      offenders.push({ file, count: matches.length, sample: matches[0] });
    }
  }
  assert.deepEqual(offenders, [], `Found private anicca-ops release URLs in public landing pages: ${JSON.stringify(offenders)}`);
});
