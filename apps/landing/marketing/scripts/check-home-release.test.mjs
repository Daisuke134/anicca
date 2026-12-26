import { test } from 'node:test';
import { strict as assert } from 'node:assert';
import { mkdtempSync, mkdirSync, rmSync, readFileSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

test('accept current pages and reject a stale locale or missing comparison', t => {
  const out = mkdtempSync(join(tmpdir(), 'home-release-'));
  t.after(() => rmSync(out, {recursive: true, force: true}));
  mkdirSync(join(out, 'managerbench'));
  const run = () => spawnSync(process.execPath, [fileURLToPath(new URL('./check-home-release.mjs', import.meta.url)), out], {encoding: 'utf8'});
  const pages = {'index': 'en', 'en': 'en', 'ja': 'ja', 'managerbench': 'managerbench', 'managerbench/ja': 'managerbench-ja'};
  for (const [path, page] of Object.entries(pages)) {
    writeFileSync(join(out, path + '.html'), readFileSync(new URL('../pages/' + page + '.html', import.meta.url)));
  }
  for (const [path, mutate] of [
    ['ja', html => html + '<a class="guide-link" href="/let-go/">詳しく見る</a>'],
    ['index', html => html + "<a href='/let-go#compare'>Details</a>"],
    ['en', html => html + '<a href="https://aniccaai.com/let-go/?from=home">Read more</a>'],
    ['index', html => html + '<p>Rate difficulty letting go and distress from 0–4</p>'],
    ['ja', html => html + '<p>考えの離れにくさ・苦しさを各0–4で回答</p>'],
    ['en', html => html + '<p>Adults 18+ can join an optional comparison</p>'],
    ['ja', html => html + '<a href="/let-go/">比較を図で試す</a>'],
    ['en', html => html + '<p>In the next chat build, Manager compares</p>'],
    ['ja', html => html + '<p>次版の通常チャットでは</p>'],
    ['ja', html => html.replaceAll('href="/managerbench/ja"', 'href="/managerbench"')],
    ['en', html => html.replace('id="leaderboard"', 'id="missing"')],
    ['index', html => html + '<figure data-bench="um"></figure>'],
  ]) {
    const file = join(out, path + '.html');
    const original = readFileSync(file, 'utf8');
    writeFileSync(file, mutate(original));
    assert.equal(run().status, 1, path + ' accepted broken home');
    writeFileSync(file, original);
  }
  const ok = run();
  assert.equal(ok.status, 0, ok.stderr);
  for (const [path, text] of [['ja','質問票の見本'], ['en','Questionnaire preview only'], ['index','利用者アンケートの設計'], ['managerbench/ja',''], ['managerbench','']]) {
    const file = join(out, path + '.html');
    const original = readFileSync(file, 'utf8');
    writeFileSync(file, text ? original + text : original.replace('data-combo="', 'data-old-combo="'));
    const bad = run();
    assert.equal(bad.status, 1);
    assert.match(bad.stderr, text ? /contains a retired survey/ : /missing comparison/);
    writeFileSync(file, original);
  }
});
