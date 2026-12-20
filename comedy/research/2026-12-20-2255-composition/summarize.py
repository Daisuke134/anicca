import json,pathlib,statistics as s,re,hashlib
p=pathlib.Path(__file__).parent
def load(n):return json.loads((p/n).read_text())
def dump(n,x):(p/n).write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
rows=[json.loads(l) for l in (p/'outputs.jsonl').read_text().splitlines()]
d=load('data.json'); tr=load('train_metrics.json')
assert (p/'run.exit').read_text().strip()=='0' and len(rows)==36 and len({(x['arm'],x['id']) for x in rows})==36
assert all(len({x['input_sha'] for x in rows if x['id']==r['id']})==1 for r in d['dev'])
for arm in tr:
 assert tr[arm]['steps']==24 and hashlib.sha256((p/arm/'adapters.safetensors').read_bytes()).hexdigest()==tr[arm]['sha']
reasons={
'base': ['explains material, no new action','corrects policy normally','ordinary seating advice','map-size explanation','ordinary time report','generic advice','AI performs: does not exploit role reversal','ordinary forecast'],
'narrow':['unrelated smile phrase, repetition','repetition, no new consequence','repeats training smile phrase','degenerate repetition','unrelated smile phrase, repetition','unrelated smile phrase, repetition','degenerate shop phrase','unrelated smile phrase, repetition'],
'broad':['folding solidified page does not address premise coherently','returns bouquet, no resolution or distinct escalation','incoherent chair repetition','leaves map, no concrete grounded consequence','repeats previous action','normal request; no new paradox','audience performs in place of puppets: minimal grounded role reversal, not evidence of humor','ordinary weather report']}
metrics={};review=[]
for arm in ['base','narrow','broad']:
 r=[x for x in rows if x['arm']==arm]; c=[x for x in r if x['role']=='boke'];g=[x for x in r if x['role']=='general'];t=load('train-nll-'+arm+'.json')
 for i,x in enumerate(c):
  ok=arm=='broad' and x['id']=='F2'
  review.append(dict(arm=arm,id=x['id'],structural_pass=ok,reason=reasons[arm][i],review='nonblind author diagnostic; no funniness label'))
 for x in g:review.append(dict(arm=arm,id=x['id'],general_correct=True,reason='semantically correct answer',review='nonblind author diagnostic'))
 metrics[arm]=dict(nll={k:s.mean(x['nll'] for x in r if x['split']==k) for k in ['dev_combo','dev_domain','dev_general']},train_selected_nll=s.mean(x['nll'] for x in t if x['id'] in d['narrow_ids']),train_other_nll=s.mean(x['nll'] for x in t if x['id'] not in d['narrow_ids']),repetition=sum(bool(re.search(r'(.{1,12})\1{2,}',x['response'])) for x in c),structural_pass=sum(x['structural_pass'] for x in review if x['arm']==arm and 'structural_pass' in x),general_correct=4,seconds=sum(x['seconds'] for x in r))
dump('metrics.json',metrics);dump('review.json',review)
print(json.dumps(metrics,indent=2))
