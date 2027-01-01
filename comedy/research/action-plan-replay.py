"""Internal replay of action-plan vs draft-revision pilot. No input data bundled.
Usage: python3 replay.py freeze.json jobs.json replay-output.jsonl
Requires local Ollama and matching installed digest. No downloads or external APIs.
"""
import argparse,hashlib,json,pathlib,time,urllib.request

def sha(b):
    return hashlib.sha256(b).hexdigest()
def api(path,body=None):
    req=urllib.request.Request('http://127.0.0.1:11434/api/'+path,
        data=None if body is None else json.dumps(body).encode(),
        headers={'Content-Type':'application/json'})
    with urllib.request.urlopen(req,timeout=90) as r:
        return json.load(r)
def requests_for(job,prompts,first=None):
    messages=job['messages']
    if job['track']=='fixed':
        return messages
    if first is None:
        return ([{'role':'system','content':prompts['plan']}]+messages[1:]
                if job['arm']=='plan' else messages)
    instruction=prompts['realize' if job['arm']=='plan' else 'revise']
    return [{'role':'system','content':prompts['old']+'\n'+instruction+
             '\n内部候補（上演済みの事実ではない）：'+first}]+messages[1:]
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('freeze',type=pathlib.Path);p.add_argument('jobs',type=pathlib.Path)
    p.add_argument('output',type=pathlib.Path);p.add_argument('--verify-only',action='store_true')
    a=p.parse_args()
    f=json.loads(a.freeze.read_text()); jobs=json.loads(a.jobs.read_text())
    if sha(a.jobs.read_bytes())!=f['jobs_sha']:raise ValueError('jobs hash mismatch')
    for k,v in f['prompts'].items():
        if sha(v.encode())!=f['skill_sha'][k]:raise ValueError('prompt hash mismatch: '+k)
    for j in jobs:
        if j['arm'] not in ('draft','plan') or j['track'] not in ('dev','fixed'):
            raise ValueError('invalid arm or track')
        if j['track']=='fixed' and sha(j['messages'][0]['content'].encode())!=f['skill_sha']['full']:
            raise ValueError('fixed Skill hash mismatch')
        if j['track']=='dev' and j['messages'][0]['content']!=f['prompts']['old']:
            raise ValueError('dev Skill mismatch')
    if a.verify_only:
        print('Verified manifest:',len(jobs),'jobs');return
    tags={m['name']:m['digest'] for m in api('tags')['models']}
    if tags.get(f['model'])!=f['digest']:raise ValueError('model digest mismatch')
    if api('version')!=f['runtime']:raise ValueError('runtime mismatch')
    def call(msg):
        st=time.monotonic()
        r=api('chat',dict(model=f['model'],messages=msg,options=f['settings'],stream=False))
        return dict(output=r['message']['content'],seconds=time.monotonic()-st,
                    prompt_tokens=r.get('prompt_eval_count'),output_tokens=r.get('eval_count'),
                    done_reason=r.get('done_reason'))
    with a.output.open('x') as out:
        for j in jobs:
            calls=[]
            if j['track']=='dev':
                calls.append(call(requests_for(j,f['prompts'])))
                finalmsg=requests_for(j,f['prompts'],calls[0]['output'])
            else:finalmsg=requests_for(j,f['prompts'])
            calls.append(call(finalmsg))
            row=dict(j,output=calls[-1]['output'],calls=calls,final_messages=finalmsg,digest=f['digest'])
            out.write(json.dumps(row,ensure_ascii=False)+'\n');out.flush()
if __name__=='__main__':main()
