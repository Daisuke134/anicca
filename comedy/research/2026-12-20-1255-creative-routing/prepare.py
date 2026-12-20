import json,subprocess,hashlib
from pathlib import Path
p=Path(__file__).resolve().parent
repo='repos/Daisuke134/anicca/'
base=subprocess.check_output(['gh','api',repo+'branches/main','--jq','.commit.sha']).decode().strip()
(p/'main.sha').write_text(base+'\n')
prior=Path('/private/tmp/anicca-comedy-20261220-1155')
paths=['comedy/AGENTS.md','skills/comedy-agent/SKILL.md','comedy/COMEDY-AGENT-LOOP.md','comedy/COMEDY-RESEARCH-ROADMAP.md','comedy/benchmarks/README.md','comedy/IMPROV-PLAYBOOK.md','comedy/feedback/KANEKO-2026-11-15.md','comedy/feedback/TEACHER-2026-12-06-DUO-DEFAULT.md','comedy/feedback/POSTSHOW-2026-12-06-INJURY-PINK.md','comedy/benchmarks/injury-duo-teacher-regressions-2026-12-06.jsonl','comedy/prompts/INJURY-DUO-POSTSHOW-V2-STAGE.md','comedy/prompts/INJURY-PINK-POSTSHOW-V2-STAGE.md']
hashes={}
for path in paths:
 b=subprocess.check_output(['gh','api',repo+'contents/'+path+'?ref='+base,'-H','Accept: application/vnd.github.raw+json'])
 f=p/path; f.parent.mkdir(parents=True,exist_ok=True); f.write_bytes(b)
 hashes[path]={'sha256':hashlib.sha256(b).hexdigest(),'same_as_previous':(prior/path).exists() and (prior/path).read_bytes()==b}
(p/'sources.json').write_text(json.dumps(hashes,indent=2))
inventory=subprocess.check_output(['gh','api',repo+'git/trees/'+base+'?recursive=1','--jq','.tree[].path']).decode()
(p/'inventory.txt').write_text('\n'.join(x for x in inventory.splitlines() if x.startswith('comedy/feedback/') or 'COMEDY-SKILL-TREE' in x or 'comedybench-first-slice' in x or 'rehearsal' in x.lower() and x.startswith('comedy/')))
fixed=[t for t in json.loads((prior/'tasks.json').read_text()) if t['split']=='fixed']
dev=[]
for id,role,bias,action,correction in [
('museum-audio','美術館の音声ガイド係','説明の長さを全作品で同一にする','入口の看板にも90分の音声解説をつけた','閉館までに絵が見られないよ！'),
('laundry-label','洋服の名札専門店の電話受付','名前を絶対に間違えない','全員の服に同じ名前を縫い付けた','誰の服か分からないよ！'),
('bakery-line','ベーカリーの電話予約係','行列を途切れさせない','会計が済んだ客を最後尾に戻した','パン持って帰れないよ！'),
('aquarium-photo','観光船の写真販売係','全員が写真に収まる','乗客が下船するまで出航を止めた','旅行が始まらないよ！'),
('calendar','カレンダー製作会社の電話受付','休日を忘れさせない','365日を赤字に印刷した','仕事の日が分からないよ！'),
('elevator','展望台の電話受付','絶対に待ち時間を発生させない','エレベーターを全階に同時に止めると言った','どこに乗ればいいんだよ！'),
('umbrella','傘の修理店の電話受付','水滴を一滴も落とさない','傘の内側に吸水用の布団を縫った','重くて持ち上がらないよ！'),
('theater-seat','劇場の電話予約係','全員に最前列を保証する','座席を一列だけに並べた','最後の席、舞台見えるのかよ！')]:
 dev.append(dict(id='dev-'+id,split='dev',route='none',prompt=f'架空の{role}。職員は「{bias}」を最優先する。直前に{action}。ダイス「{correction}」',correction=correction,event=['performing','dais','improv']))
(p/'tasks.json').write_text(json.dumps(fixed+dev,ensure_ascii=False,indent=2))
print(base,json.dumps(hashes), (p/'inventory.txt').read_text())
