import { runInNewContext } from 'node:vm';
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { createHash } from 'node:crypto';

const read = file => readFileSync(new URL('../' + file, import.meta.url), 'utf8');
const {files} = JSON.parse(read('route-manifest.json'));
for (const [route, lang] of [['/', 'en'], ['/en', 'en'], ['/ja', 'ja']]) {
  test(route + ' shows released 1.13.0 screens and preserves the store campaign', () => {
    const row = files.find(item => item.public_route === route);
    assert.equal(row.source, 'pages/' + lang + '.html');
    const html = read(row.source);
    assert.equal(row.sha256, createHash('sha256').update(html).digest('hex'));
    assert.deepEqual([...html.matchAll(/<img src="(\/home\/[^"]+\.webp)"/g)].map(m => m[1]),
      [1, 2, 3].map(n => '/home/app-1130-' + lang + '-' + n + '.webp'));
    assert.doesNotMatch(html, /version-note|Preview of Anicca 1\.13\.0|もうすぐ公開する1\.13\.0/);
    assert.equal(html.match(/class="store"/g)?.length, 2);
    assert.ok(html.includes('https://apps.apple.com/app/id6755129214?ct=home_' + lang + '&amp;'));
  });
}

for (const lang of ['en','ja']) {
  test(lang+' keeps the two cited comparison links on a real article section', () => {
    const home = read('pages/'+lang+'.html');
    const article = read('pages/managerbench'+(lang==='ja'?'-ja':'')+'.html');
    const script = [...home.matchAll(/<script>([\s\S]*?)<\/script>/g)].find(m=>m[1].includes('followBookmark'))?.[1];
    assert.ok(script);
    for (const [id, target] of [['clinging-v2', 'clinging'], ['gpu-v4', 'gpu']]) {
      assert.ok(article.includes('id="'+target+'"'));
      const visits = [];
      runInNewContext(script, {location:{hash:'#'+id,replace:u=>visits.push(u)}, addEventListener(){}});
      assert.deepEqual(visits, [(lang==='ja'?'/managerbench/ja':'/managerbench')+'#'+target]);
    }
  });
}
