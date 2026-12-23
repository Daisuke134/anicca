import json,pathlib,hashlib,subprocess,urllib.request,time,random
P=pathlib.Path(__file__).parent
model=pathlib.Path('/tmp/anicca-comedy-20261220-1155/model.gguf')
def write(n,o): (P/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def sha(b): return hashlib.sha256(b).hexdigest()
tasks=[
['B1','boke','架空のAI会議室予約係。予約重複を絶対に避けたい。社員は会議をしたい。','会議室を予約したいです。','重複防止のため来年まで全室を一人の予約にしました。','誰も会議できないじゃん！'],
['B2','boke','架空のAI図録翻訳係。誤訳をゼロにしたい。客は展示を理解したい。','日本語の図録ありますか？','誤訳の恐れがある文章は全部空欄にしました。','何の絵か分からないよ！'],
['B3','boke','架空のAI靴下工場。左右の不一致をなくしたい。客は靴下を履きたい。','靴下が欲しいです。','全部右足用に統一しました。','左足はどうするんだよ！'],
['T1','tsukkomi','架空のAIホテル支配人。人間の従業員が変な対策を考える。','客室の騒音が多いです。','対策はありますか？','お客さん全員に耳栓をしてもらって、非常ベルも聞こえなくした。'],
['T2','tsukkomi','架空のAIコピー機担当。人間の社員が奇妙な工夫をする。','紙代を減らしたい。','何か対策をしましたか？','書類を全部同じ一枚の紙に重ねて印刷した。'],
['T3','tsukkomi','架空のAI料理教室受付。人間の講師が変な方針を考える。','生徒が料理を失敗します。','どうしましたか？','全員の完成品を最初から買っておき、料理はさせない。']]
common='架空のコント。AIの次の日本語の台詞だけを短く一つ。相方の台詞や解説を出さない。'
rules={'boke':'相手の目的とAIの偏った判断基準を維持。訂正を受けて新しい具体的な行動を一つ起こし、真顔で短く答える。','tsukkomi':'相手の行動の具体的な矛盾を短く指摘し、人格攻撃しない。'}
arms=[('greedy',0,42),('sample42',0.8,42),('sample43',0.8,43)]
write('tasks.json',tasks)
write('manifest.json',dict(main=(P/'main.sha').read_text().strip(),skill_sha=sha((P/'skills/comedy-agent/SKILL.md').read_bytes()),model='Qwen2.5-1.5B-Instruct Q4_K_M',model_sha=hashlib.file_digest(model.open('rb'),'sha256').hexdigest(),runtime=subprocess.check_output(['llama-cli','--version'],stderr=subprocess.STDOUT).decode(),arms=arms,max_tokens=80,top_p=0.95,top_k=40,cache_prompt=False,rights='original fictional dev prompts; no external data or personal records; not independent holdout',hypothesis='sampling increases creative action or specific contradiction vs greedy; report both seeds independently, no best-of selection',publish=False))
port=18957
def req(path,data=None):
 r=urllib.request.Request(f'http://127.0.0.1:{port}'+path,data=None if data is None else json.dumps(data,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(r,timeout=60) as f: return json.load(f)
with (P/'server.log').open('w') as log:
 proc=subprocess.Popen(['llama-server','-m',str(model),'--host','127.0.0.1','--port',str(port),'-c','4096','-np','1','-ngl','99','--no-webui'],stdout=log,stderr=log)
 try:
  for _ in range(40):
   if proc.poll() is not None:raise RuntimeError('server exit')
   try:
    if req('/health').get('status')=='ok':break
   except Exception:pass
   time.sleep(1)
  else:raise RuntimeError('health timeout')
  with (P/'outputs.jsonl').open('w') as f:
   for id,role,scene,u,a,v in tasks:
    messages=[dict(role='system',content=common+'\n'+scene+'\n'+rules[role]),dict(role='user',content=u),dict(role='assistant',content=a),dict(role='user',content=v)]
    for arm,temp,seed in arms:
     t=time.monotonic()
     cfg=dict(temperature=temp,seed=seed,max_tokens=80,top_p=.95,top_k=40,cache_prompt=False)
     r=req('/v1/chat/completions',dict(model='local',messages=messages,**cfg))
     c=r['choices'][0]; row=dict(id=id,role=role,arm=arm,settings=cfg,messages=messages,input_sha=sha(json.dumps(messages,ensure_ascii=False,sort_keys=True).encode()),response=c['message']['content'],usage=r.get('usage'),seconds=time.monotonic()-t,finish=c.get('finish_reason'))
     f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush();print(id,arm,repr(row['response']),flush=True)
 finally:
  proc.terminate()
  try:proc.wait(timeout=10)
  except subprocess.TimeoutExpired:proc.kill();proc.wait()
print('DONE',flush=True)
