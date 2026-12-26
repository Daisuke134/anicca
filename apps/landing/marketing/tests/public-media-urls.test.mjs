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

test("localized app screenshots and practice navigation on /en and /ja", () => {
  const en = fs.readFileSync(path.join(pagesDir, "en.html"), "utf8");
  const ja = fs.readFileSync(path.join(pagesDir, "ja.html"), "utf8");
  assert.doesNotMatch(en, /-ja\.(mp4|jpg)/, "en.html must not embed Japanese videos/posters");
  assert.doesNotMatch(ja, /-en\.(mp4|jpg)/, "ja.html must not embed English videos/posters");
  for (const [locale, html] of [["en", en], ["ja", ja]]) {
    const shots = html.match(/<div class="shots">([\s\S]*?)<\/div>/);
    assert.ok(shots, locale + ": missing app preview");
    const images = [...shots[1].matchAll(/<img\b[^>]*>/g)];
    assert.equal(images.length, 3);
    for (const [i, [tag]] of images.entries()) {
      assert.ok(tag.includes('src="/home/app-1130-' + locale + '-' + (i + 1) + '.webp"'));
      assert.match(tag, / alt="[^"]*[^\s"][^"]*"/);
    }
    assert.match(html, /<nav>\s*<a href="#app">[^<]+<\/a>/);
    assert.match(html, /<section id="app"[^>]*>\s*<p class="kicker">[^<]+<\/p>\s*<h2>/);
    assert.doesNotMatch(html, /github\.com\/Daisuke134\/anicca\/releases\/download\/.*\.mp4/i, `${locale}: must serve same-origin MP4s, not GitHub Release downloads`);
  }
});

test('awesome-design-md monochrome palette (zero legacy green washes or neon borders)', () => {
  for (const name of ['en.html', 'ja.html']) {
    const html = fs.readFileSync(path.join(pagesDir, name), 'utf8');
    assert.doesNotMatch(html, /#1F9D58|#6EE7A0|#86EFAC|#DDF2E4|#F4FCF6/i, `${name} must not contain legacy green hex tokens`);
    assert.match(html, /body\s*\{[^}]*\bcolor:\s*#111112\b/i, name + " must use obsidian body text");
    assert.match(html, /\.store\s*\{[^}]*\bbackground:\s*#0064E0\b/i, name + " must use blue store buttons");
  }
});
