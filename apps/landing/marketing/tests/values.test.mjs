import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync, mkdirSync, readFileSync, rmSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';

// Catch missing, duplicated or unapproved Values in the actual exported home routes.
test('home overlay publishes exactly the three approved Values and preserves the mission', () => {
 const root = fileURLToPath(new URL('../', import.meta.url));
 const cwd = mkdtempSync(join(tmpdir(), 'marketing-values-'));
 try {
  mkdirSync(join(cwd, 'out'));
  const code = `import {readFileSync} from 'node:fs';globalThis.fetch=async url=>new Response(readFileSync(${JSON.stringify(root)}+String(url).split('/apps/landing/marketing/')[1]));await import(${JSON.stringify(new URL('../scripts/publish-overlay.mjs', import.meta.url).href)});`;
  const result = spawnSync(process.execPath, ['--input-type=module', '-e', code], {cwd, encoding:'utf8', env:{...process.env, MANAGER_MARKETING_REVISION:'a'.repeat(40)}});
  assert.equal(result.status, 0, result.stderr);
  for (const path of ['index.html', 'en.html', 'ja.html']) {
   const html = readFileSync(join(cwd, 'out', path), 'utf8');
   const ja = path === 'ja.html';
   assert.match(html, /© 2026 Anicca · End suffering\./);
   const sectionRE = /<section\b[^>]*id="values"[^>]*>([\s\S]*?)<\/section>/g;
   const sections = [...html.matchAll(sectionRE)];
   assert.equal(sections.length, 1, `${path}: one Values section`);
   const section = sections[0][1];
   const mission = html.indexOf(ja ? 'id="mission-title">苦しみを終わらせる。' : 'id="mission-title">End suffering.');
   assert.ok(mission >= 0 && mission < sections[0].index && sections[0].index < html.indexOf('id="backed"'));
   assert.deepEqual([...section.matchAll(/<h2[^>]*>(.*?)<\/h2>/g)].map(m=>m[1]), [ja ? '私たちの文化' : 'How we work']);
   assert.deepEqual([...section.matchAll(/<h3[^>]*>(.*?)<\/h3>/g)].map(m=>m[1]), ['One Flesh', 'Learn Deeply. Build Further.', ja ? '特定の人や端末に頼らない' : 'Built to keep working']);
   const opening = html.slice(0, sections[0].index);
   assert.ok(opening.lastIndexOf("<details") <= opening.lastIndexOf("</details>"), "values are not inside a disclosure");
   assert.doesNotMatch(section, /<details\b|<summary\b|aria-expanded=|\bhidden(?:\s|=|>)/i);
   const cards = [...section.matchAll(/<article\b[^>]*>([\s\S]*?)<\/article>/g)];
   assert.equal(cards.length, 3);
   for (const [, card] of cards) {
    const paragraphs = [...card.matchAll(/<p>(.*?)<\/p>/g)].map(m=>m[1]);
    assert.equal(paragraphs.length, 2, 'describe the principle and how it works');
    assert.ok(paragraphs.every(p=>p.length >= 35), 'each explanation must be readable in full');
   }
   assert.match(section, ja ? /一人が得た学びを全員で使える/ : /the whole team can use it/);
   assert.match(section, ja ? /受け取っただけで完了にせず/ : /Acknowledging work isn’t the same as finishing it/);
   assert.match(section, ja ? /再発明は罪/ : /Reinvention is a sin/);
   assert.match(section, ja ? /証拠を見直して方向を変え/ : /go back to the evidence, change course/);
   assert.match(section, ja ? /特定の端末に頼らず[^。]+目標/ : /Our goal is to keep work moving without making any one device a bottleneck/);
   assert.match(section, ja ? /必要な承認は残します/ : /human approval where it’s required/);
   assert.match(section, ja ? /使える方法や道具は再利用/ : /reuse proven methods/);
   assert.match(section, ja ? /人が判断の根拠を確かめ/ : /People can see what was decided, correct mistakes, and hold us accountable/);
   assert.doesNotMatch(section, /Copying means 100%|founder is AI|創業者はAI|<a\b/i);
  }
 } finally { rmSync(cwd, {recursive:true, force:true}); }
});
