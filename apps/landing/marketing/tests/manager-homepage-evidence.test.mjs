import test from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {readFileSync} from 'node:fs';
const read=(p)=>readFileSync(new URL(`../${p}`,import.meta.url),'utf8');
const manifest=JSON.parse(read('route-manifest.json')).files;
for(const locale of ['en','ja']) {
 const html=read(`pages/${locale}.html`);
 test(`${locale}: app-first, real Apple link and scope`,()=>{
  assert.match(html,new RegExp(`<html lang="${locale}">`));
  assert.equal([...html.matchAll(/<h1\b/g)].length,1);
  const store=[...html.matchAll(/class="store" href="([^"]+)"/g)].map(m=>new URL(m[1].replaceAll('&amp;','&')));
  assert.equal(store.length,2); for(const u of store) {assert.equal(u.hostname,'apps.apple.com');assert.ok(u.pathname.endsWith('/id6755129214'));assert.equal(u.searchParams.get('ct'),`home_${locale}`);}
  assert.doesNotMatch(html,/href="\/affirmation-app|id="simulation"|id="context"|441,570|OIDC checkpoint/i);
  assert.match(html,/href="\/blog\/manager"/);assert.match(html,/id="values"/);
  assert.match(html,locale==='en'?/Manager compares two replies and silence/:/Managerが返答案2つと沈黙を比較/);
  assert.match(html,new RegExp(`href="/privacy/${locale}"`));
  assert.match(html,locale==='en'?/daily check-ins and chat/i:/毎日の声かけとチャット/);
  assert.match(html,/prefers-reduced-motion:reduce/);assert.match(html,/a:focus-visible/);
  for (const route of locale==='en'?['/','/en']:['/ja']) assert.equal(manifest.find(m=>m.public_route===route)?.sha256,createHash('sha256').update(html).digest('hex'));
 });
}

for (const locale of ['en', 'ja']) {
  test(locale + ': the Manager explanation names the evaluation scope without promising a release', () => {
    const html = read('pages/' + locale + '.html');
    const lead = html.match(/<h2 id="model">[^<]+<\/h2>\s*<p class="lead">([^<]+)<\/p>/)?.[1];
    assert.ok(lead);
    assert.doesNotMatch(lead, /next (?:chat )?(?:build|version|release)|次版|次期リリース/i);
    assert.match(lead, locale === 'en' ? /in the chat design/i : /チャットの設計では/);
    assert.match(lead, locale === 'en' ? /haven’t verified.*App Store/ : /公開版.*確認できていません/);
  });
}
