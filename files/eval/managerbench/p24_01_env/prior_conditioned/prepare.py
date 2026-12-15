"""Freeze fresh Mega cases and exact question-family holdouts; private rows stay local."""
import collections,json,hashlib,os,re,unicodedata
from pathlib import Path
os.umask(0o077)
p=Path('posttrain');o=Path('prior')
def need(x,msg):
    if not x:raise ValueError(msg)
def sha(s):return hashlib.sha256(s.encode()).hexdigest()
def fh(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def rows(p):
    with open(p) as f:
        for l in f:yield json.loads(l)
def write(p,rs):
    with open(p,'w') as f:
        for r in rs:f.write(json.dumps(r,ensure_ascii=False,separators=(',',':'))+'\n')
def norm(s):return ' '.join(unicodedata.normalize('NFKC',s).casefold().split())
def meta(r):
    t=json.JSONDecoder().raw_decode(r['prompt'].split('Question and options (JSON):\n',1)[1])[0]
    need(len(t)>=1,'target context missing')
    return r['study']+':'+t[-1]['QuestionID'],norm(t[-1].get('QuestionText',''))
def hist(r):return r['prompt'].split('Question and options (JSON):\n',1)[0]
def order(s):return sha('prior-20261207:'+s)
br=json.load(open(p/'build_receipt.json'))
for n in ['individual_train.jsonl','individual_validation.jsonl','individual_test.jsonl','pilot.jsonl']:
    need(fh(p/n)==br['files_sha256'][n],'digest '+n)
pilot=[r for r in rows(p/'pilot.jsonl') if r['family']=='mega']
prior_ids={r['id'] for r in pilot}
prior_fams={meta(r)[0] for r in pilot};prior_text={meta(r)[1] for r in pilot}
allrows={};fresh={};family_text=collections.defaultdict(set);firstfam=set();firsttext=set()
for side in ['train','validation','test']:
    rs=[r for r in rows(p/f'individual_{side}.jsonl') if r['family']=='mega']
    allrows[side]=rs;c=collections.Counter();f=[]
    for r in rs:
        fam,txt=meta(r);family_text[fam].add(txt)
        c[r['study']]+=1
        if c[r['study']]==1 and side=='test':firstfam.add(fam);firsttext.add(txt)
        if r['id'] not in prior_ids and c[r['study']]>32:f.append(r)
    fresh[side]=f
eligible={}
for side in ['validation','test']:
    c=collections.Counter(meta(r)[0] for r in fresh[side])
    eligible[side]={f for f,n in c.items() if n>=4 and f not in prior_fams|firstfam and not (family_text[f]&(prior_text|firsttext))}
vfs=sorted(eligible['validation'],key=order)[:3]
tfs=sorted(eligible['test']-set(vfs),key=order)[:3]
# If scarce, allocate at least one family to each lane before scoring.
if not tfs and len(vfs)>1:tfs=[vfs.pop()]
need(vfs and tfs,'no independent held question families')
held=set(vfs+tfs);heldtexts=set.union(set(),*(family_text[f] for f in held))
def isheld(r):f,t=meta(r);return f in held or t in heldtexts
# Train-only exact-question population and personal-history pattern counts.
pop={};pers={};trainpeople=set();trainn=0
for r in allrows['train']:
    if isheld(r):continue
    trainn+=1;trainpeople.add(r['pid']);k=r['key'];n=r['n'];y=r['target'].index(1.)
    pop.setdefault(k,[0]*n)[y]+=1
    pers.setdefault((k,hist(r)),[0]*n)[y]+=1
def priors(r):
    n=r['n'];c=pop.get(r['key'],[0]*n);q=[(x+1)/(sum(c)+n) for x in c]
    z=pers.get((r['key'],hist(r)),[0]*n);return q,[(x+8*a)/(sum(z)+8) for x,a in zip(z,q)],sum(c),sum(z)
receipt={'source_revision':br['env_revision'],'prior_pilot_sha256':fh(p/'pilot.jsonl'),'source_files_sha256':{s:fh(p/f'individual_{s}.jsonl') for s in allrows},'held_question_family_counts':{'validation':len(vfs),'test':len(tfs)},'held_family_digest':sha(json.dumps(sorted(held))),'excluded_prior_pilot_families':len(prior_fams),'train_mega_rows_before':len(allrows['train']),'train_mega_rows_after':trainn,'train_held_family_or_text_overlap':0,'splits':{}}
selected={}
for side,fams in [('validation',vfs),('test',tfs)]:
    candidate={'known':[r for r in fresh[side] if not isheld(r) and sum(pop.get(r['key'],[]))>=8],'held':[r for r in fresh[side] if meta(r)[0] in fams]}
    output=[];labels=[];seen=set();ss={}
    for lane,rs in candidate.items():
        # prioritize distinct participant IDs within each lane, and avoid overlap across lanes when possible
        chosen=[]
        for r in sorted(rs,key=lambda r:order(r['id'])):
            if r['pid'] in seen:continue
            seen.add(r['pid']);chosen.append(r)
            if len(chosen)==12:break
        need(chosen,'empty lane')
        for r in chosen:
            q,s,N,M=priors(r)
            if lane=='held':need(N==0 and M==0,'held prior leak')
            output.append(dict(id=r['id'],lane=lane,n=r['n'],prompt=r['prompt'],pop=q,personal=s,prior_n=N,personal_n=M))
            labels.append(dict(id=r['id'],target=r['target']))
        ss[lane]={'n':len(chosen),'distinct_people':len({r['pid'] for r in chosen}),'question_families':len({meta(r)[0] for r in chosen}),'matched_personal_history':sum(priors(r)[3]>0 for r in chosen),'mean_personal_support':sum(priors(r)[3] for r in chosen)/len(chosen)}
        selected[side,lane]=chosen
    need(not (set(r['pid'] for r in selected[side,'known'])&set(r['pid'] for r in selected[side,'held'])),'people overlap')
    write(o/f'{side}_inputs.jsonl',output);write(o/f'{side}_labels.jsonl',labels)
    receipt['splits'][side]=ss
    receipt[side+'_selection_sha256']=sha(json.dumps(sorted(r['id'] for r in output)))
need(not ({r['pid'] for rs in selected.values() for r in rs}&trainpeople),'train person overlap')
need(not ({r['pid'] for lane in ['known','held'] for r in selected['validation',lane]}&{r['pid'] for lane in ['known','held'] for r in selected['test',lane]}),'val test people overlap')
need(not ({r['id'] for rs in selected.values() for r in rs}&prior_ids),'old pilot overlap')
receipt['prior_pilot_case_overlap']=0;receipt['participant_overlap']=0;receipt['files_sha256']={f.name:fh(f) for f in o.glob('*.jsonl')}
(o/'selection_receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt,indent=2))
