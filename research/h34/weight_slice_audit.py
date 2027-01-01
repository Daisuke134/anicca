"""H34 actual Apache-2.0 Granite weight slices, not full inference or NVFP4.
Read only bounded HTTP ranges; no model weights saved/redistributed.
Compare ideal-scale E2M1 with original BF16 for 4 predeclared layers.
"""
import urllib.request,json,struct,hashlib,math,time,sys
REPO="ibm-granite/granite-4.0-h-tiny-base"
PIN="f95c8e83b06c12f877486f18d2e2d109ab252bd0"
BASE=f"https://huggingface.co/{REPO}/resolve/{PIN}/"
N=4096
LAYERS=(0,20,34,39)
KINDS=("block_sparse_moe.input_linear.weight","shared_mlp.input_linear.weight")
GRID=(0,.5,1,1.5,2,3,4,6)
def read_range(file,start,n):
    if n>1048576:raise ValueError("range cap")
    req=urllib.request.Request(BASE+file+"?download=true",headers={"Range":f"bytes={start}-{start+n-1}","Accept-Encoding":"identity"})
    with urllib.request.urlopen(req,timeout=15) as r:
        if r.status!=206 or not r.headers.get("Content-Range","").startswith(f"bytes {start}-{start+n-1}/"):raise ValueError("range not honored")
        data=r.read(n+1)
    if len(data)!=n:raise ValueError("short range")
    return data
def read_json(name):
    with urllib.request.urlopen(BASE+name,timeout=15) as r:return json.loads(r.read(1048576))
def decode(data):
    return [struct.unpack("<f",b"\0\0"+data[i:i+2])[0] for i in range(0,len(data),2)]
def quant(x):
    y=[]
    for i in range(0,len(x),16):
        b=x[i:i+16];s=max(map(abs,b))/6
        y.extend(math.copysign(min(GRID,key=lambda q:abs(q-abs(v)/s))*s,v) if s else 0. for v in b)
    return y
def main():
    t=time.monotonic();idx=read_json("model.safetensors.index.json")["weight_map"];config=read_json("config.json");headers={};rows=[]
    for l in LAYERS:
        for kind in KINDS:
            key=f"model.layers.{l}.{kind}";file=idx[key]
            if file not in headers:
                n=struct.unpack("<Q",read_range(file,0,8))[0]
                headers[file]=(n,json.loads(read_range(file,8,n)))
            n,h=headers[file];info=h[key];a,z=info["data_offsets"]
            if info["dtype"]!="BF16" or z-a<N*2:raise ValueError("dtype or shape")
            raw=read_range(file,8+n+a,2*N);x=decode(raw);y=quant(x)
            if not all(map(math.isfinite,x+y)):raise ValueError("nonfinite")
            sse=sum((u-v)**2 for u,v in zip(x,y));energy=sum(u*u for u in x)
            rows.append(dict(layer=l,kind="shared" if kind.startswith("shared") else "routed",key=key,shape=info["shape"],shard=file,offset=8+n+a,n=N,sha256=hashlib.sha256(raw).hexdigest(),sse=sse,energy=energy,nmse=sse/energy))
    metrics={}
    for mode in ("all_low","shared_bf16","last15_bf16","both","all_bf16"):
        high=lambda x: mode=="all_bf16" or (mode in ("shared_bf16","both") and x["kind"]=="shared") or (mode in ("last15_bf16","both") and x["layer"]>=34)
        err=sum(x["sse"] for x in rows if not high(x));count=sum(x["n"] for x in rows);bits=sum(x["n"]*(16 if high(x) else 4) for x in rows)
        metrics[mode]=dict(nmse=err/sum(x["energy"] for x in rows),mse=err/count,payload_bits_per_sample_weight=bits/count,high_precision_sample_weights=sum(x["n"] for x in rows if high(x)))
    print(json.dumps(dict(scope="real weight prefix slices, ideal scale E2M1; no FP8 scales, activations, inference, training, native kernels or latency",repo=REPO,pin=PIN,config={k:config[k] for k in ("num_hidden_layers","num_local_experts","num_experts_per_tok","shared_intermediate_size")},python=sys.version.split()[0],rows=rows,metrics=metrics,seconds=time.monotonic()-t),allow_nan=False))
if __name__=="__main__":main()
