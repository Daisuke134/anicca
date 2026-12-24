import test from "node:test";
import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import path from "node:path";

const root = path.resolve(path.dirname(new URL(import.meta.url).pathname), "..");
const read = (rel) => readFileSync(path.join(root, rel), "utf8");
const manifest = JSON.parse(read("route-manifest.json")).files;

for (const locale of ["en", "ja"]) {
  const html = read(`pages/${locale}.html`);

  test(`${locale}: D1 image-first ratio >= 4:1 and gallery precedes optional video stage`, () => {
    const imgs = (html.match(/<img\b/gi) || []).length;
    const videos = (html.match(/<video\b/gi) || []).length;
    assert.ok(imgs >= 4, `${locale}: expected >= 4 <img> tags, got ${imgs}`);
    assert.ok(videos <= 1, `${locale}: expected <= 1 <video> tag, got ${videos}`);
    if (videos > 0) {
      assert.ok(imgs / videos >= 4, `${locale}: image:video ratio must be >= 4:1 (got ${imgs}:${videos})`);
    }
    const appIdx = html.indexOf('id="app"');
    const demoIdx = html.indexOf('id="demo"');
    assert.ok(appIdx !== -1 && demoIdx !== -1 && appIdx < demoIdx, `${locale}: #app image gallery must appear before #demo video stage`);
  });

  test(`${locale}: D2/D4/D5/D7 muse.ai parity, real App Store reviews, BehaviorBench, zero jargon, J-StarX`, () => {
    // D2: Real App Store proof only, without future release promises
    assert.match(html, /4\.53★/);
    assert.match(html, /49/);
    // App Store Connect run 49086751476 (2026-12-13), JPN originals.
    // Pin complete text and date rather than inferring authenticity from a username.
    const originals = [
      [
            "2026-11-23",
            "こういうアプリがほしかった！優しく寄り添ってくれるので、とても落ち着きます。"
      ],
      [
            "2026-11-15",
            "Great for changing your behaviors"
      ],
      [
            "2025-12-01",
            "ただ通知してくれるだけじゃなくて、やれるように誘導してくれるのがめっちゃいい！"
      ]
];
    const expected = originals.map(([date,text],i)=>[date,locale==="en"
      ? ["This is just the app I wanted! It’s so gentle and supportive that I feel much calmer.", text, "I love that it does more than send reminders. It helps me actually follow through!"][i]
      : i===1?"行動を変えるのにぴったりです":text]);
    const section = html.split('<section id="reviews">')[1].split('</section>')[0];
    const quotes = [...section.matchAll(/<blockquote lang="(?:en|ja)">(.*?)<\/blockquote><div class="quote-author">App Store · JPN · (\d{4}-\d{2}-\d{2}) · 5★<\/div>/gu)];
    assert.equal((section.match(locale==="en"?/Translated from Japanese/g:/英語から翻訳/g)||[]).length,locale==="en"?2:1);
    assert.deepEqual(quotes.map(([, text, date]) => [date, text]), expected);
    assert.equal((section.match(/class="quote-author"/g) || []).length, expected.length);
    assert.doesNotMatch(section, /vivi3792|agk925|ttdd\*su|Collecting in|実測収集中/);
    assert.doesNotMatch(section, /v1\.12\.5|survey|質問票/i);

    // D4: Zero internal jargon, zero Unmeasured placeholders, zero broken glyphs
    assert.doesNotMatch(
      html,
      /served as native MP4|ネイティブMP4|Ontology|オントロジー|ManagerBench rank|Unmeasured|未計測|\uFFFD/i
    );

    // The public culture belongs in one visible, named section, not hidden in a disclosure.
    const values = /<section class="public-values wrap" id="values"[^>]*>[\s\S]*?<\/section>/;
    assert.match(html, values);
    assert.doesNotMatch(html.replace(values, ""), /One flesh|ワンフレッシュ/i);
    // D5: historical evaluation, distinct from outside studies and ClingingBench v1
    assert.match(html, /BehaviorBench/);
    assert.match(html, /Anicca Halo-Gemma-2B/);
    assert.match(html, /OSim-8B/);
    assert.match(html, /ClingingBench v1/);
    const bench = html.split('id="benchmarks">')[1].split('</section>')[0];
    // The GPU and companion results each have a table. The comparison
    // boundary is the research disclosure, independent of table count.
    const parts = bench.split('<details id="external-research">');
    assert.equal(parts.length, 2);
    const [internal, external] = parts;
    assert.doesNotMatch(internal, /Ampersand|Persimmon|exact same|完全に同じ/);
    assert.match(external, /https:\/\/ampersand\.humansand\.ai\/blog\//);
    assert.match(external, /https:\/\/persimmon\.humansand\.ai\/blog\/persimmon\.html/);
    assert.match(bench, locale === "en" ? /settings vary/ : /設定はモデルごとに異なります/);

    // D7: a specific selection, not funding or endorsement.
    const recognition = html.split('id="backed"')[1].split('</section>')[0];
    assert.match(recognition, /https:\/\/www\.jetro\.go\.jp\/services\/j-starx\/global_bootcamp_kyushu2\.html/);
    assert.match(recognition, locale === "en"
      ? /J-StarX Global Bootcamp Series in Kyushu<\/a> · Founder selected for the domestic bootcamp/
      : /J-StarX Global Bootcamp Series in Kyushu<\/a> · 創業者が国内ブートキャンプに採択/);
    assert.doesNotMatch(recognition, /backed by|funding|investment|出資|資金調達/i);
    assert.match(html, /id="trust"/);
  });

  test(`${locale}: D3 hero leads with mission and preserves the app and intervention dashboard`, () => {
    const hero = html.match(/<section class="hero">([\s\S]*?)<\/section>/)[1];
    const headline = locale === "en" ? "Let go of obsessions." : "執着を手放す。";
    const title = (locale === "en" ? "Anicca | " : "アニッチャ｜") + headline;
    const label = locale === "en" ? "See the intervention dashboard" : "介入の状況を見る";
    assert.ok(html.includes(`<title>${title}</title>`));
    assert.ok(html.includes(`<meta property="og:title" content="${title}">`));
    const mission = locale === "en" ? "End suffering." : "苦しみを終わらせる。";
    assert.ok(hero.includes(`id="mission-title">${mission}</h1>`));
    assert.ok(hero.includes('<h2 class="landing-rebus-headline">') && hero.includes(`${headline}</h2>`));
    assert.ok(hero.indexOf('id="mission-title"') < hero.indexOf('class="landing-rebus-headline"'));
    const links = [...hero.matchAll(/<a [^>]*href="([^"]+)"[^>]*>(.*?)<\/a>/g)];
    assert.deepEqual(links.slice(0, 2).map((link) => link[1]), ["#surfaces", "#let-go"]);
    assert.match(links[2][1], /^https:\/\/apps\.apple\.com\//);
    assert.equal(links[3][1], "/open/");
    assert.equal(links[3][2], `${label} <span aria-hidden="true">→</span>`);
    assert.equal(links[4][1], "#surfaces");
  });

  test(`${locale}: route-manifest.json sha256 matches shipped bytes`, () => {
    const hash = createHash("sha256").update(html).digest("hex");
    const routes = locale === "en" ? ["/", "/en"] : ["/ja"];
    for (const route of routes) {
      const entry = manifest.find((m) => m.public_route === route);
      assert.ok(entry, `Missing route-manifest entry for ${route}`);
      assert.equal(entry.sha256, hash, `route-manifest sha256 mismatch for ${route}`);
    }
  });
}
