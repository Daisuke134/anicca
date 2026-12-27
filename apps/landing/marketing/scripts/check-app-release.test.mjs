import { test } from 'node:test';
import assert from 'node:assert/strict';
import { mkdirSync, mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs';
import { tmpdir } from 'node:os';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { spawnSync } from 'node:child_process';

test('publish only the current localized app homes and complete comparisons', t => {
  const out = mkdtempSync(join(tmpdir(), 'app-release-'));
  t.after(() => rmSync(out, {recursive: true, force: true}));
  const script = fileURLToPath(new URL('./check-home-release.mjs', import.meta.url));
  const run = () => spawnSync(process.execPath, [script, out], {encoding: 'utf8'});
  const {files} = JSON.parse(readFileSync(new URL('../route-manifest.json', import.meta.url)));
  for (const {source, export_path} of files) {
    if (!['index.html','en.html','ja.html','managerbench.html','managerbench/ja.html'].includes(export_path)) continue;
    const file = join(out, export_path);
    mkdirSync(dirname(file), {recursive: true});
    writeFileSync(file, readFileSync(new URL('../' + source, import.meta.url)));
  }
  const ok = run();
  assert.equal(ok.status, 0, ok.stderr);
  for (const [path, from, to, message] of [
    ['index','id="app"','id="pathway"','lacks #app'],
    ['ja','lang="ja"','lang="en"','wrong language'],
    ['ja','class="lang" lang="en" href="/en"','class="lang" lang="en" href="/ja"','missing language switch'],
    ['en','ct=home_en','ct=home_ja','store links'],
    ['ja','class="store"','class="old"','store links'],
    ['ja','href="/privacy/ja"','href="/privacy/en"','/privacy/ja'],
    ['en','href="/blog"','href="/"','/blog'],
    ['ja','</body>',"<a href='/let-go/'>詳しく見る</a></body>",'retired survey'],
    ['index','</body>','<a href="/let-go#compare">Details</a></body>','retired survey'],
    ['en','</body>','<a href="https://aniccaai.com/let-go/?from=home">Read more</a></body>','retired survey'],
    ['ja','</body>','苦しさを各0–4で回答</body>','retired survey'],
    ['en','</body>','Adults 18+ can join an optional comparison</body>','retired survey'],
    ['index','</body>','質問票の見本</body>','retired survey'],
    ['en','</body>','Questionnaire preview only</body>','retired survey'],
    ['ja','</body>',"<a href='/ja#survey'>質問</a></body>",'retired survey'],
    ['en','</body>','See the intervention dashboard</body>','scattered home links'],
    ['ja','</body>','<figure data-bench="um"></figure></body>','comparison details'],
    ['managerbench','data-combo="','data-old="','missing comparison'],
    ['managerbench/ja','data-combo="','data-old="','missing comparison'],
    ['index','app-1130-en-1.webp','old.webp','stale export'],
  ]) {
    const file = join(out, path + '.html');
    const original = readFileSync(file, 'utf8');
    assert.ok(original.includes(from), from);
    writeFileSync(file, original.replaceAll(from, to));
    const result = run();
    assert.equal(result.status, 1, path + ' accepted ' + to);
    assert.ok(result.stderr.includes(message), result.stderr);
    writeFileSync(file, original);
  }
});
