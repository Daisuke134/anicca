import hashlib, json, pathlib, random, subprocess, tempfile, wave
P=pathlib.Path(__file__).resolve().parent
SCENES={
 'printer':['Can you print my ticket?','Certainly. The printer is now on the guest list.','Why is the printer a guest?','It has the only printed ticket.','Then let the printer go to the concert!'],
 'museum':['Can I have a map of the museum?','Of course. We have framed the map in Gallery One.','How am I supposed to find Gallery One?','The directions are on the framed map.','So the first exhibit is getting lost!'],
 'archive':['Can you restore my deleted file?','Your request has been safely archived.','I need the file, not the request.','We have restored the request to the desktop.','Stop recovering my complaints!'],
 'library':['Can I reserve this book?','Yes. We have reserved a chair for it.','I wanted to read the book.','The book is sitting in the reading room.','Even the book got a seat before me!'],
}
def sha(b): return hashlib.sha256(b).hexdigest()
def write(path, pcm, rate):
    with wave.open(str(path),'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate); w.writeframes(pcm)
def render(out):
    out.mkdir(exist_ok=True)
    result=[]
    with tempfile.TemporaryDirectory() as tmp:
        for scene, lines in SCENES.items():
            parts=[]
            for i,line in enumerate(lines):
                voice='en-us+m3' if i%2 else 'en-us+f3'
                path=pathlib.Path(tmp)/'line.wav'
                subprocess.run(['espeak','-v',voice,'-s','165','-p','50','-a','100','-w',str(path),line],check=True)
                with wave.open(str(path),'rb') as w:
                    assert (w.getnchannels(),w.getsampwidth(),w.getframerate())==(1,2,22050)
                    parts.append(w.readframes(w.getnframes()))
            for label,ms in [('short',150),('long',650)]:
                gaps=[250,250,ms,250]
                # The sample rate cannot represent 0.5 samples: floor consistently.
                frames=[22050*g//1000 for g in gaps]
                pcm=b''.join(p+(b'\0'*(2*frames[i]) if i<4 else b'') for i,p in enumerate(parts))
                path=out/f'{scene}_{label}.wav';write(path,pcm,22050)
                with wave.open(str(path),'rb') as w:
                    read=w.readframes(w.getnframes());assert read==pcm
                result.append(dict(scene=scene,condition=label,frames=len(pcm)//2,gap_frames=frames[2],speech_frames=sum(len(p)//2 for p in parts),speech_sha256=sha(b''.join(parts)),wav_sha256=sha(path.read_bytes())))
    return result
if __name__=='__main__':
    import time
    t=time.perf_counter(); a=render(P/'audio'); b=render(P/'repeat'); assert a==b
    for s in SCENES:
        x,y=[r for r in a if r['scene']==s];assert x['speech_sha256']==y['speech_sha256'];assert y['frames']-x['frames']==11025
    pairs=[]
    rng=random.Random(20261223)
    order=['short','long']*2;rng.shuffle(order)
    for (s,left) in zip(SCENES,order):
        right='long' if left=='short' else 'short'
        pairs.append(dict(id=s,A=f'{s}_{left}.wav',B=f'{s}_{right}.wav'))
    # Blinded panel is separate from answer key; filenames renamed in panel copy.
    import shutil
    panel=P/'blind_audio';panel.mkdir(exist_ok=True)
    for i,p in enumerate(pairs,1):
        for side in ('A','B'): shutil.copyfile(P/'audio'/p[side],panel/f'P{i:02}_{side}.wav')
    receipt=dict(status='DEV_ONLY_NO_PROMOTION',engine=subprocess.check_output(['espeak','--version'],text=True).strip(),script_sha256=sha(pathlib.Path(__file__).read_bytes()),sample_rate=22050,inputs=SCENES,rows=a,repeat_identical=True,elapsed_seconds=round(time.perf_counter()-t,4),blind_key=pairs,split='newly authored dev; overlap audit incomplete; not holdout',human='NOT_MEASURED',teacher='NOT_MEASURED',llm_judge='NOT_MEASURED',audience='NOT_MEASURED',skill_ablation='NOT_RUN',additional_paid_compute=0)
    (P/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps(receipt,indent=2))
