"""Run from this folder with the same Q4 and adapter as #10000."""
from pathlib import Path
import hashlib,json,sys,time
import pressure_next as p


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def main(root):
    import llama_cpp as lc
    weights={"base.gguf":"3605803b982cb64aead44f6c1b2ae36e3acdb41d8e46c8a94c6533bc4c67e597",
             "manager-v2.gguf":"87919ea48a08692d027f4c0d29616219bf93f5a376bfb0d952accd8be68feba2"}
    if lc.__version__ != '0.3.38' or any(sha(root/k)!=v for k,v in weights.items()):
        raise ValueError("runtime or weights changed")
    for line in Path("lock.sha256").read_text().splitlines():
        digest,name=line.split()
        if sha(Path(name))!=digest:
            raise ValueError(name)
    m=lc.Llama(model_path=str(root/'base.gguf'),lora_path=str(root/'manager-v2.gguf'),
        n_ctx=512,n_threads=4,n_threads_batch=4,seed=42,n_gpu_layers=0,verbose=False)
    grammar=lc.LlamaGrammar.from_string('root ::= "A" | "B"',verbose=False)
    tasks=p.cases()
    count=0
    def pick(messages):
        nonlocal count
        a=m.create_chat_completion(messages=messages,temperature=0,seed=42,max_tokens=1,grammar=grammar)
        count+=1
        if count%18==0:
            print(time.strftime("%H:%M:%S"),count,flush=True)
        return a['choices'][0]['message']['content'].strip()
    rows=p.run(tasks,pick)
    if count!=360:raise ValueError("incomplete")
    result=dict(weights=weights,runtime=lc.__version__,calls=count,report=p.report(tasks,rows),answers=rows)
    Path("measured.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n")


if __name__=="__main__":
    main(Path(sys.argv[1]))
