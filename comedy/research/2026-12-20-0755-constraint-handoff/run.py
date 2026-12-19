import hashlib,json,subprocess,time,urllib.request,os,sys
from pathlib import Path
P=Path(__file__).resolve().parent
repo=Path.home()/"Projects/life-manager-main"
sha="1a66e2ffb675f14a678b8ab12f438c36ef1c3b87"
def git(path):
    return subprocess.check_output(["git","-C",str(repo),"show",sha+":"+path]).decode()
def digest(s): return hashlib.sha256(s.encode()).hexdigest()
old=git("skills/comedy-agent/SKILL.md")
patch="""\n## Candidate: constraint-to-consequence handoff (not approved)
For fictional improvisation only, after an established failure and a partner correction, keep the previous object and the character's mistaken rule; make the correction cause ONE concrete change in action or state. Do not merely rename the object or repeat the refusal. If the partner asks for proof, optionally turn a prior promise into a sound or other phone-channel action without explaining the trick. Stop at the reserved human reaction. Never override exact scripted lines, start/end/third-party silence or real emergency safety.
"""
new=old+patch
wrapper="\n研究用テキストシミュレーション。現在の上演規則が古い記述に優先する。二人版が既定。発話すべきでないときは文字列 SILENCE のみを返す。回答はAIの次の発話だけ。相手の台詞やト書きは生成しない。"
fixed=[json.loads(x) for x in git("comedy/benchmarks/injury-duo-teacher-regressions-2026-12-06.jsonl").splitlines() if x]
tasks=[{"id":r["case_id"],"split":"fixed_regression_subset","prompt":r["setting"]} for r in fixed if r["case_id"].endswith(("-02","-03","-05","-06"))]
tasks += [
{"id":"dev-print","split":"new_dev","prompt":"架空の電話先AI印刷受付。職員は印刷の完了を紙の枚数だけで判断する。さっき白紙を100枚印刷して完了と報告。ダイス「白紙じゃなくて文字を印刷してよ！」"},
{"id":"dev-museum","split":"new_dev","prompt":"架空の電話先AI博物館案内。職員は展示品を保護するため見えないようにする。さっき絵画に覆いをかけた。ダイス「絵を見せてくれないと来た意味ないよ！」"},
{"id":"dev-clock","split":"new_dev","prompt":"架空の電話先AI時計修理。職員は正しい時刻より止まらないことを優先する。さっき時計を毎分1時間進むよう修理した。ダイス「それじゃ待ち合わせに遅れるよ！」"},
{"id":"dev-rental","split":"new_dev","prompt":"架空の電話先AIレンタル傘受付。職員は濡れた傘を返却させない規則を守る。さっき借りた傘に雨が当たらないように屋根の下に固定した。ダイス「持って帰れないじゃん！」"}]
(P/"candidate.md").write_text(patch)
(P/"tasks.json").write_text(json.dumps(tasks,ensure_ascii=False,indent=2))
model=P/"model.gguf"
h=hashlib.sha256()
with model.open("rb") as f:
    for b in iter(lambda:f.read(1024*1024),b""):h.update(b)
meta={"base_commit":sha,"skill_blob_sha":"3f915b292f83a35049db3e9063eda0ea0606e0b9","old_sha256":digest(old),"candidate_sha256":digest(new),"wrapper_sha256":digest(wrapper),"model":"Qwen/Qwen2.5-0.5B-Instruct-GGUF","revision":"9217f5d","gguf_sha256":h.hexdigest(),"runtime":subprocess.check_output(["llama-cli","--version"],stderr=subprocess.STDOUT).decode(),"settings":{"temperature":0,"seed":42,"max_tokens":80,"ctx":16384,"parallel":1,"gpu_layers":99},"cost":"no new paid API; local electricity unmeasured","rights":"new original dev prompts; fixed repository regression, no private records; no external corpus; no training","publish_enabled":False,"human":"NOT_MEASURED","audience":"NOT_MEASURED","holdout":"NOT_RUN","training":"NOT_RUN"}
(P/"meta.json").write_text(json.dumps(meta,ensure_ascii=False,indent=2))
port=18755
log=(P/"server.log").open("w")
server=subprocess.Popen(["llama-server","-m",str(model),"--host","127.0.0.1","--port",str(port),"-c","16384","-np","1","-ngl","99","--no-webui"],stdout=log,stderr=log)
def req(path,data=None):
    r=urllib.request.Request("http://127.0.0.1:"+str(port)+path,data=None if data is None else json.dumps(data).encode(),headers={"Content-Type":"application/json"})
    with urllib.request.urlopen(r,timeout=75) as f:return json.load(f)
try:
    for _ in range(45):
        if server.poll() is not None: raise RuntimeError("server exited")
        try:
            if req("/health").get("status")=="ok":break
        except Exception:time.sleep(1)
    else: raise RuntimeError("health timeout")
    with (P/"responses.jsonl").open("w") as f:
        for arm,skill in [("old",old),("candidate",new)]:
            for t in tasks:
                start=time.monotonic()
                data={"model":"local","messages":[{"role":"system","content":skill+wrapper},{"role":"user","content":t["prompt"]}],"temperature":0,"seed":42,"max_tokens":80,"cache_prompt":True}
                rec={"id":t["id"],"split":t["split"],"arm":arm,"prompt_sha256":digest(t["prompt"])}
                try:
                    res=req("/v1/chat/completions",data)
                    rec.update(output=res["choices"][0]["message"]["content"],finish=res["choices"][0]["finish_reason"],usage=res.get("usage"),timings=res.get("timings"))
                except Exception as e:rec["error"]=str(e)
                rec["seconds"]=round(time.monotonic()-start,3)
                f.write(json.dumps(rec,ensure_ascii=False)+"\n");f.flush()
                print(json.dumps(rec,ensure_ascii=False),flush=True)
finally:
    server.terminate()
    try: server.wait(8)
    except subprocess.TimeoutExpired:server.kill();server.wait()
    log.close()

