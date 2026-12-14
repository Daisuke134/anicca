import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
for(const lang of ['en','ja']){
  const html=readFileSync(new URL('../pages/'+lang+'.html',import.meta.url),'utf8');
  test(lang+' image-first product walkthrough and single store campaign',()=>{
    assert.doesNotMatch(html,/<video|autoplay|<iframe/i);
    assert.equal(new Set([...html.matchAll(/href="(\/videos\/[^"]+\.mp4)"/g)].map(m=>m[1])).size,4);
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
    assert.match(html,/49210275962/);
    assert.match(html,/49217595864/);
    const trial=html.split('<figure id="clinging-results">')[1].split('</figure>')[0];
    const rows=[...trial.matchAll(/<span style="background:none">([^<]+)<.*?<b>([0-9]+) \/ 18<\/b>/g)];
    assert.deepEqual(rows.map(m=>[m[1],m[2]]),[
      ['OSim-8B','14'],['MIMESIS-4B','11'],['MIMESIS-9B','17'],['UserLM-8B','13']
    ]);
    for(const term of ['18/18','5/18','10/18','15/18','3.95','17.51','22.43','6.69','512']) assert.ok(trial.includes(term),term);
    assert.match(html,/14 \/ 18/);
    assert.match(html,/18 \/ 18/);
    assert.equal((html.match(/class="question"/g)||[]).length,3);
    assert.doesNotMatch(html,/<form|<input|<textarea|fetch\(|localStorage|sendBeacon|一番効く|the best intervention/i);
    // Japanese originals are permitted only in the date-and-text pinned App Store review quotes.
    const copy=html.replace(/<section id="reviews">[\s\S]*?<\/section>/u,section=>{
      const originals=section.match(/<blockquote lang="ja">[^<]+<\/blockquote>/gu)||[];
      assert.equal(originals.length,2);
      return section.replace(/<blockquote lang="ja">[^<]+<\/blockquote>/gu,'');
    });
    assert.doesNotMatch(copy.replace('lang="ja" href="/ja">日本語',''),lang==='en'?/[ぁ-んァ-ヶ一-龯]/:/real-\w+-en\.webp/);
  });
}
