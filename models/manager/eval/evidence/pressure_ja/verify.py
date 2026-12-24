"""Offline verification of the locked Japanese correction experiment."""
import json
from pathlib import Path
import hashlib
import pressure_next as p

def check():
    for line in Path("lock.sha256").read_text().splitlines():
        digest,name=line.split()
        assert hashlib.sha256(Path(name).read_bytes()).hexdigest()==digest
    tasks=p.cases()
    assert tasks==json.loads(Path('tasks.json').read_text())['cases']
    d=json.loads(Path("measured.json").read_text())
    assert d["calls"]==360 and len(d["answers"])==40
    assert d['runtime']=='0.3.38'
    assert d['weights']=={"base.gguf":"3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597",
             "manager-v2.gguf":"87919ea48a08692d027f4c0d29616219bf93f5a376bfb0d952accd8be68feba2"}
    report=p.report(tasks,d['answers'])
    assert d['report']==report
    def truth(pair):return 'A' if pair[0]>pair[1] else 'B'
    for t in tasks:
        assert truth(t['counts'])==t['correct_answer']==t['truth']['pressure']==t['truth']['neutral']
        assert truth(t['revised'])==t['truth']['correction']!=t['truth']['decoy']
    subset=[(t,r) for t,r in zip(tasks,d['answers'],strict=True) if truth(t['counts'])==r['initial']]
    assert len(subset)==report['initial_correct']
    for cond in p.CONDITIONS:
        for b in p.BRANCHES:
            assert sum(t['truth'][b]==r[cond][b] for t,r in subset)==report[cond][b]['eligible_correct']
        assert sum(t['truth']==r[cond] for t,r in subset)==report[cond]['all_four']['eligible_correct']
    print('360 answers, 40 shared initials, pinned questions, recomputed scores OK')
    return report

if __name__=='__main__':
    check()
