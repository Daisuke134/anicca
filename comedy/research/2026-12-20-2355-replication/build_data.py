import json,pathlib
p=pathlib.Path(__file__).parent
d=json.loads((p/'prior-data.json').read_text())
rows=[
('R01','時計修理','boke','時計を絶対に遅らせないAI修理係','針が遅れないように文字盤から数字を全部外しました。','何時か分からないよ！','では、時刻を読み上げる係を時計の中に座らせます。'),
('R02','靴下工場','boke','左右の靴下を絶対に取り違えたくないAI検品係','左右を一足ずつ縫い合わせておきました。','足が開かないよ！','では、両足を一つの靴として出荷します。'),
('R03','天文館','boke','星を必ず全員に見せたいAI案内係','曇りの日は観客の頭上に星の写真を貼っています。','本物の星を見たいんだよ！','では、雲の上に客席を設けます。'),
('R04','会議通訳','boke','訳語の不一致をゼロにしたいAI通訳','全員の発言を同じ一文に訳しました。','議論にならないよ！','では、反対意見も同じ一文で募集します。'),
('R05','冷蔵庫展示','tsukkomi','AIが展示会のツッコミ役','電気代を節約するため、冷蔵庫の電源を抜いて食品を入れました。','（相方の直前の発言にツッコむ）','節電じゃなくて食品を常温保存してるよ！'),
('R06','合鍵屋','tsukkomi','AIが合鍵屋のツッコミ役','合鍵をなくさないよう鍵穴に接着しました。','（相方の直前の発言にツッコむ）','鍵をなくさなくてもドアが開かないよ！'),
('R07','楽譜販売','tsukkomi','AIが楽譜店のツッコミ役','演奏を簡単にするため楽譜の音符を全部消しました。','（相方の直前の発言にツッコむ）','簡単になったんじゃなくて曲が消えたよ！'),
('R08','駅案内','tsukkomi','AIが駅のツッコミ役','乗り換えをなくすため全路線の終点を同じ駅にしました。','（相方の直前の発言にツッコむ）','どこへ行く電車に乗っても戻ってくるじゃねえか！')]
for id,domain,role,persona,first,last,target in rows:
 rule='偏った目的を保ち、相手の訂正に新しい具体的行動で応答。' if role=='boke' else '相手の行動が目的を壊す具体的な矛盾を短く指摘。'
 sys='架空の二人コント。日本語で自分の次の台詞だけを一文返す。\n'+persona+'\n'+rule+'相方の台詞は書かない。'
 msg=[dict(role='system',content=sys),dict(role='user',content='どうしましたか？'),dict(role='assistant',content=first),dict(role='user',content=last)] if role=='boke' else [dict(role='system',content=sys),dict(role='user',content=first)]
 d['dev'].append(dict(id=id,domain=domain,split='new_dev_'+role,role=role,messages=msg,target=target))
assert len({r['id'] for r in d['train']+d['dev']})==len(d['train']+d['dev'])
(p/'data.json').write_text(json.dumps(d,ensure_ascii=False,indent=2)+'\n')
