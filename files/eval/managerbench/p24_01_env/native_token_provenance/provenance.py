"""Versioned artifact checksum manifest; accepts historical mapping and typed v2 records."""
import hashlib
import re
from pathlib import Path

def decode_manifest(receipt):
    schema=receipt.get('base_files_schema',1)
    raw=receipt['base_files']
    if type(schema) is not int: raise ValueError('invalid version')
    if schema==1 and isinstance(raw,dict): rows=list(raw.items())
    elif schema==2 and isinstance(raw,list):
        if any(not isinstance(x,dict) or set(x)!={'filename','sha256'} for x in raw): raise ValueError('invalid record')
        rows=[(x['filename'],x['sha256']) for x in raw]
    else: raise ValueError('unsupported manifest')
    out={}
    for name,digest in rows:
        if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*',name) or name in out: raise ValueError('invalid/duplicate filename')
        if not isinstance(digest,str) or not re.fullmatch(r'[0-9a-f]{64}',digest): raise ValueError('invalid SHA-256')
        out[name]=digest
    if not out: raise ValueError('empty manifest')
    return out

def encode_manifest(files):
    checked=decode_manifest({'base_files':files})
    return [{'filename':name,'sha256':digest} for name,digest in sorted(checked.items())]

def verify_snapshot(receipt, directory):
    files=decode_manifest(receipt)
    root=Path(directory)
    if set(files)!={p.name for p in root.iterdir() if p.is_file()}: raise ValueError('snapshot filename set mismatch')
    for name,expected in files.items():
        h=hashlib.sha256()
        with (root/name).open('rb') as f:
            for chunk in iter(lambda:f.read(4*1024*1024),b''): h.update(chunk)
        if h.hexdigest()!=expected: raise ValueError('snapshot digest mismatch: '+name)
    return len(files)
