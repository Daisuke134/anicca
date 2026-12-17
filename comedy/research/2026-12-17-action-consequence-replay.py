"""Offline replay of the exact locally retained Ollama requests. No dataset bundled."""
import argparse,json,pathlib,urllib.request
ap=argparse.ArgumentParser()
ap.add_argument("input",type=pathlib.Path)
ap.add_argument("output",type=pathlib.Path)
ap.add_argument("--url",default="http://127.0.0.1:11435/api/chat")
a=ap.parse_args()
with a.output.open("x",encoding="utf-8") as out:
 for line in a.input.read_text(encoding="utf-8").splitlines():
  r=json.loads(line)
  req=urllib.request.Request(a.url,data=json.dumps(r["request"]).encode(),headers={"Content-Type":"application/json"})
  with urllib.request.urlopen(req,timeout=90) as res:
   actual=json.load(res)
  out.write(json.dumps({"model":r["model"],"scene":r["scene"],"arm":r["arm"],"request":r["request"],"response":actual,"original_content_equal":actual["message"]["content"]==r["response"]["message"]["content"]},ensure_ascii=False)+"\n")
