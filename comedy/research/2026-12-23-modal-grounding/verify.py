#!/usr/bin/env python3
"""Recompute descriptive counts only; no model inference or humor scoring."""
import json, pathlib
root = pathlib.Path(__file__).parent
m=json.loads((root/"receipt.json").read_text(encoding="utf-8"))
p=json.loads((root/"blind-dev.json").read_text(encoding="utf-8"))
r=m["rows"]
stats=dict(cases=len(r),contrast_families=len({x["family"] for x in r if not x["control"]}),outputs=2*len(r),nonempty=sum(bool(x[k]) for x in r for k in ("baseline","candidate")),baseline_chars=sum(len(x["baseline"]) for x in r),candidate_chars=sum(len(x["candidate"]) for x in r),candidate_shorter=sum(len(x["candidate"])<len(x["baseline"]) for x in r),identical_controls=sum(x["control"] and x["baseline"]==x["candidate"]=="" for x in r),ordinary_consistent_cases=sum(x["id"] in ("E03b","E05b","E06b") for x in r))
assert stats==m["stats"]
assert len(p)==len(r)
for i,(x,y) in enumerate(zip(r,p)):
    assert x["prefix"]==y["prefix"] and y["ratings"] is None
    assert (y["left"],y["right"])==((x["baseline"],x["candidate"]) if i%2==0 else (x["candidate"],x["baseline"]))
print(json.dumps(stats,ensure_ascii=False,sort_keys=True))
