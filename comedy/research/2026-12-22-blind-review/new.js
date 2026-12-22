let idx=0,active=null,ratings=[];
const main=document.getElementById('main'),consent=document.getElementById('consent'),panel=document.getElementById('panel'),start=document.getElementById('start');
function el(tag,text){const n=document.createElement(tag);if(text!==undefined)n.textContent=text;return n}
function renderValue(v){return typeof v==='string'?v:v.map(x=>Array.isArray(x)?x.join('：'):x).join('\n')}
const packet_sha256='6404741ec6cd0922b93eb7b6787d6db11f14683d15addcf60489d2ace9592b8b';
let session=null;
const human=el('input');
human.type='checkbox';
const declaration=el('label');
declaration.append(human,document.createTextNode('自分で評価します（未選択は動作確認用の合成票）'));
start.before(declaration);
const save=el('button','結果をJSONで保存');
const withdraw=el('button','同意を撤回し画面内の評価を破棄');
const exclusion=el('button','撤回票をJSONで保存');
const note=el('p','保存済みのファイルは自動削除されません。提出後に撤回する場合は、この画面を閉じる前に撤回票を保存し、担当者に渡してください。');
function sync(){
  start.disabled=!consent.checked||!!session;
  panel.disabled=human.disabled=!!session;
  save.disabled=!consent.checked||!active||!ratings.length;
  withdraw.disabled=!active;
  exclusion.hidden=!session||!!active;
}
function reset(){
  if(!active)return;
  active=null; idx=0; ratings=[];
  consent.checked=false; consent.disabled=true;
  main.replaceChildren(el('p','同意を撤回し、画面内の評価を破棄しました。'));
  sync();
}
consent.onchange=()=>{if(!consent.checked&&active)reset();else sync()};
withdraw.onclick=reset;
function render(){main.replaceChildren();if(!active||!consent.checked){sync();return}if(idx>=active.items.length){main.append(el('h2','終了'));sync();return}const q=active.items[idx];main.append(el('h2',(idx+1)+' / '+active.items.length),el('pre',renderValue(q.context)));for(const arm of ['A','B']){const a=el('article');a.append(el('h3',arm),el('pre',renderValue(q[arm])));main.append(a)}for(const field of ['primary','secondary']){const f=el('fieldset');f.append(el('legend',q[field]));for(const [v,t] of [['A','A'],['B','B'],['tie','同程度'],['skip','評価しない']]){const l=el('label');const r=el('input');r.type='radio';r.name=field;r.value=v;l.append(r,document.createTextNode(t));f.append(l)}main.append(f)}const b=el('button','次へ');b.onclick=()=>{if(!active||!consent.checked||active.items[idx]!==q)return;const record={qid:q.qid};for(const field of ['primary','secondary'])record[field]=main.querySelector('input[name='+field+']:checked')?.value||'missing';ratings.push(record);idx++;render()};main.append(b);sync()}
start.onclick=()=>{
  if(!consent.checked||session)return;
  active=panels.find(p=>p.panel===Number(panel.value));
  if(!active)return;
  session={schema:'comedy-blind-review-v2',packet_sha256,panel:active.panel,
    rater_id:crypto.randomUUID(),source_type:human.checked?'human_declared':'synthetic'};
  render();
};
function download(stage){
  const data={...session,stage,consent:stage!=='withdrawn',ratings};
  const a=el('a');
  a.href=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));
  a.download='comedy-review-'+session.panel+'-'+stage+'.json';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),1000);
}
save.onclick=()=>{
  if(active&&consent.checked&&ratings.length)download(idx===active.items.length?'final':'partial');
};
exclusion.onclick=()=>{if(session&&!active)download('withdrawn')};
document.body.append(save,withdraw,exclusion,note);
sync();
