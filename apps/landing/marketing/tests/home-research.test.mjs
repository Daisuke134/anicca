import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
for (const locale of ['ja','en']) {
  const html=readFileSync(new URL('../pages/'+locale+'.html',import.meta.url),'utf8');
  test(locale+' visitors see all screens without switching tabs or filling a survey',()=>{
    assert.doesNotMatch(html,/scene\.hidden|active-gallery|id="survey"|Did it feel right for you|class="question"/i);
    assert.equal((html.match(/<article class="scene"/g)||[]).length,4);
  });
  test(locale+' card and articles can be opened directly and historical coverage is explicit',()=>{
    for (const id of ['manager-card','twin-study','manager-study']) {
      assert.match(html,new RegExp('<details[^>]*id="'+id+'"'));
    }
    assert.match(html,/id="archive"[\s\S]*GPT[^<]*4\/8/);
    assert.match(html,/2,?058/);
    assert.match(html,/66\.94/);
    assert.match(html,/66\.87/);
  });
}
