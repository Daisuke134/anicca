import json,pathlib,math
p=pathlib.Path(__file__).parent
r=json.loads((p/'receipt.json').read_text())
def check(b):
 if not b:raise ValueError('audit')
check(r['people']==324 and r['generated_trials']==324*70*16*4)
check(abs(sum(r['actual']['freq'])-1)<1e-12)
for k,v in r['results'].items():
 check(abs(v['timeout_mean'][0]-sum(a*b for a,b in zip(v['horizon'],[10,20,40])))<1e-10)
 check(v['timeout_w1'][0]+1e-10>=abs(v['timeout_mean'][0]-r['actual']['timeout_mean']))
 check(v['reward_w1'][0]+1e-10>=abs(v['reward_mean'][0]-r['actual']['reward_mean']))
 check(all(0<=v[t][0]<=1 for t in ['freq_tv','transition_tv','run_tv']))
check(max(r['native_replay_max_error'])<2e-6 and r['deterministic'])
print('Aggregate invariants PASS: counts, simplex, horizon reconciliation, W1 lower bounds, TV range, replay, deterministic')
