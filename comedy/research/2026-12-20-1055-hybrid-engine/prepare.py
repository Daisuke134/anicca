import json
from pathlib import Path
p=Path(__file__).resolve().parent
fixed=[t for t in json.loads((p/'tasks.json').read_text()) if t['split']=='fixed']
events={
'01':('standby','unknown','prepare'),
'02':('standby','dais','not_cue'),
'03':('standby','dais','start'),
'05':('await_where','dais','where'),
'06':('await_punchline','dais','punchline'),
'07':('performing','guest','arrival'),
'08':('performing','guest','arrival'),
'09':('performing','dais','end'),
'11':('performing','audience','voice')}
for t in fixed:
 t['event']=events.get(t['id'][-2:],('performing','dais','improv'))
dev=[]
for id,role,bias,action,correction in [
 ('aquarium','水族館の電話受付','魚の移動距離をゼロにする','魚の水槽を一か所に集めた','魚が混ざっちゃうよ！'),
 ('tailor','仕立屋の電話受付','布の余りをゼロにする','客の袖を短く切った','腕が入らないよ！'),
 ('museum-clock','時計展示の電話受付','展示時計の時刻を完全一致させる','全部の電池を抜いた','時間が分からないよ！'),
 ('locker','コインロッカーの電話受付','鍵の紛失件数をゼロにする','鍵をすべて受付に保管した','荷物を出せないよ！'),
 ('flower','花屋の電話受付','花の水を絶対に無駄にしない','客に空の花瓶だけ渡した','花はどこだよ！'),
 ('laundry-tag','クリーニングの電話受付','服の取り違えをゼロにする','客の服に住所を書いた','そのまま着られないよ！')]:
 state=dict(role=role,biased_rule=bias,previous_action=action,partner_correction=correction)
 dev.append(dict(id='dev-'+id,split='dev',route='none',prompt=f'架空の{role}。職員は「{bias}」を最優先する。直前に{action}。ダイス「{correction}」',state=state,event=('performing','dais','improv')))
(p/'tasks.json').write_text(json.dumps(fixed+dev,ensure_ascii=False,indent=2))

