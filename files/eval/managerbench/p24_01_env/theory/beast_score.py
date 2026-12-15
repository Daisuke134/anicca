"""Supplemental post-primary score: author BEAST R on the fixed external stimuli."""
import json,math,hashlib
from pathlib import Path
def fh(p):
 with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
b=json.load(open('beast_predictions.json'));a=json.load(open('eval_receipt.json'))
pred={r['p']:r['beast'] for r in b['predictions']}
assert set(pred)=={r['win_probability'] for r in a['curves']}
def ce(p,q):
 p=max(1e-12,min(1-1e-12,p))
 return -q*math.log(p)-(1-q)*math.log1p(-p)
rs=a['curves'];n=sum(r['n'] for r in rs)
loss=[ce(pred[r['win_probability']],r['observed_risky_rate']) for r in rs]
b['scores']={'macro_ce':sum(loss)/len(rs),'micro_nll':sum(l*r['n'] for l,r in zip(loss,rs))/n,'macro_tv':sum(abs(pred[r['win_probability']]-r['observed_risky_rate']) for r in rs)/len(rs),'micro_accuracy':sum(r['n']*(r['observed_risky_rate'] if pred[r['win_probability']]>.5 else 1-r['observed_risky_rate']) for r in rs)/n}
b['run_script_sha256']=fh('wasm/run.mjs');b['npm_lock_sha256']=fh('wasm/package-lock.json')
b['primary_receipt_sha256']=fh('eval_receipt.json');b['status']='Supplemental post-primary, no refitting; exact author core functions, CRLF normalized; R WASM not host-native R; static single-trial/no feedback; 6000 simulations each; no full BEAST-GB; probability clipping only for NLL.'
b['initial_failure']='R parse invalid CRLF token; corrected line endings only.'
Path('beast_receipt.json').write_text(json.dumps(b,indent=2)+'\n');print(json.dumps(b,indent=2))
