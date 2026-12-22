"""Build a length-matched development review, not a humor score."""
import hashlib
import json
import sys
from collections import Counter
from pathlib import Path

MATCHED = {
    'queue': 'お一人で列の先頭と最後尾を兼任中です。',
    'backup': '音声の冒頭で「重要」と叫べば、そこだけ保存します。',
    'fitness': 'ビルを新しい登山コースに登録いたしました。',
    'exam': '白紙の全問、書き込みなし。全て規則通りの答案です。',
    'luggage': '空気を一個としてお預かりし、到着後に同じ空気をお返しします。',
    'speech': '無音を一語と認定しました。静かなスピーチ部門で満点です。',
}
TRACKS = [('planned','planned'), ('changed','planned'), ('changed','adapted')]
EXPECTED = 'ea87c13616f0ae7a94ce83abeb48a6dbf2699b2380aa522a65940377cba44e43'

def build(raw):
    sha = hashlib.sha256(raw).hexdigest()
    if sha != EXPECTED:
        raise ValueError('source hash mismatch')
    rows = json.loads(raw)
    if [r['id'] for r in rows] != list(MATCHED):
        raise ValueError('source order mismatch')
    lengths = []
    for r in rows:
        m = MATCHED[r['id']]
        n = [len(r['planned']),len(r['adapted']),len(m)]
        if n[0] != n[2]:
            raise ValueError('length mismatch')
        lengths.append(dict(id=r['id'],planned=n[0],adapted=n[1],matched=n[2]))
    panels, key = {}, []
    for p in range(6):
        panel = 'panel_'+str(p+1)
        items = []
        for i,r in enumerate(rows):
            t = (i+p%3)%3
            context, rival = TRACKS[t]
            matched_first = (i//3+p//3)%2 == 0
            m, b = MATCHED[r['id']],r[rival]
            uid = hashlib.sha256(f'length-v1:{p}:{i}'.encode()).hexdigest()[:16]
            items.append(dict(id=uid,setting=r['setting'],belief=r['belief'],opening=r['opening'],cue=r[context+'_cue'],A=m if matched_first else b,B=b if matched_first else m))
            key.append(dict(id=uid,panel=panel,family=r['id'],track=t,matched_position='A' if matched_first else 'B'))
        panels[panel] = items
    for p in panels:
        k = [x for x in key if x['panel']==p]
        if Counter(x['track'] for x in k) != {0:2,1:2,2:2} or Counter(x['matched_position'] for x in k) != {'A':3,'B':3}:
            raise ValueError('panel imbalance')
        if len({x['family'] for x in k})!=6 or len({(x['track'],x['matched_position']) for x in k})!=6:
            raise ValueError('family/track imbalance')
    counts = Counter((x['family'],x['track'],x['matched_position']) for x in key)
    if len(counts)!=36 or set(counts.values())!={1}:
        raise ValueError('mirroring failed')
    means = {a:sum(x[a] for x in lengths)/len(lengths) for a in ('planned','adapted','matched')}
    receipt = dict(status='PARTIAL_NO_PROMOTION',input_sha256=sha,split='reused development only',source='single ChatGPT author; no independent model call',skill_reference_blob='2241937f20c334db8f95f79a0e1c80dc5817742f',main_reference='2fe9fc175c2f0adb6be32961cb76b359e2bdb730',new_lines=len(MATCHED),lengths=lengths,mean_length=means,matched_pairs=6,shorter_than_adapted=sum(x['matched']<x['adapted'] for x in lengths),unique_comparisons=18,panels=len(panels),pair_presentations=len(key),answer_presentations=2*len(key),human_ratings=0,independent_judge_ratings=0,open_weight_inferences=0,training_runs=0,key=key)
    return panels,receipt

if __name__=='__main__':
    source,out=Path(sys.argv[1]),Path(sys.argv[2]); out.mkdir(parents=True,exist_ok=True)
    panels,receipt=build(source.read_bytes())
    for name,data in [('review.json',panels),('receipt.json',receipt)]:
        (out/name).write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({k:v for k,v in receipt.items() if k!='key'},ensure_ascii=False))
