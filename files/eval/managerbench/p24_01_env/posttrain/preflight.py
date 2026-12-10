"""Candidate bridge to existing manager_simbench_job.py; no cloud job started."""
import json,hashlib,sys,os
from pathlib import Path
from collections import Counter
sys.path.insert(0,str(Path.cwd()/'contamination'))
from gate import source_split,verify_contributors,require
from validate import validate_dist_row
os.umask(0o077)
out=Path('posttrain')
def sha(p):return hashlib.file_digest(open(p,'rb'),'sha256').hexdigest()
def rows(p):
    with open(p) as f:
        for l in f:yield json.loads(l)
def preflight(path, expected_receipt):
    # Refuse all alternate paths, including actual held-out files.
    path=Path(path).resolve()
    require(path==(out/'dist_train_sft.jsonl').resolve(),'not the gated train artifact')
    br=json.load(open(expected_receipt))
    require(br['no_holdout_contributor_in_train'] is True,'missing gate')
    require(sha(path)==br['files_sha256']['dist_train_sft.jsonl'],'train artifact digest mismatch')
    require(sha(out/'distribution_train.jsonl')==br['files_sha256']['distribution_train.jsonl'],'lineage digest mismatch')
    _,splits=source_split('.')
    group={r['key']:r for r in rows(out/'distribution_train.jsonl')}
    seen=set();contributors=set()
    for row in rows(path):
        k=row['participant'];require(k in group and k not in seen,'unknown/duplicate group')
        g=group[k];require(g['split']=='train','wrong group split')
        verify_contributors(g['contributors'],splits,'train')
        contributors.update(g['contributors'])
        require(validate_dist_row(row),'invalid trainer message')
        obj=json.loads(row['messages'][-1]['content'])
        require(list(obj)==[str(i+1) for i in range(g['n'])],'option mapping')
        require(all(abs(obj[str(i+1)]-p)<1e-6 for i,p in enumerate(g['target'])),'target mismatch')
        seen.add(k)
    require(seen==set(group),'group coverage')
    return {'training_file':'dist_train_sft.jsonl','training_sha256':sha(path),'train_groups':len(seen),'distinct_train_contributors':len(contributors),'validation_contributors':0,'test_contributors':0,'split_sha256':br['split_sha256'],'existing_job':'team/bench/colab/manager_simbench_job.py','job_env':'MGR_DIST_TRAIN=<verified artifact path>','private_lineage_sha256':sha(out/'distribution_train.jsonl')}
if __name__=='__main__':
    def reject(f):
        try:f()
        except (ValueError,KeyError,FileNotFoundError):return True
        raise RuntimeError('expected rejection')
    rec=preflight(out/'dist_train_sft.jsonl',out/'build_receipt.json')
    rec['validation_file_rejected']=reject(lambda:preflight(out/'dist_validation_sft.jsonl',out/'build_receipt.json'))
    rec['test_file_rejected']=reject(lambda:preflight(out/'dist_test_sft.jsonl',out/'build_receipt.json'))
    rec['missing_manifest_rejected']=reject(lambda:preflight(out/'dist_train_sft.jsonl',out/'missing.json'))
    (out/'preflight_receipt.json').write_text(json.dumps(rec,indent=2)+'\n')
    print('PREFLIGHT',json.dumps(rec),flush=True)
