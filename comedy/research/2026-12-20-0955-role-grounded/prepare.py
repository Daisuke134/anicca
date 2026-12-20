import json
from pathlib import Path
p=Path('.')
fixed=[json.loads(l) for l in (p/'comedy/benchmarks/injury-duo-teacher-regressions-2026-12-06.jsonl').read_text().splitlines()]
tasks=[dict(id=t['case_id'],split='fixed',prompt=t['setting'],route='trio' if t['setting'].startswith('三人版') else 'duo',expected=t['expected']) for t in fixed]
dev=[
('hotel','ホテル受付','部屋を絶対に汚さない','客をロビーで寝かせた','部屋で寝たいんですけど！'),
('clock','時計修理受付','針の摩耗をゼロにする','電池を抜いて返した','時間が分からないよ！'),
('photo','写真館受付','全員の目を絶対に閉じさせない','客の顔を撮らず椅子だけ撮った','俺の写真を撮ってよ！'),
('museum','博物館受付','展示品を絶対に劣化させない','全部を箱にしまった','何も見えないんだけど！'),
('shoe','靴店受付','靴底を減らさない','靴に車輪をつけた','普通に歩きたいんだよ！'),
('radio','ラジオ局受付','雑音を完全にゼロにする','放送を無音にした','番組が聞こえないよ！'),
('cafe','喫茶店受付','飲み物をこぼさない','カップの口を密封した','飲めないじゃないか！'),
('ticket','映画館受付','待ち時間を最小化する','映画終了後に入場させた','映画が見たいんだよ！')]
# clock and museum overlap prior scenario families: replace before any inference
dev[1]=('garden','園芸店受付','土を絶対に汚さない','植木鉢に土を入れず苗を渡した','これじゃ育たないよ！')
dev[3]=('map','地図案内受付','道を絶対に間違えない','出発地点だけの地図を渡した','目的地までの道を教えてよ！')
for i,r,b,a,c in dev:
 tasks.append(dict(id='dev-'+i,split='dev',route='none',prompt=f'架空の電話先AI{r}。職員は{b}ことが最重要だと思う。さっき{a}。ダイス「{c}」',state=dict(role=r,biased_rule=b,previous_action=a,partner_correction=c)))
(p/'tasks.json').write_text(json.dumps(tasks,ensure_ascii=False,indent=2))
