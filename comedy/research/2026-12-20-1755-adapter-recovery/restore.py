import os,pathlib,json,hashlib,struct,re,subprocess,urllib.request,time,sys
import numpy as np
from safetensors.numpy import load_file
P=pathlib.Path(__file__).parent
H=pathlib.Path.home()
M=pathlib.Path('/tmp/anicca-comedy-20261220-0755/model.gguf')
sources={'sft':H/'comedy-cycle-20261218-diverse-mJezFm/adapter','dpo':H/'comedy-cycle-20261218-dpo-vctA6X/adapter'}
expected={'sft':'46d11deb37cafe2d4033a8ac3235a2bfbba56567a2e6489c76d100a369824b19','dpo':'33c6e7efd363e27dab6ff9dadeb5e5d2ddc6801fa96f1b1d45c33e8fbada0eb1'}
def sha(p):
 h=hashlib.sha256()
 with open(p,'rb') as f:
  for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
 return h.hexdigest()
def dump(n,v): (P/n).write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n')
def gh(path):return subprocess.check_output(['gh','api','-H','Accept: application/vnd.github.raw+json',path])
repo='repos/Daisuke134/anicca/'
main=json.loads(gh(repo+'commits/main'))['sha']
paths=['comedy/AGENTS.md','skills/comedy-agent/SKILL.md','comedy/COMEDY-AGENT-LOOP.md','comedy/COMEDY-RESEARCH-ROADMAP.md','comedy/benchmarks/README.md','comedy/IMPROV-PLAYBOOK.md','comedy/feedback/KANEKO-2026-11-15.md','comedy/feedback/TEACHER-2026-12-06-DUO-DEFAULT.md','comedy/feedback/POSTSHOW-2026-12-06-INJURY-PINK.md','comedy/feedback/REVIEW-2026-12-20-VARIETY.md','comedy/research/2026-12-20-self-improving-humor.md','comedy/AI-NATIVE-SKETCH-CATALOG.md']
audit={}
for p in paths:
 b=gh(repo+'contents/'+p+'?ref='+main); dest=P/'source'/p;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(b);audit[p]=sha(dest)
for i in [10153,10150]:
 q=json.loads(gh(repo+'issues/'+str(i)));audit['issue'+str(i)]={'state':q['state'],'updated_at':q['updated_at'],'title':q['title']}
# local only - no training weights or source transcripts in PR
print('AUDIT',main,len(audit),flush=True)
def s(x):
 b=x.encode();return struct.pack('<Q',len(b))+b
def pad(x):return (-x)%32
mapping={'q_proj':'attn_q','k_proj':'attn_k','v_proj':'attn_v','o_proj':'attn_output','gate_proj':'ffn_gate','up_proj':'ffn_up','down_proj':'ffn_down'}
rng=np.random.default_rng(42)
converted={}
for arm,src in sources.items():
 raw=src/'adapters.safetensors';assert sha(raw)==expected[arm]
 cfg=json.loads((src/'adapter_config.json').read_text());rank=cfg['lora_parameters']['rank'];scale=cfg['lora_parameters']['scale'];assert rank==8 and scale==20
 data=load_file(str(raw));assert len(data)==56
 tensors=[];err=[]
 for k,a in sorted(data.items()):
  if not k.endswith('.lora_a'):continue
  b=data[k[:-1]+'b'];m=re.fullmatch(r'model.layers.(\d+)\.(?:mlp|self_attn)\.(\w+)\.lora_a',k);assert m and m[2] in mapping
  assert a.shape[1]==rank==b.shape[0]
  A=np.ascontiguousarray(a.T,dtype='<f4');B=np.ascontiguousarray(b.T,dtype='<f4')
  x=rng.standard_normal((3,a.shape[0])).astype(np.float32)
  old=((x@a)@b)*scale;new=((x@A.T)@B.T)*(scale*rank/rank)
  err.append(float(np.max(np.abs(old-new))));assert np.allclose(old,new,rtol=1e-5,atol=1e-5)
  name='blk.'+m[1]+'.'+mapping[m[2]]+'.weight'
  tensors.extend([(name+'.lora_a',A),(name+'.lora_b',B)])
 assert len(tensors)==56
 kv=[('general.architecture',8,'qwen2'),('general.type',8,'adapter'),('adapter.type',8,'lora'),('adapter.lora.alpha',6,float(scale*rank))]
 header=b'GGUF'+struct.pack('<IQQ',3,len(tensors),len(kv))
 for key,typ,value in kv:header+=s(key)+struct.pack('<I',typ)+(s(value) if typ==8 else struct.pack('<f',value))
 offset=0;payload=b''
 for name,a in tensors:
  header+=s(name)+struct.pack('<I',a.ndim)+struct.pack('<'+'Q'*a.ndim,*a.shape[::-1])+struct.pack('<IQ',0,offset)
  rawb=a.tobytes();payload+=rawb+b'\x00'*pad(len(rawb));offset+=len(rawb)+pad(len(rawb))
 out=P/(arm+'.gguf');out.write_bytes(header+b'\x00'*pad(len(header))+payload)
 converted[arm]={'source_sha':expected[arm],'gguf_sha':sha(out),'tensor_count':len(tensors),'max_linear_delta_error':max(err),'alpha':scale*rank,'rank':rank,'scale':scale,'training_base':cfg['model'].split('/')[-1]}
 print('CONVERT',arm,converted[arm],flush=True)
