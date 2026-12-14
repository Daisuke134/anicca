import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
for(const lang of ['en','ja']){
  const html=readFileSync(new URL('../pages/'+lang+'.html',import.meta.url),'utf8');
  test(lang+' image-first product walkthrough and single store campaign',()=>{
    assert.doesNotMatch(html,/<video|autoplay|<iframe/i);
    for(const id of ['welcome','home','interview','future']){
      assert.ok(html.includes('/home/real-'+id+'-'+lang+'.webp'));
      assert.ok(html.includes('id="scene-'+id+'"'));
    }
    assert.equal((html.match(/class="chapter-btn"/g)||[]).length,4);
    assert.equal((html.match(new RegExp('id6755129214[?]ct=home_'+lang,'g'))||[]).length,2);
    const ids=[...html.matchAll(/ id="([^"]+)"/g)].map(m=>m[1]);
    assert.equal(ids.length,new Set(ids).size);
    for(const [,id] of html.matchAll(/href="#([^"]+)"/g)) assert.ok(ids.includes(id),id);
  });
  test(lang+' evidence is separate from feedback and health outcomes',()=>{
    for(const v of ['0.383','0.356','0.355','2026-11-17','Hillstrom','Brier','Manager v1','AniccaWorld','0.8272','0.6896','644','24','49134278726','18 / 20','12 / 20']) assert.ok(html.includes(v),v);
    assert.match(html,lang==='ja'?/執着/:/clinging/i);
    assert.match(html,lang==='ja'?/未測定/:/Not measured/i);
    assert.match(html,lang==='ja'?/送信も保存もしません/:/nothing is sent or saved/i);
    assert.equal((html.match(/class="question"/g)||[]).length,3);
    assert.doesNotMatch(html,/<form|<input|<textarea|fetch\(|localStorage|sendBeacon|一番効く|the best intervention/i);
    assert.doesNotMatch(html.replace('lang="ja" href="/ja">日本語',''),lang==='en'?/[ぁ-んァ-ヶ一-龯]/:/real-\w+-en\.webp/);
  });
}
