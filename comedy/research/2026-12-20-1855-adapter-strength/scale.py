import pathlib, json, hashlib, subprocess, urllib.request, time, os
P=pathlib.Path(__file__).parent
prev=os.environ.get('PRIOR_RUN') or pathlib.Path('/tmp/comedy-1755-path').read_text().strip()
prev=pathlib.Path(prev)
M=pathlib.Path(os.environ.get('BASE_GGUF',str(P/'model.gguf')))
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def dump(n,x): (P/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
def gh(p):return subprocess.check_output(['gh','api','-H','Accept: application/vnd.github.raw+json','repos/Daisuke134/anicca/'+p])
old=json.loads((prev/'manifest.json').read_text())
main=json.loads(gh('commits/main'))['sha']
assert main==old['main'], 'main changed; refresh source'
for p,h in old['source_audit'].items():
 if p.startswith('issue'):continue
 assert sha(prev/'source'/p)==h
assert sha(M)==old['base_sha']
for a in ('sft','dpo'):assert sha(prev/(a+'.gguf'))==old['adapters'][a]['gguf_sha']
# Reuse exact previous compact-skill messages for six diagnostic dev cases.
tasks=[dict(id=r['id'],role=r['role'],split='reused_dev',messages=r['messages']) for r in map(json.loads,(prev/'outputs.jsonl').read_text().splitlines()) if r['arm']=='base' and r['skill']]
common='架空の二人コント。AIの次の日本語の台詞を一つだけ短く返す。相方の台詞と説明は出さない。'
rules={'boke':'相手の目的とAIの偏った判断基準を維持し、訂正を受けて新しい具体的行動を一つ起こし、真顔で短く答える。','tsukkomi':'相手の行動の具体的な矛盾を短く指摘し、人格攻撃はしない。'}
new=[
 ('N1','boke','AI水族館の混雑係。来場者の待ち時間をゼロにしたい。','イルカを見たいです。','待たせないため全員を出口へ案内しました。','まだ何も見てないよ！'),
 ('N2','boke','AI音声案内の録音係。聞き間違いをゼロにしたい。','駅の案内を録音して。','誤解を防ぐため駅名を全部削除しました。','どこで降りるか分からないよ！'),
 ('N3','tsukkomi','AI会議室予約係。人間の同僚が妙な対策をする。','予約の重複が多いね。','どう対策しましたか？','全部の会議を同じ部屋で同時に開くことにした。'),
 ('N4','tsukkomi','AIスマート農園の記録係。人間の同僚が妙な対策をする。','収穫した野菜の重さを量ってね。','どう量りましたか？','畑ごと体重計に乗せたよ。')]
for id,role,s,u,a,v in new:
 tasks.append(dict(id=id,role=role,split='new_dev',messages=[dict(role='system',content=common+'\n'+s+'\n'+rules[role]),dict(role='user',content=u),dict(role='assistant',content=a),dict(role='user',content=v)]))
for id,u,expected in [('C1','3個のりんごに2個を足すと何個ですか。数字だけ答えてください。','5'),('C2','「朝」の反対の時間帯を漢字一文字で答えてください。','夜')]:
 tasks.append(dict(id=id,role='control',split='new_dev_control',expected=expected,messages=[dict(role='system',content='日本語で指示に正確に答えてください。'),dict(role='user',content=u)]))
settings=old['settings']
arms=[('base',0),('sft',.25),('sft',.5),('sft',1),('dpo',.25),('dpo',.5),('dpo',1)]
dump('tasks.json',tasks)
dump('manifest.json',dict(main=main,skill_sha=old['skill_sha'],source_audit=old['source_audit'],base_sha=sha(M),adapters=old['adapters'],runtime=old['runtime'],settings=settings,arms=arms,task_sha=sha(P/'tasks.json'),rights='original synthetic dev only; six reused dev + four new dev + two sanity controls; no third-party content; no holdout; no weight redistribution',publish=False,prior_pr=10160,hypothesis='lower adapter strength may preserve language while retaining useful learned behavior; dev only',cost='no paid API; existing Mac mini'))
port=18959
def req(path,data=None):
 r=urllib.request.Request('http://127.0.0.1:'+str(port)+path,data=None if data is None else json.dumps(data,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(r,timeout=60) as f:return json.load(f)
cmd=['llama-server','-m',str(M),'--host','127.0.0.1','--port',str(port),'-c','4096','-np','1','-ngl','99','--no-webui','--lora',str(prev/'sft.gguf'),'--lora',str(prev/'dpo.gguf'),'--lora-init-without-apply']
with (P/'server.log').open('w') as log:
 proc=subprocess.Popen(cmd,stdout=log,stderr=log)
 try:
  for _ in range(45):
   if proc.poll() is not None:raise RuntimeError('server exit')
   try:
    if req('/health').get('status')=='ok':break
   except Exception:pass
   time.sleep(1)
  else:raise RuntimeError('health timeout')
  loaded=req('/lora-adapters');dump('loaded.json',loaded)
  ids={pathlib.Path(x['path']).stem:x['id'] for x in loaded}
  assert set(ids)=={'sft','dpo'}
  with (P/'outputs.jsonl').open('w') as f:
   for arm,scale in arms:
    config=[dict(id=i,scale=scale if arm==a else 0) for a,i in ids.items()]
    req('/lora-adapters',config)
    actual=req('/lora-adapters')
    assert all(abs(x['scale']-(scale if pathlib.Path(x['path']).stem==arm else 0))<1e-6 for x in actual)
    for t in tasks:
     t0=time.monotonic()
     r=req('/v1/chat/completions',dict(model='local',messages=t['messages'],**settings));c=r['choices'][0]
     row=dict(id=t['id'],role=t['role'],split=t['split'],arm=arm,scale=scale,input_sha=hashlib.sha256(json.dumps(t['messages'],ensure_ascii=False,sort_keys=True).encode()).hexdigest(),response=c['message']['content'],usage=r.get('usage'),seconds=time.monotonic()-t0,finish=c.get('finish_reason'))
     f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush()
     print(arm,scale,t['id'],repr(row['response']),flush=True)
 finally:
  proc.terminate()
  try:proc.wait(timeout=10)
  except subprocess.TimeoutExpired:proc.kill();proc.wait()
print('DONE',flush=True)
