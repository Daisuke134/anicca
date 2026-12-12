import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
// R-04 (anicca-ops#1851): monochrome home, no brand dot, no eyebrow pill, no ringed mascot,
// plus Intervention Everywhere, Architecture loop and Model & Benchmarks sections.
for (const locale of ['en','ja']) {
 test(`${locale}: home drops the brand dot, eyebrow pill and mascot ring`,()=>{
  const html=read(`pages/${locale}.html`);
  assert.doesNotMatch(html,/brand-dot/);
  assert.doesNotMatch(html,/class="eyebrow/);
  const mascotCss=html.match(/\.landing-rebus-line \.mascot\{[^}]*\}/)?.[0]||'';
  assert.ok(mascotCss,'mascot rule present');
  assert.doesNotMatch(mascotCss,/border|box-shadow|border-radius|background/);
  if (locale==='en') assert.doesNotMatch(html,/<\/span><\/span>,/,'no comma right after the mascot');
 });
 test(`${locale}: home shows Intervention Everywhere with honest status labels`,()=>{
  const html=read(`pages/${locale}.html`);
  const ev=html.match(/<section[^>]*id="everywhere"[\s\S]*?<\/section>/)?.[0]||'';
  assert.ok(ev,'everywhere section');
  assert.equal((ev.match(/class="surface-card"/g)||[]).length,5);
  for (const name of ['TikTok','Bluesky','Reddit','YouTube Live','Twitch']) assert.match(ev,new RegExp(name));
  assert.match(ev,/class="status status-live"/);
  const live=[...ev.matchAll(/<li><span>([^<]*)<\/span><span class="status status-live">/g)].map(m=>m[1]);
  assert.deepEqual(live.sort(),(locale==='en'?['TikTok','X','iOS app']:['TikTok','X','iOSアプリ']).sort(),'only surfaces that run today are Live');
 });
 test(`${locale}: home explains the loop and links the model, benchmark and simulator`,()=>{
  const html=read(`pages/${locale}.html`);
  const ar=html.match(/<section[^>]*id="architecture"[\s\S]*?<\/section>/)?.[0]||'';
  assert.equal((ar.match(/<li>/g)||[]).length,5);
  const mb=html.match(/<section[^>]*id="model"[\s\S]*?<\/section>/)?.[0]||'';
  for (const path of ['tree/main/models/manager','tree/main/benchmarks/managerbench','blob/main/team/bench/LEADERBOARD.md','blob/main/models/manager/simulation/anicca_world.py'])
   assert.ok(mb.includes(`href="https://github.com/Daisuke134/anicca/${path}"`),path);
 });
}
