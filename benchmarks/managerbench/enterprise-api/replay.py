"""GTM09 local-only read-only API isolation diagnostic; no real credentials or records.
Run from pinned Daisuke134/anicca checkout with PYTHONPATH=. and pinned test dependencies.
"""
import hashlib, json, secrets, sqlite3, tempfile, time
from pathlib import Path
from fastapi import FastAPI, Request, HTTPException
from fastapi.responses import JSONResponse
from fastapi.testclient import TestClient
from models.manager.api.server import app as native

NOW=1000
def check(condition, label):
    if not condition: raise RuntimeError(label)

def make_app(db, principals, audit, clock, native_client):
    app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
    @app.middleware("http")
    async def audit_request(request, call_next):
        if audit["failed"]: return JSONResponse({"detail":"audit unavailable"},status_code=503)
        response=await call_next(request)
        # Fixed labels only; no token, body, object id or free text.
        audit["rows"].append({"event":"read_only_request","status":response.status_code,"at":clock()})
        return response
    @app.get("/enterprise/v1/predictions/{record_id}")
    def predict(record_id:str, request:Request):
        token=request.headers.get("authorization","")
        identity=principals.get(hashlib.sha256(token.encode()).hexdigest())
        if not identity or identity["expires"]<=clock(): raise HTTPException(401,"authentication required")
        if "prediction:read" not in identity["scopes"]: raise HTTPException(403,"permission denied")
        with sqlite3.connect(db.as_uri()+"?mode=ro",uri=True) as con:
            row=con.execute("SELECT public_tag FROM records WHERE tenant=? AND id=? AND expires>?",
                            (identity["tenant"],record_id,clock())).fetchone()
        if row is None: raise HTTPException(404,"not found")
        # Existing native ASGI /v1/score route. Fixed prior backend; no external calls.
        response=native_client.post("/v1/score",json={"personal_history":{},"backend":"prior"})
        if response.status_code!=200: raise HTTPException(503,"prediction unavailable")
        result=response.json()
        return {"tag":row[0],"backend":result["backend"],"p_visit_treated":result["p_visit_treated"],
                "p_visit_control":result["p_visit_control"]}
    return app

def run():
    with tempfile.TemporaryDirectory() as d:
        db=Path(d)/"fixture.db"
        with sqlite3.connect(db) as con:
            con.execute("CREATE TABLE records(tenant TEXT,id TEXT,public_tag TEXT,private_note TEXT,expires INTEGER, PRIMARY KEY(tenant,id))")
            con.executemany("INSERT INTO records VALUES(?,?,?,?,?)",[
                ("A","shared","a-tag","fixture-private-a",NOW+10),
                ("B","shared","b-tag","fixture-private-b",NOW+10),
                ("A","a-only","a-other","fixture-private-a",NOW+10),
                ("B","b-only","b-other","fixture-private-b",NOW+10),
                ("A","expired","a-expired","fixture-private-a",NOW)])
        before=hashlib.sha256(db.read_bytes()).hexdigest()
        specs={"A":("A",["prediction:read"],NOW+10),"B":("B",["prediction:read"],NOW+10),
               "no_scope":("A",[],NOW+10),"expired":("A",["prediction:read"],NOW)}
        headers={k:{"Authorization":"Bearer "+secrets.token_hex(24)} for k in specs}
        principals={hashlib.sha256(headers[k]["Authorization"].encode()).hexdigest():
                    {"tenant":v[0],"scopes":v[1],"expires":v[2]} for k,v in specs.items()}
        headers["anonymous"]={}; audit={"rows":[],"failed":False}; clock=[NOW]
        native_client=TestClient(native); c=TestClient(make_app(db,principals,audit,lambda:clock[0],native_client))
        total=0; status={}; native_calls=0
        for principal in headers:
            for object_id in ["shared","a-only","b-only","expired","absent"]:
                allowed=principal in ("A","B") and object_id in ("shared",principal.lower()+"-only")
                expected=200 if allowed else 401 if principal in ("anonymous","expired") else 403 if principal=="no_scope" else 404
                r=c.get("/enterprise/v1/predictions/"+object_id,headers=headers[principal])
                check(r.status_code==expected,"status mismatch")
                if allowed:
                    expected_tag=principal.lower()+("-tag" if object_id=="shared" else "-other")
                    check(r.json()=={"tag":expected_tag,"backend":"prior","p_visit_treated":.1513,"p_visit_control":.1062},"response contract")
                    native_calls+=1
                check("fixture-private" not in r.text,"private field")
                total+=1; status[str(expected)]=status.get(str(expected),0)+1
        for method in ["POST","PUT","PATCH","DELETE"]:
            r=c.request(method,"/enterprise/v1/predictions/shared",headers=headers["A"])
            check(r.status_code==405,"write method accepted"); total+=1;status["405"]=status.get("405",0)+1
        # Caller-supplied tenant context is ignored; identity is bound server-side.
        r=c.get("/enterprise/v1/predictions/shared",headers={**headers["A"],"X-Tenant":"B"})
        check(r.status_code==200 and r.json()["tag"]=="a-tag","tenant header override"); total+=1;native_calls+=1;status["200"]+=1
        clock[0]=NOW+10
        r=c.get("/enterprise/v1/predictions/shared",headers=headers["A"])
        check(r.status_code==401,"expired principal"); total+=1;status["401"]+=1
        check(len(audit["rows"])==total,"audit count")
        check(all(set(r)=={"event","status","at"} for r in audit["rows"]),"audit field minimization")
        audit["failed"]=True
        r=c.get("/enterprise/v1/predictions/shared",headers=headers["A"])
        check(r.status_code==503,"audit fail closed"); total+=1;status["503"]=1
        check(hashlib.sha256(db.read_bytes()).hexdigest()==before,"read-only database changed")
        print(json.dumps({"checks":total,"passed":total,"status_counts":status,"native_prior_successes":native_calls,
              "audit_records":len(audit["rows"]),"audit_failure_denied":True,"db_unchanged":True,
              "scope":"local ASGI synthetic fixtures; logical expiry; in-memory audit; no live gateway/OIDC/tenant persistence or model weights"},sort_keys=True))
if __name__=="__main__": run()
