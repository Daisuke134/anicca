import test from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
for(const lang of ['en','ja']){
 const h=readFileSync(new URL('../pages/'+lang+'.html',import.meta.url),'utf8');
 test(lang+' channels show different statuses and separate reach from outcomes',()=>{
  const body=h.split('id="surfaces"')[1].split('</section>')[0];
  const channels=Array.from(body.matchAll(/data-channel="([^"]+)" data-stage="([^"]+)"/g),m=>m.slice(1));
  assert.deepEqual(channels,[['chat','live'],['stage','published'],['stream','pilot'],['audio','planned'],['social','published'],['teams','research']]);
  for(const id of ['DUs8cyg9I7k','AxYXImQY-2o','7718371198517660948'])assert.ok(body.includes(id));
  assert.match(body,lang==='en'?/Radio and podcasts/:/ラジオとポッドキャスト/);
  assert.match(body,lang==='en'?/distress/:/苦しさ/);
 });
}
