// Tap through every chapter in one language; list spoken lines without a voice, and page errors. node walk.js 0|1 [rounds]
const {chromium}=require('playwright'),http=require('http'),fs=require('fs');const l=+process.argv[2];(async()=>{
const S=http.createServer((q,r)=>{try{const u=q.url.split('?')[0].slice(1)||'index.html';let d=fs.readFileSync(__dirname+'/'+u);if(u=='index.html')d=d.toString().replace('lang();play(0);','lang();play(0);window.G={D,play,sw(l){if(L!=l){L=l;lang()}audio(true)}};');r.end(d)}catch{r.statusCode=404;r.end()}}).listen(0);
const b=await chromium.launch({args:['--autoplay-policy=no-user-gesture-required']}),p=await b.newPage({viewport:{width:390,height:844}}),E=[];p.on('pageerror',e=>E.push(e.message));
await p.addInitScript(()=>{const f=window.setTimeout;window.setTimeout=(a,ms,...x)=>f(a,Math.min(ms||0,60),...x)});
await p.goto('http://localhost:'+S.address().port);await p.waitForTimeout(500);
const n=await p.evaluate(l=>{G.sw(l);return G.D.length},l);await p.evaluate(()=>document.getElementById('be').style.display='none');

for(let i=0;i<n;i++)for(let r=0;r<+(process.argv[3]||1);r++){await p.evaluate(i=>G.play(i),i);for(let k=0;k<14;k++){await p.waitForTimeout(70);const ok=await p.evaluate(r=>{const v=[...document.querySelectorAll('button')].filter(e=>e.offsetParent&&e.closest('#ph')&&e.id!='so'&&e.id!='la'&&e.id!='ag');if(!v.length)return 0;v[Math.floor(Math.random()*v.length)].click();return 1},r).catch(e=>E.push(e.message))}}
console.log(l?'en':'ja','chapters',n,'missing',JSON.stringify(await p.evaluate(()=>[...new Set(window.missing||[])]),null,1),'errors',[...new Set(E)]);await b.close();S.close()})()
