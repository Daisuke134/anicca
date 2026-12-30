import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';

const base = 'https://aniccaai.com';
for (const lang of ['en', 'ja']) {
  const html = readFileSync(new URL('../pages/' + lang + '.html', import.meta.url), 'utf8');
  const other = lang === 'en' ? 'ja' : 'en';

  test(lang + ' forwards only valid ct to both store buttons, both language switches and the brand', () => {
    const anchors = [...html.matchAll(/<a (?=[^>]*class="(brand|lang|store)")[^>]*href="([^"]+)"[^>]*>/g)];
    assert.deepEqual(anchors.map(m => m[1]), ['brand', 'lang', 'store', 'store', 'lang']);
    for (const [tag, role] of anchors) if (role === 'lang') assert.ok(tag.includes('lang="' + other + '"'));
    const script = html.match(/<script id="store-campaign">([\s\S]*?)<\/script>/)[1];
    for (const [query, ct] of [['', ''], ['%20', ''], ['%20ig_ja%20', 'ig_ja'], ['a%26b', 'a&b'],
      ['a%00b', ''], ['a'.repeat(30), 'a'.repeat(30)], ['a'.repeat(31), '']]) {
      const links = anchors.map(m => new URL(m[2].replaceAll('&amp;', '&'), base));
      const search = query ? '?ct=' + query + '&src=private' : '';
      runInNewContext(script, { URL, URLSearchParams, window: { location: { search } },
        document: { querySelectorAll(selector) {
          assert.equal(selector, 'a.store, a.lang, a.brand');
          return links;
        } } });
      for (const [i, url] of links.entries()) {
        const role = anchors[i][1];
        const store = role === 'store';
        const target = store ? 'https://apps.apple.com/app/id6755129214' : base + '/' + (role === 'lang' ? other : lang);
        const params = store ? { ct: ct || 'home_' + lang, pt: '93486075', mt: '8' } : ct ? { ct } : {};
        assert.equal(url.href.split('?')[0], target);
        assert.equal(url.hash, '');
        assert.deepEqual([...url.searchParams].sort(), Object.entries(params).sort());
      }
    }
    assert.doesNotMatch(html, /<form\b|<iframe\b|fetch\(|localStorage|sendBeacon|document\.cookie/);
  });

  test(lang + ' presents three public screenshots with localized descriptions at all widths', () => {
    const shots = html.match(/<div class="shots"[^>]*>([\s\S]*?)<\/div>/)[1];
    const images = [...shots.matchAll(/<img\b[^>]*>/g)];
    const topics = lang === 'ja' ? [/説法/, /鐘/, /川/] : [/talk/i, /bell/i, /river/i];
    assert.equal(images.length, 3);
    for (const [i, [tag]] of images.entries()) {
      assert.match(tag, /width="520"/);
      assert.match(tag, /height="1127"/);
      assert.match(tag.match(/ alt="([^"]+)"/)[1], topics[i]);
      assert.doesNotMatch(tag, /\bhidden\b/);
    }
    assert.doesNotMatch(html, /\.shots[^{]*\{[^}]*(?:display:\s*none|visibility:\s*hidden)/i);
    assert.doesNotMatch(html, /github\.com\/Daisuke134\/(?:anicca|anicca-ops)\/releases\//i);
    const externalBadges = new Set(['https://launchnest.io/badge/anicca.svg?variant=featured']);
    for (const [, src] of html.matchAll(/<(?:img|video|source)\b[^>]*\bsrc="([^"]+)"/g)) {
      if (externalBadges.has(src)) continue;
      assert.match(src, /^\/home\//);
    }
  });

  test(lang + ' keeps a single heading, local navigation, privacy and the iOS activities destination', () => {
    assert.ok(html.includes('<html lang="' + lang + '"'));
    assert.equal(html.match(/<h1\b/g)?.length, 1);
    assert.match(html, /<main>\s*<section class="hero">[\s\S]*?<h1>[^<]+<\/h1>/);
    const ids = [...html.matchAll(/ id="([^"]+)"/g)].map(m => m[1]);
    assert.equal(ids.length, new Set(ids).size);
    const nav = html.match(/<nav\b[^>]*>([\s\S]*?)<\/nav>/)[1];
    for (const id of ['app', 'buddhism', 'faq']) assert.ok(nav.includes('href="#' + id + '"'), id);
    for (const [, id] of html.matchAll(/href="#([^"]+)"/g)) assert.ok(ids.includes(id), id);
    assert.ok(html.includes('href="/privacy/' + lang + '"'));
    assert.ok(ids.includes('surfaces'), 'iOS menu needs #surfaces');
    const activities = html.split('id="surfaces"')[1];
    assert.ok(activities.includes('href="https://www.youtube.com/watch?v=DUs8cyg9I7k"'));
    assert.ok(activities.includes('href="https://www.tiktok.com/@anicca.jp/photo/7718371198517660948"'));
  });

  test(lang + ' provides keyboard focus and reduced motion styles', () => {
    assert.match(html, /:focus-visible[^{]*\{[^}]*outline:(?!\s*(?:none|0\b))[^;}]+/);
    assert.match(html, /@media\s*\(prefers-reduced-motion:\s*reduce\)\s*\{[^}]+\}/);
  });
}
