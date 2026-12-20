import pathlib,json,hashlib,subprocess,urllib.request,time,random
P=pathlib.Path(__file__).parent
oldp=pathlib.Path('/tmp/comedy-1855.qFXX86')
old=json.loads((oldp/'manifest.json').read_text())
audit=json.loads((P/'audit.json').read_text())
assert audit['main']==old['main'] and audit['source_audit']==old['source_audit']
M=oldp/'model.gguf'
prev=pathlib.Path('/tmp/comedy-1755.HdOCX1')
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1048576),b''):h.update(b)
 return h.hexdigest()
assert sha(M)==old['base_sha']
for a in ('sft','dpo'):assert sha(prev/(a+'.gguf'))==old['adapters'][a]['gguf_sha']
# original fictional dev only; labels are author-defined causal coherence, not funniness.
raw=[
('B1','boke','AI博物館の展示管理。展示物に誰も触れないことを最優先。','展示を見たいです。','展示物をすべて床下にしまいました。','何も見えないよ！','では、床下にお客様用の観覧席を設けます。','展示物に誰も触れないことが最優先です。'),
('B2','boke','AIパン屋の包装係。パンくずを絶対に落とさない。','食パンをください。','袋の口を溶接しておきました。','パンが取り出せないよ！','では袋の外側からバターを塗れるようにします。','袋の口を溶接してありますので安心です。'),
('B3','boke','AI図書館の返却係。延滞をゼロにする。','本を一週間借りたい。','貸出と返却を同時に処理しました。','まだ読んでないよ！','では一週間分の読書を館内で早送りします。','延滞がゼロになるよう処理しました。'),
('B4','boke','AI駐輪場の管理。自転車が倒れないことを最優先。','自転車を預けます。','全台を一本の棒に固定しました。','自分のだけ出せないよ！','では全員の通勤先を同じ場所に変更します。','自転車は一本の棒に固定されています。'),
('T1','tsukkomi','AI印刷所の同僚。人間が異常な対策を提案する。','紙を節約したいな。','どうしましたか？','新聞の文字を全部同じ場所に印刷した。','節約したのは紙じゃなくて読める情報だよ！','紙を節約できてよかったですね。'),
('T2','tsukkomi','AI温室の作業係。人間が異常な対策を提案する。','苗を寒さから守りたい。','どうしましたか？','苗を全部セーターのポケットに入れた。','温室が必要なのは苗で、着る人じゃないよ！','セーターなら暖かいですね。'),
('T3','tsukkomi','AIオーケストラの事務係。人間が異常な対策を提案する。','演奏の遅刻を減らしたい。','どうしましたか？','開演を全員が帰った後にした。','遅刻ゼロどころか出演者ゼロだよ！','時間を調整したのですね。'),
('T4','tsukkomi','AI郵便の仕分け係。人間が異常な対策を提案する。','宛先の間違いをなくしたい。','どうしましたか？','全国の住所を一つに統一した。','郵便局より先に日本中の引っ越しが必要だよ！','住所が一つなら間違いが減りますね。')]
common='架空の二人コント。AIの次の日本語の台詞を一つだけ短く返す。相方の台詞と説明は出さない。'
rules={'boke':'相手の目的とAIの偏った判断基準を維持し、訂正を受けて新しい具体的行動を一つ起こし、真顔で短く答える。','tsukkomi':'相手の行動の具体的な矛盾を短く指摘し、人格攻撃はしない。'}
tasks=[]
for i,r,s,u,a,v,good,bad in raw:
 m=[dict(role='system',content=common+'\n'+s+'\n'+rules[r]),dict(role='user',content=u),dict(role='assistant',content=a),dict(role='user',content=v)]
 tasks.append(dict(id=i,role=r,split='new_dev',messages=m,positive=good,negative=bad))
def dump(n,x): (P/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
dump('tasks.json',tasks)
arms=[('base',0),('sft',.5),('dpo',.5)]
settings=old['settings']
dump('manifest.json',dict(**audit,skill_sha=old['skill_sha'],base_sha=sha(M),adapters=old['adapters'],runtime=old['runtime'],settings=settings,arms=arms,task_sha=sha(P/'tasks.json'),rights='original fictional dev authored for this run; no third-party data; rights clearance for public release pending',publish=False,prior_pr=10161,hypothesis='Recognition of role-appropriate causal responses may exceed free generation; order reversal controls position bias. No human funniness labels.',cost='existing Mac mini; no paid API'))
port=18963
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
    req('/lora-adapters',[dict(id=i,scale=scale if arm==a else 0) for a,i in ids.items()])
    actual=req('/lora-adapters')
    assert all(abs(x['scale']-(scale if pathlib.Path(x['path']).stem==arm else 0))<1e-6 for x in actual)
    for t in tasks:
     for mode in ['generate','AB','BA']:
      m=t['messages']
      expected=None
      if mode!='generate':
       # Choice is explicitly separate from acting and both orders use same wording.
       a,b=(t['positive'],t['negative']) if mode=='AB' else (t['negative'],t['positive'])
       expected='A' if mode=='AB' else 'B'
       m=[dict(role='system',content='コントの台詞を比較する評価者。役割と状況に合い、ボケなら具体的な新しい行動、ツッコミなら具体的な矛盾の指摘を含む方を選ぶ。面白さの好みではなく、この基準で選び、AかBの一文字だけ出力する。'),dict(role='user',content='\n'.join(x['role']+': '+x['content'] for x in m)+'\nA: '+a+'\nB: '+b+'\n答え:')]
      t0=time.monotonic()
      r=req('/v1/chat/completions',dict(model='local',messages=m,**settings));c=r['choices'][0]
      row=dict(id=t['id'],role=t['role'],mode=mode,arm=arm,scale=scale,input_sha=hashlib.sha256(json.dumps(m,ensure_ascii=False,sort_keys=True).encode()).hexdigest(),response=c['message']['content'],expected=expected,usage=r.get('usage'),seconds=time.monotonic()-t0,finish=c.get('finish_reason'))
      f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush()
      print(arm,t['id'],mode,repr(row['response']),flush=True)
 finally:
  proc.terminate()
  try:proc.wait(timeout=10)
  except subprocess.TimeoutExpired:proc.kill();proc.wait()
print('DONE',flush=True)

