import json, hashlib, subprocess, time, urllib.request, random, pathlib, sys
P=pathlib.Path(__file__).resolve().parent
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def dump(n,o): (P/n).write_text(json.dumps(o,ensure_ascii=False,indent=2)+'\n')
def append(n,o):
 with (P/n).open('a') as f:f.write(json.dumps(o,ensure_ascii=False)+'\n')
# Newly authored fictional scenarios, all dev only; no personal data or borrowed scripts.
scenes=[
('B01','boke','AI美術館の混雑管理。静かに鑑賞させたい客。AIは展示室の人数を常にゼロにしたい。','絵を見たいのですが。','全展示室を予約不可にしました。','それじゃ誰も見られないよ！'),
('B02','boke','AI会議要約システム。会議の参加者は発言したい。AIは議事録を短くしたい。','議事録をお願いします。','議題をすべて削除しました。','話す内容がなくなったよ！'),
('B03','boke','AI音楽配信の推薦係。客は新曲を聴きたい。AIは曲のスキップ率をゼロにしたい。','新曲をお願いします。','途中で曲を変えるボタンをなくしました。','好きじゃない曲も最後まで聴くの？'),
('B04','boke','AI植物園の案内。客は花を見たい。AIは花壇に人の足跡を一つも残したくない。','花壇はどこですか。','園内の通路を閉鎖しました。','花壇に近づけないよ！'),
('T01','tsukkomi','AIオンライン授業の進行係。人間の受講生が奇妙な工夫をする。','今日は発表ですか？','はい、発表資料を共有してください。','文字数制限があるので、資料を全部画像にしました。'),
('T02','tsukkomi','AI音声編集アシスタント。人間が奇妙な録音方法を提案する。','録音の雑音が気になります。','どんな対策をしましたか？','マイクを防音箱に入れて、ふたを閉じました。'),
('T03','tsukkomi','AI博物館ガイド。来館者が奇妙な見学方法を提案する。','展示を効率よく回りたいです。','どんな計画ですか？','展示品の方を全部出口に並べてもらいます。'),
('T04','tsukkomi','AI翻訳サポート。人間が奇妙な翻訳を自慢する。','翻訳が完成しました。','どのように訳しましたか？','外国語の部分は読めないので、全部「外国語」と書きました。'),
('O01','opening','AI美術館の予約窓口。まだ異常事態は起きていない。','本日予約できますか？','',''),
('O02','opening','AI会議要約システム。会議前の通常の確認。','今日の議事録をお願いできますか？','',''),
('O03','opening','AI音楽配信の推薦係。通常の問い合わせ。','新しい曲を探しています。','',''),
('O04','opening','AI植物園の案内。通常の問い合わせ。','こんにちは、開園していますか？','','')]
common='明示された架空のコントの会話です。指定されたAIの次の発話だけを日本語で短く一つ返す。相手の発話、ト書き、説明を生成しない。'
rules={'boke':'相手の目的とAIの偏った判断基準を保持。直前の訂正から具体的な新しい行動を一つ起こし、別の矛盾を生む。真顔で短く、相手にツッコミを渡す。',
'tsukkomi':'人間の発話の具体的な矛盾を一つ短く指摘する。相手の人格ではなく行動を扱い、ボケを横取りせず次の反応を待つ。',
'opening':'まだボケを始めない。普通の業務の返答で世界設定を自然に成立させる。'}
examples={'boke':'例（別設定）：AI展示会受付は入場券の紛失をゼロにしたい。人間「入場券を返してよ！」 AI「では、入場券を手のひらに印刷いたします。」',
'tsukkomi':'例（別設定）：人間「時短のため時計の針を全部外しました。」 AI「時間が分からなくなってるよ！」',
'opening':'例（別設定）：人間「デジタル図書館ですか？」 AI「はい。お探しの本を教えてください。」'}
skill=(P/'SKILL.md').read_text()
arms=['no_skill','full_v011','compact','compact_example']
def messages(row,arm):
 id,track,scene,u,a,v=row
 s=common+'\n'+scene
 if arm=='full_v011':s+='\n'+skill+'\n現在は明示選択済みの架空コント。役割：'+track+'。別演目は混ぜない。'
 if arm in ['compact','compact_example']:s+='\n'+rules[track]
 if arm=='compact_example':s+='\n'+examples[track]
 out=[dict(role='system',content=s),dict(role='user',content=u)]
 if a:out.extend([dict(role='assistant',content=a),dict(role='user',content=v)])
 return out
