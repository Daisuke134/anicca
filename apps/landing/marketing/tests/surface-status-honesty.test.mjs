import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
// R-04 follow-up (anicca-ops#1851): a surface is labelled Live only if it runs today.
// Source: team/ACCOUNTS-SCOREBOARD.md in anicca-ops (2026-12-13): Instagram accounts disabled,
// Bluesky accounts have no posts, no Reddit account, client work has no delivered job.
const LIVE={en:'Live',ja:'稼働中'};
for (const locale of ['en','ja']) {
 test(`${locale}: Intervention Everywhere labels only running surfaces as live`,()=>{
  const html=read(`pages/${locale}.html`);
  const sec=html.match(/<section[^>]*id="surfaces"[\s\S]*?<\/section>/)?.[0]||'';
  assert.ok(sec,'surfaces section');
  const cards=[...sec.matchAll(/<li><span class="status">([^<]*)<\/span><strong>([^<]*)<\/strong><p>([^<]*)<\/p><\/li>/g)];
  assert.equal(cards.length,5);
  const live=cards.filter(c=>c[1]===LIVE[locale]).map(c=>c[2]);
  assert.deepEqual(live,['Apps','Socials']);
  const socials=cards.find(c=>c[2]==='Socials')[3];
  const liveClause=socials.split(locale==='en'?'.':'。')[0];
  for (const notLive of ['Bluesky','Instagram','Reddit']) assert.doesNotMatch(liveClause,new RegExp(notLive));
 });
}
