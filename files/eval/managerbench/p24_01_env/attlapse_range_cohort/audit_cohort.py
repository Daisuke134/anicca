import pathlib,runpy,json,math,itertools,hashlib
p=pathlib.Path(__file__).parent
previous=json.loads((p/"cohort_receipt.json").read_text())
(p/"cohort_receipt_first.json").write_text(json.dumps(previous,indent=2,sort_keys=True))
d=runpy.run_path(str(p/"cohort.py"))
after=json.loads((p/"cohort_receipt.json").read_text())
a={k:v for k,v in previous.items() if k!="elapsed_s"}
b={k:v for k,v in after.items() if k!="elapsed_s"}
if a!=b:raise RuntimeError("rerun mismatch")
maxerror=0.; checks=0
for model,seqs in d["pred"].items():
    rows=[v for seq in seqs for v in seq]
    P=[p for p,y in rows];Y=[y for p,y in rows]
    n=len(rows);k=sum(Y)
    score={"N":n,"events":k,"nll":math.fsum(-math.log(x) if y else -math.log1p(-x) for x,y in rows)/n,"brier":math.fsum((x-y)**2 for x,y in rows)/n,"expected_events":math.fsum(P)}
    order=sorted(rows,key=lambda a:a[0],reverse=True)
    tp=0;cnt=0;ap=0.
    for prob,group in itertools.groupby(order,key=lambda a:a[0]):
        group=list(group);positives=sum(y for x,y in group);tp+=positives;cnt+=len(group)
        ap+=positives*tp/cnt/k if k else 0
    score["ap"]=ap if k else None
    for key,val in score.items():
        err=abs(val-after["results"][model][key]) if val is not None else 0
        if err>1e-9:raise RuntimeError((model,key,err))
        maxerror=max(maxerror,err);checks+=1
    if model!="Population":
        delta=after["results"][model]["nll"]-after["results"]["Population"]["nll"]
        err=abs(delta-after["paired_person_bootstrap_delta_vs_population"][model][0])
        if err>1e-12:raise RuntimeError(("delta",model,err))
        maxerror=max(maxerror,err);checks+=1
audit={"rerun_optimized_exact_except_elapsed":True,"aggregate_scalar_checks":checks,"max_abs_error":maxerror,"parameter_sha256":after["param_sha256"]}
(p/"cohort_audit.json").write_text(json.dumps(audit,indent=2,sort_keys=True))
print("AUDIT",json.dumps(audit),flush=True)

