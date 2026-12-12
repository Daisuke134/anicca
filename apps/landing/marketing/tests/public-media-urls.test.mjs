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

test("locale video parity and Muse rebus motion contract on /en and /ja", () => {
  const en = fs.readFileSync(path.join(pagesDir, "en.html"), "utf8");
  const ja = fs.readFileSync(path.join(pagesDir, "ja.html"), "utf8");
  assert.doesNotMatch(en, /-ja\.(mp4|jpg)/, "en.html must not embed Japanese videos/posters");
  assert.doesNotMatch(ja, /-en\.(mp4|jpg)/, "ja.html must not embed English videos/posters");
  for (const [locale, html] of [["en", en], ["ja", ja]]) {
    assert.match(html, /landing-rebus-headline/, `${locale}: must preserve Muse rebus headline`);
    assert.match(html, /chapter-btn/, `${locale}: must expose interactive walkthrough chapter controls`);
    assert.doesNotMatch(html, /github\.com\/Daisuke134\/anicca\/releases\/download\/.*\.mp4/i, `${locale}: must serve same-origin MP4s, not GitHub Release downloads`);
  }
});
