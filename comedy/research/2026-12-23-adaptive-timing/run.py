import array, hashlib, json, math, pathlib, subprocess, tempfile, time, wave
P=pathlib.Path(__file__).resolve().parent
RATE=22050; FRAME=441; STEP=20; THRESHOLD=180
# Original English synthetic development prompts. The pause separates one partner turn.
SCENES=[
 ('parcel','I need my parcel.','Not the tracking number.','We delivered the tracking number to your doorstep.',100),
 ('choir','I asked for a quieter rehearsal.','Not fewer singers.','We have muted the conductor.',340),
 ('aquarium','I want to see the fish.','Not the water quality chart.','The fish are attending the chart presentation.',700),
 ('elevator','Take me to the fourth floor.','Not the fourth button.','The button has arrived safely.',1020),
 ('bakery','I ordered a birthday cake.','Not a birthday for the cake.','The cake is now one year old.',480),
 ('calendar','I want to cancel one meeting.','Not the whole week.','The week has been moved to next Tuesday.',840),
 ('ticket','I need a ticket for the concert.','Not a receipt for a ticket.','The receipt has a front row seat.',200),
 ('clock','I need the alarm to wake me.','Not wake the clock.','The clock is now fully awake.',1180),
]
def hashbytes(b): return hashlib.sha256(b).hexdigest()
def synth(line,voice,tmp):
 path=tmp/'line.wav'; subprocess.run(['espeak','-v',voice,'-s','165','-w',str(path),line],check=True)
 with wave.open(str(path),'rb') as w:
  assert (w.getframerate(),w.getnchannels(),w.getsampwidth())==(RATE,1,2)
  a=array.array('h',w.readframes(w.getnframes()))
 a.extend([0]*((-len(a))%FRAME)); flags=activity(a); first=flags.index(True); last=len(flags)-flags[::-1].index(True)
 return a[first*FRAME:last*FRAME]
def activity(a):
 return [sum(v*v for v in a[i:i+FRAME])>=THRESHOLD**2*FRAME for i in range(0,len(a),FRAME)]
def decision(flags,wait,cue=None,mode='fixed'):
 # Observe one frame at a time; trusted release event is supplied externally, never inferred.
 seen=False; silent=0
 for i,active in enumerate(flags):
  seen|=active; silent=0 if active else silent+1
  now=i+1
  if mode=='cue' and (cue is None or now<cue): continue
  if seen and silent*STEP>=wait: return now
 return None
def writewav(path,samples):
 with wave.open(str(path),'wb') as w:
  w.setnchannels(1);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(samples.tobytes())
def run(out):
 out.mkdir(exist_ok=True); rows=[]
 with tempfile.TemporaryDirectory() as d:
  tmp=pathlib.Path(d)
  for sid,a,b,c,pause in SCENES:
   x=synth(a,'en-us+f3',tmp); y=synth(b,'en-us+f3',tmp); reply=synth(c,'en-us+m3',tmp)
   partner=x+array.array('h',[0]*(pause//STEP*FRAME))+y; end=len(partner)//FRAME
   flags=activity(partner)+[False]*100; rf=activity(reply)
   for name,wait,mode,cue in [('fixed150',150,'fixed',None),('fixed650',650,'fixed',None),('cue150',150,'cue',end+4),('cue_late',150,'cue',end+40),('cue_missing',150,'cue',None),('cue_early',150,'cue',len(x)//FRAME+2)]:
    start=decision(flags,wait,cue,mode); early=start is not None and start<end
    overlap=0; mix=array.array('h',partner)
    if start is not None:
     overlap=sum(v and start+i<len(flags) and flags[start+i] for i,v in enumerate(rf))*STEP
     mix.extend([0]*max(0,start*FRAME+len(reply)-len(mix)))
     for i,v in enumerate(reply): mix[start*FRAME+i]=max(-32768,min(32767,mix[start*FRAME+i]+v))
    path=out/f'{sid}_{name}.wav';writewav(path,mix)
    rows.append(dict(scene=sid,policy=name,pause_ms=pause,partner_end_ms=end*STEP,release_ms=None if cue is None else cue*STEP,start_ms=None if start is None else start*STEP,early=early,overlap_active_ms=overlap,delay_ms=None if start is None else (start-end)*STEP,wav_sha256=hashbytes(path.read_bytes()),partner_pcm_sha256=hashbytes(partner.tobytes()),reply_pcm_sha256=hashbytes(reply.tobytes())))
 return rows
if __name__=='__main__':
 t=time.perf_counter(); rows=run(P/'audio'); again=run(P/'repeat'); assert rows==again
 summary={}
 for policy in sorted({r['policy'] for r in rows}):
  rr=[r for r in rows if r['policy']==policy]; good=[r['delay_ms'] for r in rr if r['delay_ms'] is not None and not r['early']]
  summary[policy]=dict(n=len(rr),early=sum(r['early'] for r in rr),overlap_ms=sum(r['overlap_active_ms'] for r in rr),no_reply=sum(r['start_ms'] is None for r in rr),mean_non_early_delay_ms=None if not good else sum(good)/len(good))
 receipt=dict(status='SYNTHETIC_DEV_NO_PROMOTION',engine=subprocess.check_output(['espeak','--version'],text=True).strip(),script_sha256=hashbytes(pathlib.Path(__file__).read_bytes()),rate=RATE,frame_ms=STEP,rms_threshold=THRESHOLD,scenes=SCENES,rows=rows,summary=summary,repeat_identical=True,elapsed_s=round(time.perf_counter()-t,3),human='NOT_MEASURED',audience='NOT_MEASURED',teacher='NOT_MEASURED',judge='NOT_MEASURED',skill_ablation='NOT_RUN',additional_paid_compute=0)
 (P/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({k:receipt[k] for k in ['engine','script_sha256','summary','elapsed_s','repeat_identical']},indent=2))
