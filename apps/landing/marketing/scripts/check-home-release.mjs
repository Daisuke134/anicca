// Check the candidate immediately after the canonical overlay, before publisher injections.
import { createHash } from "node:crypto";
import {readFileSync} from 'node:fs';
import {join} from 'node:path';
import assert from 'node:assert/strict';

// D09 applies to the home overlay only. The research pages cite real surveys.
function containsRetiredSurvey(page) {
  const html = page.replace(/<!--[\s\S]*?-->|<(script|style)\b[^>]*>[\s\S]*?<\/\1\s*>/gi, '');
  const tags = /<[a-z][\w:-]*(?:[^<>"']|"[^"]*"|'[^']*')*>/gi;
  for (const [tag] of html.matchAll(tags)) {
    const attrs = /\s([^\s=/>]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))/g;
    for (const [, key, quoted, single, plain] of tag.matchAll(attrs)) {
      const name = key.toLowerCase();
      const value = (quoted ?? single ?? plain).trim().toLowerCase();
      if (name === 'id' && value === 'survey') return true;
      if (name === 'class' && value.split(/\s+/).includes('question')) return true;
      if (name === 'href') {
        if (value.endsWith('#survey')) return true;
        const url = new URL(value, 'https://aniccaai.com/');
        if (url.origin === 'https://aniccaai.com' && /^\/let-go\/?$/.test(url.pathname)) return true;
      }
    }
  }
  const copy = html.replace(tags, ' ').replace(/&nbsp;|\s+/gi, ' ');
  return /Rate difficulty letting go and distress|苦しさを各0[–-]4で回答|join an optional comparison|任意で比較に参加|利用者アンケートの設計|質問票の見本|利用\s*7\s*日後に聞く\s*3\s*問|Questionnaire preview only|Did it feel right for you\?|Preview the questionnaire|Three optional questions after seven days/i.test(copy);
}

const out=process.argv[2] || 'out';
const {files} = JSON.parse(readFileSync(new URL('../route-manifest.json', import.meta.url)));
for (const file of ['index.html','en.html','ja.html','managerbench.html','managerbench/ja.html']) {
  const page = readFileSync(join(out, file), 'utf8');
  const home = !file.startsWith('managerbench');
  const lang = file.endsWith('ja.html') ? 'ja' : 'en';
  assert.ok(page.includes(`<html lang="${lang}">`), file + ' wrong language');
  const required = home ? ['app','buddhism','reviews','faq'] : ['matched-pilot','countries','compare'];
  for (const id of required) assert.ok(page.includes('id="'+id+'"'), file+' lacks #'+id);
  if (home) {
    assert.ok(!containsRetiredSurvey(page), file+' contains a retired survey');
    assert.doesNotMatch(page, /Explore our work|Play Let Go|intervention dashboard|From chat to live comedy|data-hero-contract/, file+' still carries scattered home links');
    assert.doesNotMatch(page, /data-bench=|data-combo=|aria-controls="home-|id="matched-pilot"|id="pathway"/, file+' still contains comparison details');
    const stores = [...page.matchAll(/<a class="store" href="([^"]+)"/g)].map(m => m[1]);
    const target = `https://apps.apple.com/app/id6755129214?ct=home_${lang}&amp;pt=93486075&amp;mt=8`;
    assert.deepEqual(stores, [target, target], file+' wrong store links');
    const other = lang === 'ja' ? 'en' : 'ja';
    assert.ok(page.includes(`<a class="lang" lang="${other}" href="/${other}">`), file+' missing language switch');
    for (const path of ['/blog','/buddhism/','/letting-go-of-clinging/', '/privacy/'+lang, '/terms/'+lang]) {
      assert.ok(page.includes(`<a href="${path}">`), file+' lacks '+path);
    }
  } else {
    assert.equal(page.match(/data-combo="/g)?.length, 3, file+' missing comparison');
  }
  const entry = files.find(row => row.export_path === file);
  assert.equal(createHash('sha256').update(page).digest('hex'), entry?.sha256, file+' stale export');
}
console.log('Both home locales and both ManagerBench pages passed the publication check.');