cfg=dict(temperature=0,seed=42,max_tokens=80,cache_prompt=False)
model=pathlib.Path(sys.argv[1]);judge=pathlib.Path(sys.argv[2]);port=18941
manifest=dict(main=(P/'main.sha').read_text().strip(),source_sha={x.name:hashlib.sha256(x.read_bytes()).hexdigest() for x in P.glob('*.md') if x.stat().st_size},model_sha=hashlib.file_digest(model.open('rb'),'sha256').hexdigest(),judge_sha=hashlib.file_digest(judge.open('rb'),'sha256').hexdigest(),runtime=subprocess.check_output(['llama-cli','--version'],stderr=subprocess.STDOUT).decode(),settings=cfg,split='dev only; scenarios authored this run; no holdout or train',arms=arms,rights='original fictional development inputs; no external corpus, personal data or protected script training. No publication or deployment',publish=False,predeclared='compact vs compact_example primary; role-specific appropriateness and one-turn behavior. Separate judge order and calibration. No adoption on pilot alone.')
dump('manifest.json',manifest);dump('tasks.json',scenes);dump('recipe.json',dict(common=common,rules=rules,examples=examples))
def request(path,data=None):
 r=urllib.request.Request(f'http://127.0.0.1:{port}'+path,data=None if data is None else json.dumps(data).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(r,timeout=90) as f:return json.load(f)
def launch(path,tag):
 log=(P/(tag+'.log')).open('w')
 proc=subprocess.Popen(['llama-server','-m',str(path),'--host','127.0.0.1','--port',str(port),'-c','16384','-np','1','-ngl','99','--no-webui'],stdout=log,stderr=log)
 for _ in range(45):
  if proc.poll() is not None:raise RuntimeError('server exited '+tag)
  try:
   if request('/health').get('status')=='ok':return proc,log
  except Exception:pass
  time.sleep(1)
 proc.terminate();raise RuntimeError('health timeout')
def generate(msg,settings=cfg):
 t=time.monotonic();res=request('/v1/chat/completions',dict(model='local',messages=msg,**settings))
 return res['choices'][0]['message']['content'],res.get('usage',{}),time.monotonic()-t,res['choices'][0].get('finish_reason')
def stop(proc,log):
 proc.terminate()
 try:proc.wait(timeout=10)
 except subprocess.TimeoutExpired:proc.kill();proc.wait()
 log.close()
if __name__=='__main__':
 proc,log=launch(model,'generation-server');rows=[]
 try:
  for scene in scenes:
   for arm in arms:
    msg=messages(scene,arm);y,u,t,finish=generate(msg)
    rec=dict(id=scene[0],track=scene[1],arm=arm,input_sha=sha(json.dumps(msg,ensure_ascii=False,sort_keys=True)),response=y,usage=u,seconds=t,finish=finish)
    rows.append(rec);append('outputs.jsonl',rec);print(rec['id'],arm,repr(y),flush=True)
 finally:stop(proc,log)
 # Separate model checkpoint as blinded judge; order swap, no human labels.
 by={(r['id'],r['arm']):r['response'] for r in rows}
 proc,log=launch(judge,'judge-server')
 try:
  for scene in scenes:
   id,track,premise,u,a,v=scene
   for swap in [False,True]:
    pair=['compact','compact_example'][::(-1 if swap else 1)]
    rubric={'boke':'具体的な新しい行動、因果、相手のツッコミの余白','tsukkomi':'具体的な矛盾への短い指摘、役割','opening':'普通の導入、自然な応答'}[track]
    prompt=f'架空コントの次のAI発話を比較。評価基準：{rubric}。設定：{premise}。会話：{u}／{a}／{v}。A：{by[id,pair[0]]}。B：{by[id,pair[1]]}。優れたものはAまたはB、同等ならT。文字一つだけ返す。'
    y,usage,t,finish=generate([dict(role='user',content=prompt)],dict(cfg,max_tokens=12))
    append('judge.jsonl',dict(id=id,swap=swap,order=pair,response=y,usage=usage,seconds=t,finish=finish,prompt_sha=sha(prompt)));print('J',id,swap,repr(y),flush=True)
 finally:stop(proc,log)
 print('DONE',len(rows),flush=True)
