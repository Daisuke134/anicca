import test from 'node:test';
import assert from 'node:assert/strict';
import {mkdtempSync,mkdirSync,readFileSync,existsSync} from 'node:fs';
import {tmpdir} from 'node:os';
import {join} from 'node:path';
import {spawnSync} from 'node:child_process';
import {fileURLToPath} from 'node:url';
const root=fileURLToPath(new URL('../',import.meta.url));
function run(stage=false,tamper=false,faults={},extraEnv={}){
 const cwd=mkdtempSync(join(tmpdir(),'marketing-assets-'));mkdirSync(join(cwd,'out'));
 const code=`import {readFileSync} from 'node:fs';const faults=${JSON.stringify(faults)};const counts={};globalThis.fetch=async url=>{const path=String(url).split('/apps/landing/marketing/')[1];counts[path]=(counts[path]||0)+1;const seq=faults[path];if(seq&&counts[path]<=seq.length){const code=seq[counts[path]-1];if(code==='network')throw new TypeError('fetch failed');return new Response('',{status:code});}let bytes=readFileSync(${JSON.stringify(root)}+path);if(${tamper}&&path==='assets/published-apps.json')bytes=Buffer.from('[]');return new Response(bytes)};process.argv=${JSON.stringify(stage?['node','publish','--stage']:['node','publish'])};try{await import(${JSON.stringify(new URL('../scripts/publish-overlay.mjs',import.meta.url).href)});}finally{console.error('FETCH_COUNTS='+JSON.stringify(counts));}`;
 const result=spawnSync(process.execPath,['--input-type=module','-e',code],{cwd,encoding:'utf8',env:{...process.env,MANAGER_MARKETING_REVISION:'a'.repeat(40),MANAGER_MARKETING_RETRY_DELAY_MS:'1',...extraEnv}});return {cwd,result};
}
test('immutable bridge stages the same hash-verified registry and icons before Next build',()=>{const {cwd,result}=run(true);assert.equal(result.status,0,result.stderr);assert.equal(readFileSync(join(cwd,'public/assets/manager-site/published-apps.json'),'utf8'),readFileSync(join(root,'assets/published-apps.json'),'utf8'));});
test('full overlay accepts only its expanded app asset allowlist',()=>{const {cwd,result}=run();assert.equal(result.status,0,result.stderr);assert.ok(existsSync(join(cwd,'out/assets/manager-site/apps/6759514159.png')));});
test('tampered registry fails before any output is written',()=>{const {cwd,result}=run(true,true);assert.notEqual(result.status,0);assert.equal(existsSync(join(cwd,'public/assets/manager-site/published-apps.json')),false);});
test('retries transient 503 and network errors on manifest and source fetches and succeeds',()=>{
 const {cwd,result}=run(true,false,{'route-manifest.json':[503],'assets/published-apps.json':[503,'network']});
 assert.equal(result.status,0,result.stderr);
 assert.equal(readFileSync(join(cwd,'public/assets/manager-site/published-apps.json'),'utf8'),readFileSync(join(root,'assets/published-apps.json'),'utf8'));
 const match=result.stderr.match(/FETCH_COUNTS=(\{.*\})/);
 assert.ok(match,'missing fetch count log');
 const counts=JSON.parse(match[1]);
 assert.equal(counts['route-manifest.json'],2);
 assert.equal(counts['assets/published-apps.json'],3);
});
test('fails fast without retrying permanent 404 source error',()=>{
 const {cwd,result}=run(true,false,{'assets/published-apps.json':[404,200]});
 assert.notEqual(result.status,0);
 assert.match(result.stderr,/Source HTTP 404/);
 assert.equal(existsSync(join(cwd,'public/assets/manager-site/published-apps.json')),false);
 const counts=JSON.parse(result.stderr.match(/FETCH_COUNTS=(\{.*\})/)[1]);
 assert.equal(counts['assets/published-apps.json'],1);
});
test('fails after exhausting retries on persistent 503 without writing partial output',()=>{
 const {cwd,result}=run(true,false,{'assets/published-apps.json':[503,503,503,503]});
 assert.notEqual(result.status,0);
 assert.match(result.stderr,/Source HTTP 503/);
 assert.equal(existsSync(join(cwd,'public/assets/manager-site/published-apps.json')),false);
 const counts=JSON.parse(result.stderr.match(/FETCH_COUNTS=(\{.*\})/)[1]);
 assert.equal(counts['assets/published-apps.json'],4);
});
