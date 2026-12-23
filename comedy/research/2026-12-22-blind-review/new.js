let idx=0,active=null,ratings=[];
const main=document.getElementById('main'),consent=document.getElementById('consent'),panel=document.getElementById('panel'),start=document.getElementById('start');
function el(tag,text){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n}
function renderValue(v){return typeof v==='string'?v:v.map(x=>Array.isArray(x)?x.join('：'):x).join('\n')}
const save=el('button','途中・終了時の結果をJSONで保存');
const withdraw=el('button','同意を撤回し未保存の評価を破棄');
const note=el('p','保存済みJSONは端末から自動削除されません。提出済みデータの撤回方法は別途説明に従ってください。');
function sync(){start.disabled=!consent.checked||!!active;panel.disabled=!!active;save.disabled=!consent.checked||!active||ratings.length===0;withdraw.disabled=!consent.checked&&!active}
function reset(){active=null;idx=0;ratings=[];consent.checked=false;main.replaceChildren(el('p','評価を中止し、画面内の評価を破棄しました。'));sync()}
consent.onchange=()=>{if(!consent.checked&&active)reset();else sync()};withdraw.onclick=reset;
function render(){main.replaceChildren();if(!active||!consent.checked){sync();return}if(idx>=active.items.length){main.append(el('h2','終了'));sync();return}const q=active.items[idx];main.append(el('h2',(idx+1)+' / '+active.items.length),el('pre',renderValue(q.context)));for(const arm of ['A','B']){const a=el('article');a.append(el('h3',arm),el('pre',renderValue(q[arm])));main.append(a)}for(const field of ['primary','secondary']){const f=el('fieldset');f.append(el('legend',q[field]));for(const [v,t] of [['A','A'],['B','B'],['tie','同程度'],['skip','評価しない']]){const l=el('label');const r=el('input');r.type='radio';r.name=field;r.value=v;l.append(r,document.createTextNode(t));f.append(l)}main.append(f)}const b=el('button','次へ');b.onclick=()=>{if(!active||!consent.checked||active.items[idx]!==q)return;const record={qid:q.qid};for(const field of ['primary','secondary'])record[field]=main.querySelector('input[name='+field+']:checked')?.value||'missing';ratings.push(record);idx++;render()};main.append(b);sync()}
start.onclick=()=>{if(!consent.checked||active)return;const p=panels.find(p=>p.panel===Number(panel.value));if(!p)return;active=p;idx=0;ratings=[];render()};
save.onclick=()=>{if(!active||!consent.checked||!ratings.length)return;const data={schema:'comedy-blind-review-v1',panel:active.panel,consent:true,ratings};const a=el('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));a.download='comedy-review-'+active.panel+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)};
document.body.append(save,withdraw,note);sync();
