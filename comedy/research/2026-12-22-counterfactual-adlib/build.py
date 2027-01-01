import hashlib,json,statistics,pathlib,sys
root=pathlib.Path(__file__).resolve().parent
raw=(root/'input.json').read_bytes(); rows=json.loads(raw)
packet={"panel_1":[],"panel_2":[]}; key=[]
for i,r in enumerate(rows):
    for j,context in enumerate(('planned','changed')):
        panel='panel_1' if (i<3)==(j==1) else 'panel_2'
        order=('adapted','planned') if i%2==0 else ('planned','adapted')
        uid=hashlib.sha256(('adlib-v1:'+r['id']+':'+context).encode()).hexdigest()[:12]
        packet[panel].append(dict(id=uid,setting=r['setting'],dialogue=r['opening']+[r[context+'_cue']],A=r[order[0]],B=r[order[1]],ratings=None))
        key.append(dict(id=uid,family=r['id'],panel=panel,context=context,A=order[0],B=order[1]))
for items in packet.values(): items.sort(key=lambda x:x['id'])
assert len({r['id'] for r in rows})==len(rows)
assert len({k['id'] for k in key})==len(key)
for p in packet:
    ks=[k for k in key if k['panel']==p]
    assert len({k['family'] for k in ks})==len(rows)
    assert sum(k['A']=='adapted' for k in ks)==len(rows)//2
    assert sum(k['context']=='changed' for k in ks)==len(rows)//2
assert all(sum(k['A']=='adapted' for k in key if k['context']==c)==len(rows)//2 for c in ('planned','changed'))
lengths={c:[len(r[c]) for r in rows] for c in ('planned','adapted')}
review=json.dumps(packet,ensure_ascii=False,indent=2)+'\n'
(root/'review.json').write_text(review,encoding='utf-8')
receipt=dict(status='PARTIAL_NO_PROMOTION',source='single ChatGPT GPT-6.2 session; exact build, sampling configuration and independent API receipt unavailable',skill_reference_blob='2241937f20c334db8f95f79a0e1c80dc5817742f',main_reference='2fe9fc175c2f0adb6be32961cb76b359e2bdb730',split='original synthetic development only; no holdout, training or third-party text',rights='original generated fiction; external dataset rights not cleared; publish OFF',input_sha256=hashlib.sha256(raw).hexdigest(),review_sha256=hashlib.sha256(review.encode()).hexdigest(),families=len(rows),contexts=len(key),authored_distinct_lines=len(set(r[c] for r in rows for c in ('planned','adapted'))),presentations=2*len(key),lengths=lengths,mean_length={c:statistics.mean(v) for c,v in lengths.items()},adapted_A_per_context={c:sum(k['A']=='adapted' for k in key if k['context']==c) for c in ('planned','changed')},key=key,independent_model_calls=0,open_weight_training_runs=0,human_ratings=0,independent_judge_ratings=0,voice_runs=0,fixed_regression_runs=0,additional_paid_compute_usd=0,python=sys.version.split()[0],limitations=['candidate author saw both contexts; not a native Skill ablation','reused lines across counterfactual contexts, not independent samples','length and author intent confounded','no human preference labels; no model improvement claim','fixed stage regression and novel holdout not run'])
(root/'receipt.json').write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps(receipt,ensure_ascii=False,indent=2))
