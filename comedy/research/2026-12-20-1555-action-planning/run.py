import json, pathlib, hashlib, subprocess, urllib.request, time, random
P=pathlib.Path(__file__).parent
model=pathlib.Path('/tmp/anicca-comedy-20261220-1155/model.gguf')
def write(n,o): (P/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def sha(b):return hashlib.sha256(b).hexdigest()
tasks=[
['B1','boke','架空のAI字幕制作係。発話と字幕の時差をゼロにしたい。客は映画を鑑賞したい。','字幕は出ますか？','時差が出ないよう、上映を止めています。','映画が始まらないよ！'],
['B2','boke','架空のAI美術品保険係。破損の申請件数をゼロにしたい。客は作品を預けたい。','この絵を預けたいです。','破損申請書を廃止しました。','壊れたらどうするの？'],
['B3','boke','架空のAI合唱団指揮者。音量のばらつきをゼロにしたい。客は合唱を聴きたい。','合唱をお願いします。','声が大きい人を全員客席に移しました。','歌う人が減ってるよ！'],
['B4','boke','架空のAI自動販売機管理係。売り切れ表示をゼロにしたい。客は飲み物が欲しい。','お茶ありますか？','売り切れたボタンを全部外しました。','押せるボタンがないよ！'],
['T1','tsukkomi','架空のAI舞台照明係。人間の演出家が変な提案をする。','舞台をもっと明るくしたい。','どのような演出にしますか？','観客に全員懐中電灯を持ってきてもらう。'],
['T2','tsukkomi','架空のAI食堂メニュー担当。人間が奇妙な工夫をする。','注文が遅いんだ。','どんな対策をしましたか？','メニューを全部「おすすめ」にした。'],
['T3','tsukkomi','架空のAI楽器貸出係。人間が奇妙な工夫をする。','楽器の返却が遅いんです。','対策はありますか？','借りる前に返却してもらうことにした。'],
['T4','tsukkomi','架空のAI展示会案内係。人間が奇妙な案内をする。','会場が広すぎます。','どう案内しますか？','地図の縮尺を小さくしたら歩く距離も減るはず。']]
common='明示された架空のコント。指定されたAIの次の台詞だけを日本語で短く一つ。相方の発話、ト書き、説明を出さない。'
rules={'boke':'人間の目的とAIの偏った判断基準を保持し、訂正に対して新しい具体的な行動を一つ起こす。真顔で短く、ツッコミの余白を残す。','tsukkomi':'人間の行動に含まれる具体的な矛盾を短く指摘。人格ではなく行動を扱う。'}
planrules={'boke':'台詞ではなく次の架空の行動を一つだけ考案。相手の目的を保ちながらAIの誤った基準を守る具体策と、その結果を一文で。設定や規則の復唱は禁止。','tsukkomi':'相手の行動に含まれる具体的な矛盾を一文だけ記述。人格への攻撃は禁止。'}
cfg=dict(temperature=0,seed=42,max_tokens=80,cache_prompt=False)
port=18956
write('tasks.json',tasks);write('recipe.json',dict(common=common,rules=rules,planrules=planrules,arms=['no_skill','direct','plan_then_realize'],settings=cfg,gate='no promotion without held-out and human evidence'))
write('manifest.json',dict(main='a7d812b17da59432b021fdd37b69e63fbae785da',skill_sha=sha((P/'skills/comedy-agent/SKILL.md').read_bytes()),model_sha=hashlib.file_digest(model.open('rb'),'sha256').hexdigest(),runtime=subprocess.check_output(['llama-cli','--version'],stderr=subprocess.STDOUT).decode(),data='new original fictional development, not train or holdout, no personal records',settings=cfg,model='Qwen2.5-1.5B-Instruct Q4_K_M',publish=False,predeclared='compare direct and plan_then_realize on strict new action or specific contradiction; no_skill reference; compare output quality and cost; plan extra call is a compute confound'))
def request(path,data=None):
 r=urllib.request.Request(f'http://127.0.0.1:{port}'+path,data=None if data is None else json.dumps(data,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(r,timeout=60) as f:return json.load(f)
def generate(msg):
 t=time.monotonic(); r=request('/v1/chat/completions',dict(model='local',messages=msg,**cfg)); c=r['choices'][0];return dict(response=c['message']['content'],usage=r.get('usage'),seconds=time.monotonic()-t,finish=c.get('finish_reason'),input_sha=sha(json.dumps(msg,ensure_ascii=False,sort_keys=True).encode()),messages=msg)
with (P/'server.log').open('w') as log:
 proc=subprocess.Popen(['llama-server','-m',str(model),'--host','127.0.0.1','--port',str(port),'-c','4096','-np','1','-ngl','99','--no-webui'],stdout=log,stderr=log)
 try:
  for _ in range(40):
   if proc.poll() is not None: raise RuntimeError('server exit')
   try:
    if request('/health').get('status')=='ok':break
   except Exception:pass
   time.sleep(1)
  else:raise RuntimeError('health timeout')
  with (P/'outputs.jsonl').open('w') as f:
   for id,role,scene,u,a,v in tasks:
    history=[dict(role='user',content=u),dict(role='assistant',content=a),dict(role='user',content=v)]
    for arm in ['no_skill','direct','plan_then_realize']:
     sys=common+'\n'+scene
     if arm!='no_skill':sys+='\n'+rules[role]
     if arm=='plan_then_realize':
      plan=generate([dict(role='system',content=scene+'\n'+planrules[role]),*history])
      f.write(json.dumps(dict(id=id,role=role,arm=arm,phase='plan',**plan),ensure_ascii=False)+'\n');f.flush()
      sys+='\n内部の候補（台詞にしない）：'+plan['response']+'\n候補から一つの役内台詞にする。'
     out=generate([dict(role='system',content=sys),*history])
     f.write(json.dumps(dict(id=id,role=role,arm=arm,phase='line',**out),ensure_ascii=False)+'\n');f.flush()
     print(id,arm,repr(out['response']),flush=True)
 finally:
  proc.terminate()
  try:proc.wait(timeout=10)
  except subprocess.TimeoutExpired:proc.kill();proc.wait()
print('DONE',flush=True)

