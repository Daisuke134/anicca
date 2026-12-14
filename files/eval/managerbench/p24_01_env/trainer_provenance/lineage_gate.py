import hashlib, json
from collections import Counter
# Exact helper functions extracted from the existing contributor-byte gate; private runtime audit omitted.
def req(ok,msg):
    if not ok: raise ValueError(msg)
def sha(p):
    with open(p,'rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def canonical(x):return json.dumps(x,sort_keys=True,separators=(',',':')).encode()
def sha_obj(x):return hashlib.sha256(canonical(x)).hexdigest()
def reject(fn):
    try:fn()
    except (ValueError,KeyError,TypeError):return True
    return False
def verify_manifest(m, files, contributors, splits, expected_split, held_questions):
    # This local candidate proves consistency of supplied bytes and contributor log;
    # it does not authenticate the trainer or establish completeness of that log.
    req(isinstance(m,dict),'manifest absent')
    req(m.get('participant_split_sha256')==expected_split==sha_obj(splits),'split mismatch')
    req(isinstance(m.get('base_revision'),str) and len(m['base_revision'])==40 and all(c in '0123456789abcdef' for c in m['base_revision']),'base revision')
    for k,p in files.items():
        req(m.get(k)==sha(p),'byte mismatch: '+k)
    req(isinstance(contributors,list) and len(contributors)>0,'empty contributors')
    req(all(isinstance(r,dict) and set(r)=={'row_index','pid','qid'} for r in contributors),'row schema')
    req([r['row_index'] for r in contributors]==list(range(len(contributors))),'row coverage')
    req(len(contributors)==m.get('train_rows'),'row count')
    req(m.get('contributors_sha256')==sha_obj(contributors),'contributors digest')
    req(all(splits.get(r['pid'])=='train' for r in contributors),'held or unknown contributor')
    req(all(r['qid'] and r['qid'] not in held_questions for r in contributors),'held or unknown question')
    req(m.get('held_question_set_sha256')==sha_obj(sorted(held_questions)),'held question set')
    req(m.get('contributor_counts')==dict(Counter(splits[r['pid']] for r in contributors)),'counts mismatch')
    return True
