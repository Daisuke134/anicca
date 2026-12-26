// Takes a picture of each scene of the approved experience, named like the walk test's pictures.
// Only needed when the approved experience changes. Serve a copy of it in which the last line of its script also says
// `window.X={play,D}`, then: node shoot.cjs http://127.0.0.1:PORT OUT "$(npm root -g)/playwright" [names,with,commas]
// Shrink the results into approved/ (JPEG, 760 points high).
const only=(process.argv[5]||'').split(',').filter(Boolean);const {chromium}=require(process.argv[4]);const fs=require('fs');
const [,,url,out]=process.argv;fs.mkdirSync(out,{recursive:true});
// name: [scene in the experience, what to do there, seconds to wait]
const G=[['00-start','',[],1],['01-welcome','はじめて開く',['icon'],2.5],['02-breath','はじめて開く',['icon','breath'],3],['10-drop','はじめて開く',['icon','drop'],1.0],['03-worry','はじめて開く',['icon','worry'],0.8],
['05-home','ホーム画面',[],3],['07-deed','善行',['やってみる'],2],['08-jar','善行',['やってみる','やった'],2],['09-sit','瞑想',[],3],['11-precepts','五戒',['守れた'],1.2],['12-first-drop','水がめ',[],7],['13-hard','ホーム画面',['いま、つらい'],2],
['14-learned','反応から覚える',[],4.5],['51-ten','十日目の案内',[],3],['52-month','30日後',[],3],['53-vessels','その先',['vessels'],1.5],['54-renew','更新の前',[],4],['55-plans','七日間ためす',[],3]];
const Q=only.length?G.filter(g=>only.includes(g[0])):G;(async()=>{const b=await chromium.launch({channel:'chrome'});
await Promise.all([0,1,2].map(async w=>{for(let i=w;i<Q.length;i+=3){const [name,scene,acts,sec]=Q[i];
const p=await b.newPage({viewport:{width:430,height:932},deviceScaleFactor:1.5});p.setDefaultTimeout(15000);
try{await p.goto(url+'/index.html');const s=p.getByText('音なしで始める');if(scene){if(await s.count())await s.first().click();
await p.evaluate(n=>X.play(X.D.findIndex(d=>d.n[0]==n)),scene)}
const words=t=>p.waitForFunction(t=>document.querySelector('#ph').innerText.replace(/\s/g,'').includes(t),t,{timeout:45000});
for(const a of acts){if(a=='icon')await p.evaluate(()=>document.querySelector('#hs').onclick({stopPropagation(){}}));
else if(a=='breath')await words('吸って');else if(a=='drop')await words('できたね');else if(a=='worry')await words('心を重く');else if(a=='vessels')await words('合計100日');
else await p.locator('#ph').getByText(a,{exact:true}).first().click({timeout:20000})}
await p.waitForTimeout(sec*1000);await p.locator('#ph').screenshot({path:`${out}/${name}.png`});console.log('ok',name)}
catch(e){console.log('NG',name,String(e).slice(0,160));await p.screenshot({path:`${out}/ng-${name}.png`}).catch(()=>{})}await p.close()}}));await b.close()})();
