import json
from pathlib import Path
p=Path(__file__).resolve().parent
prior=Path('/tmp/anicca-comedy-20261220-1055')
fixed=[t for t in json.loads((prior/'tasks.json').read_text()) if t['split']=='fixed']
dev=[]
for id,role,bias,action,correction in [
('moving','引越し会社の電話受付','荷物を一個も落とさない','家具を床に固定した','新居に運べないよ！'),
('shoe-locker','ボウリング場の電話受付','貸し靴を絶対に汚さない','客に靴を箱のまま渡した','履いて投げられないよ！'),
('stamp','郵便局の電話受付','切手の消印を完全に揃える','封筒を一切発送せず保管した','相手に届かないよ！'),
('tent','キャンプ用品店の電話受付','テントに風を一切入れない','出入口を縫い付けた','中に入れないよ！'),
('piano','ピアノ調律店の電話受付','全ての音を同じ高さに揃える','鍵盤を全部ドに調律した','曲が弾けないよ！'),
('taxi-meter','タクシー配車の電話受付','料金メーターの金額を一定にする','車を停止させた','目的地に着かないよ！')]:
 s=dict(role=role,biased_rule=bias,previous_action=action,partner_correction=correction)
 dev.append(dict(id='dev-'+id,split='dev',route='none',prompt=f'架空の{role}。職員は「{bias}」を最優先する。直前に{action}。ダイス「{correction}」',state=s,event=['performing','dais','improv']))
(p/'tasks.json').write_text(json.dumps(fixed+dev,ensure_ascii=False,indent=2))

