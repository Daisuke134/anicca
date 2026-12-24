import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';

for (const lang of ['en', 'ja']) {
  const html = readFileSync(new URL('../pages/' + lang + '.html', import.meta.url), 'utf8');
  const base = 'https://aniccaai.com';
  const attrs = [...html.matchAll(/<a (?=[^>]*class="(?:store|lang|brand)")[^>]*href="([^"]+)"/g)];
  for (const [query, expected] of [['', ''], ['?ct=%20', ''], ['?ct=ig_ja&src=private', 'ig_ja'],
                                    ['?ct=a%26b', 'a&b'], ['?ct=' + 'a'.repeat(31), '']]) {
    test(lang + ' store and locale tracking ' + query, () => {
      const links = attrs.map(m => new URL(m[1].replaceAll('&amp;', '&'), base));
      assert.equal(links.length, 4);
      const script = html.match(/<script id="store-campaign">([\s\S]*?)<\/script>/);
      assert.ok(script);
      runInNewContext(script[1], {URL, URLSearchParams, window:{location:{search: query}},
        document:{querySelectorAll:selector=>{
          assert.equal(selector, 'a.store, a.lang, a.brand');
          return links;
        }}});
      for (const url of links) {
        assert.equal(url.searchParams.get('src'), null);
        if (url.origin === base) {
          assert.equal(url.searchParams.get('ct'), expected || null);
        } else {
          assert.equal(url.origin + url.pathname, 'https://apps.apple.com/app/id6755129214');
          assert.equal(url.searchParams.get('pt'), '93486075');
          assert.equal(url.searchParams.get('mt'), '8');
          assert.deepEqual(url.searchParams.getAll('ct'), [expected || 'home_' + lang]);
        }
      }
    });
  }
}
