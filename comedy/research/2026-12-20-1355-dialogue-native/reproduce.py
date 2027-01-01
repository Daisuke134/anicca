"""Restore pinned public inputs; tasks.json is frozen, not regenerated."""
from pathlib import Path
import hashlib,json,subprocess
p=Path(__file__).resolve().parent
base=(p/'main.sha').read_text().strip()
for name,meta in json.loads((p/'sources.json').read_text()).items():
    b=subprocess.check_output(['gh','api','repos/Daisuke134/anicca/contents/'+name+'?ref='+base,'-H','Accept: application/vnd.github.raw+json'])
    if hashlib.sha256(b).hexdigest()!=meta['sha256']:
        raise RuntimeError('source digest mismatch '+name)
    f=p/name;f.parent.mkdir(parents=True,exist_ok=True);f.write_bytes(b)
print('Pinned input digests verified. Run python3.14 run.py 15b /path/to/verified.gguf; then python3.14 score.py')
