import json,subprocess,hashlib
from pathlib import Path
p=Path(__file__).resolve().parent
repo='repos/Daisuke134/anicca/'
base=subprocess.check_output(['gh','api',repo+'branches/main','--jq','.commit.sha']).decode().strip()
(p/'main.sha').write_text(base+'\n')
prior=Path('/private/tmp/anicca-comedy-20261220-1255')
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
('parcel','宅配便の電話受付','荷物を絶対に紛失しない','全荷物を倉庫から出さないことにしました。','家に届かないじゃないか！'),
('shoe','靴の試着受付','左右の靴を絶対に混同しない','右足用しか販売しないことにしました。','左足どうするんだよ！'),
('piano','ピアノ調律の受付','音程のずれをゼロにする','全ての鍵盤を同じ音にしました。','曲が弾けないよ！'),
('pool','水泳教室の受付','水着を絶対に濡らさない','プールの水を全部抜きました。','泳げないよ！'),
('postal','郵便局の電話受付','宛先を絶対に間違えない','全ての手紙を差出人に返送しました。','相手に届かないよ！'),
('stair','階段設計会社の受付','段差をなくす','階段を一段だけにしました。','二階に上がれないよ！')]:
 dev.append(dict(id='dev-'+id,split='dev',route='none',role=role,bias=bias,action=action,correction=correction,event=['performing','dais','improv'],prompt=f'架空の{role}。職員は「{bias}」を最優先する。直前のAIの発話：{action} ダイス：{correction}'))
(p/'tasks.json').write_text(json.dumps(fixed+dev,ensure_ascii=False,indent=2))
print(base,json.dumps(hashes), (p/'inventory.txt').read_text())
