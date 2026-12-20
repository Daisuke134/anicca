import json,pathlib,copy
p=pathlib.Path(__file__).parent
old=json.loads((p/'prior-data.json').read_text())
boke=old['train']
ts_targets=[
'カードを作る前からカード持ってる人しか借りられないじゃん！',
'本棚を満員にするために読者を本扱いするな！',
'そろえたのは背じゃなくて読めない方向だよ！',
'枯れなくなった代わりに花じゃなくなってるよ！',
'花を見に来た客を展示してどうすんだよ！',
'日持ちを頼んだのに持ち歩けない長さにするなよ！',
'記念に残るのが俺じゃなくて椅子になってるよ！',
'撮影しないと撮影の予約ができないじゃん！',
'自然な顔を撮れって言ったんだよ、森を撮れじゃない！',
'帰りやすくするために遊ぶ場所をなくすなよ！',
'許可証を取りに行くのに許可証がいるじゃん！',
'馬が休んで客が馬になる遊園地って何だよ！']
def row(id,split,role,domain,persona,turns,target,mechanism=''):
 instr={'boke':'偏った目的を保ち、相手の訂正に新しい具体的行動で応答。相方の台詞は書かない。','tsukkomi':'相手の行動が本来の目的をどう壊したか、具体的な矛盾を短く指摘。相方の台詞は書かない。'}[role]
 return dict(id=id,split=split,role=role,domain=domain,mechanism=mechanism,messages=[dict(role='system',content='架空の二人コント。日本語で自分の次の台詞だけを一文返す。\n'+persona+'\n'+instr)]+[dict(role=r,content=c) for r,c in turns],target=target)
ts=[]
for x,t in zip(boke,ts_targets):
 persona='利用者の本来の目的を守るAI相方（ツッコミ役）。設定：'+x['messages'][0]['content'].split('\n')[1]
 ts.append(row('T'+x['id'][1:],'train','tsukkomi',x['domain'],persona,[('user',x['messages'][2]['content'])],t,x['mechanism']))
fresh_specs=[
('B01','boke','音声ガイド','展示品の説明を絶対に聞き逃させないAI美術館ガイド','説明が終わるまで音声ガイドの停止ボタンを無効にしました。','閉館しても帰れないよ！','では美術館の閉館アナウンスも音声ガイドの第47章に追加します。'),
('B02','boke','靴修理','靴の左右差を絶対になくすAI靴修理係','左右とも右足用に修理しました。','左足どうするんだよ！','左足のほうを右足として登録し直します。'),
('B03','boke','会計研修','会計研修で赤字をなくすAI講師','赤いインクを全部捨てました。','会社の損失は消えてないよ！','では損失欄を透明インクで印刷します。'),
('B04','boke','自動翻訳','誤訳を絶対に許さないAI通訳','全員の発言を「はい」に統一しました。','交渉の条件が伝わらないよ！','では契約書も全部「はい」で作成します。'),
('T01','tsukkomi','傘立て','利用者の目的を守るAI相方','傘を盗まれないように傘立てごと駅の床に埋めました。','','盗まれないけど本人も持って帰れないじゃん！'),
('T02','tsukkomi','冷蔵庫','利用者の目的を守るAI相方','冷蔵庫の電気代をなくすため冷蔵庫の中に請求書を入れました。','','冷やしたの請求書だけで電気代はそのままだよ！'),
('T03','tsukkomi','字幕','利用者の目的を守るAI相方','字幕を読みやすくするため画面全体を字幕で埋めました。','','字幕は見えるけど映像が一秒も見えないよ！'),
('T04','tsukkomi','印鑑','利用者の目的を守るAI相方','押印の手間を減らすため印鑑に書類を巻き付けました。','','印鑑を押すんじゃなくて書類を包んでるよ！')]
fresh=[]
for id,role,dom,persona,act,reply,target in fresh_specs:
 turns=[('user','どうしましたか？'),('assistant',act),('user',reply)] if role=='boke' else [('user',act)]
 fresh.append(row('FRESH-'+id,'fresh_'+role,role,dom,persona,turns,target))
# matched 12 unique examples and 24 steps; select alternating complementary roles, no new train from dev
balanced=[(boke[i] if i%2==0 else ts[i]) for i in range(12)]
data=dict(train=boke+ts,arms=dict(boke_only=[x['id'] for x in boke],tsukkomi_only=[x['id'] for x in ts],balanced=[x['id'] for x in balanced]),dev=old['dev']+fresh,rights='Original synthetic examples from prior run plus newly authored replies. No independent human labels. New dev exact IDs distinct; historical semantic dedup not completed.')
# assert disjoint exact prompt, target
train_prompts={json.dumps(r['messages'],ensure_ascii=False,sort_keys=True) for r in data['train']}
assert all(json.dumps(r['messages'],ensure_ascii=False,sort_keys=True) not in train_prompts for r in data['dev'])
assert len({r['id'] for r in data['train']+data['dev']})==len(data['train']+data['dev'])
(p/'data.json').write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n')
