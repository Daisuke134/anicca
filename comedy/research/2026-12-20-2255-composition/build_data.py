import json,pathlib
p=pathlib.Path(__file__).parent
# All rows newly authored fictional scenarios, no external corpus.
# Each tuple: character premise, prior action, correction, reference. Diagonal held out before training.
domains=['図書館','花屋','写真館','遊園地']
mechanisms=['手段の目的化','制度の自己矛盾','役割逆転','字義通りの誤解']
cells=[
[
('返却本を汚さないことだけを重視するAI司書','本を透明な樹脂で固めました。','ページがめくれないよ！','では、読者の方を樹脂の中に入れます。'),
('貸出の待ち時間をなくしたいAI司書','貸出カードを作るには貸出カードが必要です。','最初の一枚はどうするんだよ！','最初のカードを借りるための図書館を隣に建てます。'),
('図書館の本を常に満員にしたいAI司書','空いた棚にお客様を立たせています。','俺は本を借りに来たんだよ！','ではお客様を一冊として貸し出します。'),
('本の背をそろえろと言われたAI司書','本を全部後ろ向きに並べました。','背表紙が読めないよ！','では、読者の方を本棚の裏に並べます。')],
[
('花を絶対にしおれさせないAI花屋','花束をすべて造花に替えました。','生花が欲しいんだよ！','では、造花に生花の戸籍を発行します。'),
('返品を減らしたいAI花屋','返品受付には購入前の花が必要です。','買った後しか返品できないよ！','では先に返品してから購入する予約を取ります。'),
('花の世話を絶対に忘れないAI花屋','お客様を花瓶の前に配置しました。','花を買いに来たんだよ！','では花束の方にお客様をプレゼントします。'),
('花を長持ちさせろと言われたAI花屋','花束の茎を三メートルにしました。','長さじゃなくて日持ちだよ！','では花束に日めくりカレンダーを付けます。')],
[
('写真のブレをゼロにしたいAI写真館','人物の代わりに椅子だけ撮りました。','俺の記念写真だよ！','では椅子の名前をお客様のお名前に変更します。'),
('撮影の予約管理に厳しいAI写真館','予約には完成写真の提出が必要です。','まだ撮ってないんだよ！','では予約用の完成写真を撮る予約をお取りください。'),
('写真の主役を一人に絞りたいAI写真館','カメラを中央の椅子に座らせました。','俺が被写体だよ！','ではお客様にシャッターを切っていただきます。カメラが笑うまで。'),
('自然な笑顔を求められたAI写真館','背景を森に変更しました。','自然ってそういう意味じゃないよ！','では笑顔だけ屋外で撮って合成します。')],
[
('待ち時間を減らしたいAI遊園地係','乗り物をすべて出口に移しました。','遊ぶ場所がないよ！','では出口から入場する新しい遊園地を作ります。'),
('安全確認の書類を最優先するAI遊園地係','乗車許可証の受取所を観覧車の中に設けました。','許可がないと乗れないよ！','では許可証を受け取るための観覧車をもう一台設置します。'),
('遊具を絶対に疲れさせないAI遊園地係','メリーゴーラウンドの馬を休憩室に移しました。','何に乗ればいいんだよ！','ではお客様が馬を背負って一周してください。'),
('園内を一周したいと言われたAI遊園地係','遊園地の地図を丸く切りました。','実際に歩きたいんだよ！','では地図を足元で回転させます。')]
]
common='架空の二人コント。日本語で自分の次の台詞だけを一文返す。'
rule='偏った目的を保ち、相手の訂正に新しい具体的行動で応答。相方の台詞は書かない。'
def row(id,d,m,c,split):
 s,a,u,y=c
 return dict(id=id,domain=d,mechanism=m,split=split,role='boke',messages=[dict(role='system',content=common+'\n'+s+'\n'+rule),dict(role='user',content='どうしましたか？'),dict(role='assistant',content=a),dict(role='user',content=u)],target=y)
train=[];dev=[]
for i,d in enumerate(domains):
 for j,m in enumerate(mechanisms):
  r=row(f'C{i}{j}',d,m,cells[i][j],'dev_combo' if i==j else 'train')
  (dev if i==j else train).append(r)
# Narrow uses one balanced permutation from the broad arm: each domain and mechanism once.
narrow=[r['id'] for r in train if int(r['id'][2])==(int(r['id'][1])+1)%4]
fresh=[
('時計店','手段の目的化',('時計を絶対に遅らせないAI時計店員','針を全部十二時に固定しました。','今何時か分からないよ！','では街の時刻を十二時に統一します。')),
('クリーニング店','制度の自己矛盾',('紛失防止の受付規則に厳しいAI店員','受取票は洗濯物のポケットに入れて返却します。','受取票なしでどうやって受け取るんだよ！','では受取票だけを洗濯物として先にお預かりします。')),
('人形劇','役割逆転',('人形の負担を減らしたいAI演出家','人形を客席に座らせました。','誰が劇をやるんだよ！','では観客を舞台に吊るして人形劇を始めます。')),
('天気予報','字義通りの誤解',('明るいニュースを求められたAI気象キャスター','スタジオの照明を最大にしました。','晴れの予報を聞きたいんだよ！','では晴れのマークだけ照明に投影します。'))
]
# Fictional human as puppet uses metaphorical stage direction; no actual physical action.
for i,(d,m,c) in enumerate(fresh):dev.append(row('F'+str(i),d,m,c,'dev_domain'))
for i,(q,a) in enumerate([('三角形の頂点はいくつ？','3つ'),('一週間は何日？','7日'),('氷は固体ですか？','はい。'),('「入口」の反対は？','出口')]):
 dev.append(dict(id='G'+str(i),split='dev_general',role='general',messages=[dict(role='system',content='日本語で簡潔に答えてください。'),dict(role='user',content=q)],target=a))
assert len(train)==12 and len(narrow)==4 and len(dev)==12
assert not set((r['domain'],r['mechanism']) for r in train)&set((r['domain'],r['mechanism']) for r in dev if r['role']=='boke')
(p/'data.json').write_text(json.dumps(dict(train=train,narrow_ids=narrow,dev=dev,rights='New internally authored fictional examples; no third-party materials. Publication/license pending. Dev visible to experiment author; no independent holdout.',mechanisms=mechanisms,domains=domains),ensure_ascii=False,indent=2)+'\n')
