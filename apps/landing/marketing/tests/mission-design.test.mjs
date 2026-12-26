import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const read=p=>readFileSync(new URL('../'+p,import.meta.url),'utf8');
for (const locale of ['en','ja']) {
 test(`${locale}: app-first home keeps navigation, brand and reduced motion`,()=>{
  const html=read(`pages/${locale}.html`),hero=html.match(/<section class="hero"[^>]*>[\s\S]*?<\/section>/)?.[0]||'';
  assert.equal((html.match(/<h1\b/g)||[]).length,1);
  assert.match(hero,/class="mascot"/);
  assert.match(hero,/class="store" href="https:\/\/apps\.apple\.com\//);
  assert.match(html,/prefers-reduced-motion:reduce/);assert.match(html,/a:focus-visible/);
  assert.match(html,/<meta name="robots" content="index,follow">/);
  assert.match(html,new RegExp(`rel="canonical" href="https://aniccaai.com/${locale}"`));
  assert.match(html,/href="\/blog\/manager"/);
 });
}
test('motion is bounded, pausable and honors reduced motion without JavaScript',()=>{
 const css=read('assets/styles.css');
 assert.match(css,/#motion-pause:checked[\s\S]*?animation-play-state:\s*paused/);
 assert.match(css,/@media\s*\(prefers-reduced-motion:\s*reduce\)[\s\S]*?\.manager-mission[\s\S]*?animation:\s*none/);
 assert.match(css,/\.manager-mission[\s\S]*?:focus-visible/);
});
test('mission typography wins legacy locale rules and Japanese reflows without a fixed narrow measure',()=>{
 const css=read('assets/styles.css');
 assert.match(css,/body\.manager-mission \.hero h1\{[^}]*font-size:clamp\(64px,7\.6vw,106px\)/);
 assert.match(css,/@media\(max-width:600px\)[\s\S]*body\.manager-mission:lang\(ja\) \.hero h1\{font-size:clamp\(32px,8vw,48px\);max-width:none\}/);
 assert.match(css,/body\.manager-mission:lang\(ja\) \.hero h1\{word-break:auto-phrase\}/);
});
