import hashlib, json, pathlib, subprocess, wave, tempfile, time
P=pathlib.Path(__file__).resolve().parent
SCENES=[
('storage','My cloud storage is full. Can you free some space?','Certainly. I moved your files to a new folder.','Called the recycle bin.'),
('meeting','Can you make this meeting shorter?','Of course. I have removed the first hour.','From your calendar, not the meeting.'),
('translation','Can you translate this into plain English?','Yes. I have simplified every word.','The document now says stuff.'),
('printer','Why does the printer say it is offline?','It has requested a better work life balance.','It will print from home.'),
('password','I need a password I can remember.','I have set it to the name of your first pet.','Please create a pet.'),
('delivery','The parcel says delivered, but it is not here.','The tracking information has arrived safely.','The parcel is tracking the information.')]
ARMS={'early':(800,100),'even':(450,450),'reveal':(100,800)}
def sha(b): return hashlib.sha256(b).hexdigest()
def read(p):
    with wave.open(str(p),'rb') as w:
        return (w.getframerate(),w.getsampwidth(),w.getnchannels()),w.readframes(w.getnframes())
def render(out):
    start=time.monotonic(); out.mkdir(exist_ok=True); rows=[]
    with tempfile.TemporaryDirectory() as tmp:
        for id,h,s,r in SCENES:
            parts=[]
            for i,(txt,voice) in enumerate(zip((h,s,r),('en-us','en','en'))):
                path=pathlib.Path(tmp)/f'{id}-{i}.wav'
                subprocess.run(['espeak','-v',voice,'-s','165','-p','45','-a','100','-w',str(path),txt],check=True)
                fmt,b=read(path); assert fmt==(22050,2,1); parts.append(b)
            def silence(ms): return bytes(round(fmt[0]*ms/1000)*2)
            for arm,(a,b) in ARMS.items():
                chunks=[parts[0],silence(a),parts[1],bytes((round(fmt[0]*(a+b)/1000)-round(fmt[0]*a/1000))*2),parts[2]]
                data=b''.join(chunks); path=out/f'{id}-{arm}.wav'
                with wave.open(str(path),'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(22050); w.writeframes(data)
                fmt2,back=read(path); assert fmt2==fmt and back==data
                offsets=[0,len(chunks[0])+len(chunks[1]),sum(map(len,chunks[:4]))]
                assert all(sha(back[o:o+len(p)])==sha(p) for o,p in zip(offsets,parts))
                rows.append(dict(scene=id,arm=arm,early_ms=a,reveal_ms=b,frames=len(back)//2,duration_s=len(back)/44100,voice_sha=[sha(p) for p in parts],pcm_sha=sha(back),wav_sha=sha(path.read_bytes())))
    for id,*_ in SCENES:
        group=[x for x in rows if x['scene']==id]
        assert len({x['frames'] for x in group})==1 and len({tuple(x['voice_sha']) for x in group})==1
        assert len({x['pcm_sha'] for x in group})==3
    return rows,time.monotonic()-start
if __name__=='__main__':
    import sys
    a,t=render(P/'audio'); b,u=render(P/'replay'); assert a==b
    receipt=dict(engine=subprocess.check_output(['espeak','--version'],text=True).strip(),python=sys.version,scenes=len(SCENES),arms=ARMS,wavs=len(a),render_runs=2,voice_segment_hash_checks=3*len(a)*2,matched_duration_sets=len(SCENES),deterministic_wav_replay=True,seconds=[t,u],total_audio_seconds=sum(x['duration_s'] for x in a),human_labels=0,independent_judge_labels=0,additional_paid_compute=0,split='development only',results=a)
    (P/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
    print(json.dumps({k:v for k,v in receipt.items() if k!='results'},indent=2))
    print([(x['scene'],x['duration_s']) for x in a if x['arm']=='even'])