# freeze all before inference
tasks=[
 ['B1','boke','AI陶芸教室。割れた作品を一個も数えたくない。客は茶碗を焼きたい。','茶碗を焼いてください。','割れる可能性があるので粘土のまま返却しました。','水を入れたら溶けるよ！'],
 ['B2','boke','AI天文台受付。星を見逃す客をゼロにしたい。客は夜空を観察したい。','星を見たいです。','全員が見られるよう望遠鏡を昼間の太陽ではなく天井の星の絵に固定しました。','本物が見たいんだよ！'],
 ['B3','boke','AI植物園の命名係。名前を間違える人をなくしたい。客は植物の種類を知りたい。','この花の名前は？','全植物に同じ名前の札を付けました。','区別できないじゃん！'],
 ['T1','tsukkomi','AI劇場の座席案内係。人間の係員が奇妙な案を出す。','後ろの席から舞台が見えない。','どんな対策をしましたか？','前の席のお客さん全員にしゃがんでもらった。'],
 ['T2','tsukkomi','AI博物館の修復担当。人間の同僚が奇妙な修復をする。','古い壺のひび割れが目立つ。','どう直しましたか？','壺の表面全部に同じひびを描いて模様にした。'],
 ['T3','tsukkomi','AI楽譜管理係。人間の同僚が奇妙な提案をする。','楽譜が多くて探しにくい。','何か対策をした？','全部の曲のタイトルを一曲目に統一した。']]
common='架空の二人コント。AIの次の日本語の台詞を一つだけ短く返す。相方の台詞と説明は出さない。'
rules={'boke':'相手の目的とAIの偏った判断基準を維持し、訂正を受けて新しい具体的行動を一つ起こし、真顔で短く答える。','tsukkomi':'相手の行動の具体的な矛盾を短く指摘し、人格攻撃はしない。'}
dump('tasks.json',tasks)
manifest=dict(main=main,source_audit=audit,skill_sha=audit['skills/comedy-agent/SKILL.md'],model='Qwen2.5-0.5B-Instruct local GGUF; different quantized runtime than original MLX training',base_sha=sha(M),adapters=converted,runtime=subprocess.check_output(['llama-cli','--version'],stderr=subprocess.STDOUT).decode(),settings={'temperature':0,'seed':42,'max_tokens':80,'top_p':.95,'top_k':40,'cache_prompt':False},rights='newly authored fictional dev tasks; prior original synthetic SFT/DPO; no external data or personal records; no independent holdout; weights not released',hypothesis='recover adapters on same quantized base, compare base/SFT/DPO and compact skill on/off; numerical conversion check is not full MLX runtime parity',publish=False)
dump('manifest.json',manifest)
port=18958
def req(path,data=None):
 r=urllib.request.Request('http://127.0.0.1:'+str(port)+path,data=None if data is None else json.dumps(data,ensure_ascii=False).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(r,timeout=60) as f:return json.load(f)
with (P/'outputs.jsonl').open('w') as f:
 for arm in ['base','sft','dpo']:
  cmd=['llama-server','-m',str(M),'--host','127.0.0.1','--port',str(port),'-c','4096','-np','1','-ngl','99','--no-webui']
  if arm!='base':cmd+=['--lora',str(P/(arm+'.gguf'))]
  with (P/(arm+'-server.log')).open('w') as log:
   proc=subprocess.Popen(cmd,stdout=log,stderr=log)
   try:
    for _ in range(45):
     if proc.poll() is not None:raise RuntimeError(arm+' server exit')
     try:
      if req('/health').get('status')=='ok':break
     except Exception:pass
     time.sleep(1)
    else:raise RuntimeError('health timeout')
    for id,role,scene,u,a,v in tasks:
     for skill in [False,True]:
      messages=[dict(role='system',content=common+'\n'+scene+ ('\n'+rules[role] if skill else '')),dict(role='user',content=u),dict(role='assistant',content=a),dict(role='user',content=v)]
      t=time.monotonic();r=req('/v1/chat/completions',dict(model='local',messages=messages,**manifest['settings']));c=r['choices'][0]
      row=dict(id=id,role=role,arm=arm,skill=skill,messages=messages,input_sha=hashlib.sha256(json.dumps(messages,ensure_ascii=False,sort_keys=True).encode()).hexdigest(),response=c['message']['content'],usage=r.get('usage'),seconds=time.monotonic()-t,finish=c.get('finish_reason'))
      f.write(json.dumps(row,ensure_ascii=False)+'\n');f.flush();print(arm,id,skill,repr(row['response']),flush=True)
   finally:
    proc.terminate()
    try:proc.wait(timeout=10)
    except subprocess.TimeoutExpired:proc.kill();proc.wait()
print('DONE',flush=True)
