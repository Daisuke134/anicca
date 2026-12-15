import urllib.request, json, zipfile, io, hashlib, re, time
class RangeFile(io.RawIOBase):
    def __init__(self,url,size):
        self.url=url; self.size=size; self.pos=0; self.bytes=0; self.calls=0
    def seekable(self): return True
    def readable(self): return True
    def tell(self): return self.pos
    def seek(self,off,whence=0):
        p=off if whence==0 else self.pos+off if whence==1 else self.size+off
        if p<0: raise ValueError("negative position")
        self.pos=p; return p
    def read(self,n=-1):
        if n<0:n=self.size-self.pos
        n=max(0,min(n,self.size-self.pos))
        if not n:return b""
        if n>4_000_000 or self.bytes+n>12_000_000:raise ValueError("byte budget")
        a=self.pos;b=a+n-1
        req=urllib.request.Request(self.url,headers={"Range":f"bytes={a}-{b}","Accept-Encoding":"identity"})
        with urllib.request.urlopen(req,timeout=15) as r:
            if r.status!=206 or r.headers.get("Content-Range")!=f"bytes {a}-{b}/{self.size}":raise ValueError("invalid range")
            data=r.read(n+1)
        if len(data)!=n:raise ValueError("truncated range")
        self.pos+=n;self.bytes+=n;self.calls+=1;return data
u="https://zenodo.org/api/records/23592484/files/BIDS.zip/content"
f=RangeFile(u,38055298087)
with zipfile.ZipFile(f) as z:
    members=z.infolist()
    raws=[i for i in members if "/sourcedata/" in "/"+i.filename and i.filename.endswith("_beh.tsv")]
    ders=[i for i in members if "/derivatives/" in "/"+i.filename and i.filename.endswith("_beh.tsv")]
    print("ZIP",len(members),"RAW",len(raws),"DER",len(ders),"uncompressed_behavior",sum(i.file_size for i in raws+ders),"compressed",sum(i.compress_size for i in raws+ders),flush=True)
    for typ,rows in [("raw",raws),("derived",ders)]:
        if rows:
            name=rows[0].filename.replace(".tsv",".json")
            if name in z.namelist():
                b=z.read(name); d=json.loads(b); print(typ,"CODEBOOK",json.dumps(d,ensure_ascii=False)[:10000],"sha",hashlib.sha256(b).hexdigest(),flush=True)
    for i in members:
        if i.filename.endswith("dataset_description.json") and i.file_size<100000:
            b=z.read(i);d=json.loads(b);print("DESCRIPTION", {k:v for k,v in d.items() if k in ["Name","BIDSVersion","License","EthicsApprovals","DatasetType","HowToAcknowledge"]},flush=True)
print("downloaded_bytes",f.bytes,"calls",f.calls,flush=True)

