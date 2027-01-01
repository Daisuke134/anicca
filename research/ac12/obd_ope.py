"""AC12 OBD official 10k example random/all. Fixed policy and split; no model training.
Position-only stratification; aggregate reward means from development half, no personal features.
"""
import urllib.request,csv,io,hashlib,json,math,random,time,sys,statistics
PIN="8cbd5fa4558b7ad2ba4781546d6604e4cc3e07c4"
URL=f"https://raw.githubusercontent.com/st-tech/zr-obp/{PIN}/obd/random/all/all.csv"
def main():
    t=time.monotonic()
    with urllib.request.urlopen(URL,timeout=20) as f:raw=f.read(6500000)
    if len(raw)>=6500000:raise ValueError("cap")
    with urllib.request.urlopen(URL.rsplit('/',1)[0]+'/item_context.csv',timeout=15) as f: items=f.read(100000)
    if sorted(int(r['item_id']) for r in csv.DictReader(io.StringIO(items.decode())))!=list(range(80)):raise ValueError('item universe')
    rows=[]
    for r in csv.DictReader(io.StringIO(raw.decode("utf-8"))):
        a=int(r["item_id"]);p=int(r["position"]);y=int(r["click"]);e=float(r["propensity_score"])
        if not (0<=a<80 and p in (1,2,3) and y in (0,1) and math.isfinite(e) and e>0 and e<=1):raise ValueError("bad record")
        if not math.isclose(e,1/80,abs_tol=1e-8):raise ValueError("unexpected logging probability")
        rows.append((r["timestamp"],p,a,y,e))
    if len(rows)!=10000:raise ValueError("coverage")
    # Chronological split, tie-break input order. No holdout-based candidate selection.
    rows.sort(key=lambda r:r[0])
    dev,test=rows[:5000],rows[5000:]
    table={(p,a):[0,0] for p in (1,2,3) for a in range(80)}
    for _,p,a,y,e in dev:table[p,a][0]+=y;table[p,a][1]+=1
    # Fixed Laplace-smoothed cell means, not a trained neural model.
    q={k:(v[0]+1)/(v[1]+100) for k,v in table.items()}
    top={p:sorted(range(80),key=lambda a:(-q[p,a],a))[:10] for p in (1,2,3)}
    modes={}
    for name in ("uniform","mix_top10","top10"):
        mix={"uniform":0.,"mix_top10":.5,"top10":1.}[name]
        pi=lambda p,a:(1-mix)/80+mix*int(a in top[p])/10
        dm={p:sum(pi(p,a)*q[p,a] for a in range(80)) for p in (1,2,3)}
        z=[]
        for _,p,a,y,e in test:
            w=pi(p,a)/e
            z.append((w*y,w,dm[p],dm[p]+w*(y-q[p,a]),y))
        n=len(z);s=[math.fsum(v[j] for v in z) for j in range(5)]
        if s[1]<=0:raise ValueError("zero support")
        m={"ips":s[0]/n,"snips":s[0]/s[1],"dm":s[2]/n,"dr":s[3]/n,"logged_ctr":s[4]/n}
        # Independent grouped-cell recomputation of IPS and DR.
        cell={}
        for _,p,a,y,e in test:
            k=(p,a);v=cell.setdefault(k,[0,0,e]);v[0]+=y;v[1]+=1
        check_ips=sum(pi(p,a)/e*sy for (p,a),(sy,c,e) in cell.items())/n
        check_dr=sum(c*dm[p]+pi(p,a)/e*(sy-c*q[p,a]) for (p,a),(sy,c,e) in cell.items())/n
        if max(abs(check_ips-m["ips"]),abs(check_dr-m["dr"]))>1e-12:raise ValueError("independent check")
        # Paired normal approximation for difference vs logging outcome, IID-row assumption.
        # SNIPS ratio influence function centered at estimated ratio.
        inf={"ips":[v[0]-v[4] for v in z],"dr":[v[3]-v[4] for v in z],"snips":[(v[0]-m["snips"]*v[1])/(s[1]/n)-v[4] for v in z]}
        ci={}
        for k,vs in inf.items():
            delta=m[k]-m["logged_ctr"];se=statistics.stdev(vs)/math.sqrt(n)
            ci[k]=[delta-1.96*se,delta+1.96*se]
        modes[name]=dict(**m,delta_ci95_iid=ci,ess=s[1]**2/math.fsum(v[1]**2 for v in z),positive_weight_rows=sum(v[1]>0 for v in z),max_weight=max(v[1] for v in z),sum_weight=s[1],grouped_check_max_delta=max(abs(check_ips-m["ips"]),abs(check_dr-m["dr"])))
    print(json.dumps(dict(scope="public OBD example random/all, chronological split, position-conditioned fixed policies, no model training, no live action",pin=PIN,item_context_sha256=hashlib.sha256(items).hexdigest(),sha256=hashlib.sha256(raw).hexdigest(),n=len(rows),dev_n=len(dev),test_n=len(test),dev_end=dev[-1][0],test_start=test[0][0],timestamp_boundary_tie=dev[-1][0]==test[0][0],dev_min_cell_count=min(v[1] for v in table.values()),dev_clicks=sum(r[3] for r in dev),test_clicks=sum(r[3] for r in test),top10=top,modes=modes,python=sys.version.split()[0],seconds=time.monotonic()-t),allow_nan=False))
if __name__=="__main__":main()
