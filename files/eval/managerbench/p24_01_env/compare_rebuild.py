"""Compare released and regenerated Parquet logically without exporting participant data."""
import hashlib,json
from pathlib import Path
import pyarrow.parquet as pq
def require(v,msg):
    if not v: raise ValueError(msg)
def digest(p):
    h=hashlib.sha256()
    for b in pq.ParquetFile(p).iter_batches(batch_size=64):
        for row in b.to_pylist():
            h.update(json.dumps(row,sort_keys=True,ensure_ascii=False,separators=(',',':'),allow_nan=False).encode())
            h.update(b'\n')
    return h.hexdigest()
a=json.load(open('manifest.json'));b=json.load(open('rebuilt/manifest.json'))
x={r['path']:r for r in a['files']};y={r['path']:r for r in b['files']}
require(set(x)==set(y),'file sets')
require({r['path']:r['sha256'] for r in a['inputs']}=={r['path']:r['sha256'] for r in b['inputs']},'source input hashes')
equal=[];different=[]
for k in sorted(x):
    require(x[k]['rows']==y[k]['rows'],'rows')
    (equal if digest(k)==digest(Path('rebuilt')/k) else different).append(k)
    if (len(equal)+len(different))%20==0: print('PROGRESS',len(equal),len(different),flush=True)
r={'source_inputs':len(a['inputs']),'source_bytes':sum(r['bytes'] for r in a['inputs']),'source_hashes_equal':True,'files':len(x),'row_counts_equal':len(x),'byte_hash_equal':sum(x[k]['sha256']==y[k]['sha256'] for k in x),'logical_ordered_row_hash_equal':len(equal),'logical_differences':different}
Path('rebuild_receipt.json').write_text(json.dumps(r,indent=2)+'\n')
print(json.dumps(r),flush=True)
