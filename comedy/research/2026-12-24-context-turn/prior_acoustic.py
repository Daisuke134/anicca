"""Synthetic acoustic endpoint diagnostic, NOT a human/ComedyBench score."""
import hashlib,json,subprocess,tempfile,time,sys
from pathlib import Path
import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import roc_auc_score,log_loss,brier_score_loss
import sklearn, scipy
ROOT=Path(__file__).resolve().parent
# Original authored pairs, different scenario per split. Both get terminal punctuation.
SETS={
 'train': [('parcel','I need the parcel by Friday','I need the parcel by'),('bakery','The cake should be round','The cake should be'),('hotel','Please give me a quiet room','Please give me a'),('printer','Print only the blue page','Print only the'),('museum','The statue is on the left','The statue is on the'),('garden','Water the plant near the door','Water the plant near'),('taxi','Take me to the station','Take me to the'),('clock','Set the clock to noon','Set the clock to'),('library','I want to borrow this book','I want to borrow'),('shoes','These shoes are too small','These shoes are too'),('cafe','I ordered a cup of tea','I ordered a cup of'),('cinema','The film starts at seven','The film starts at')],
 'dev':[('calendar','Move the meeting to Monday','Move the meeting to'),('camera','Focus on the red chair','Focus on the red'),('laundry','The towel is still wet','The towel is still'),('music','Play the song from yesterday','Play the song from'),('stationery','I need a longer pencil','I need a longer'),('elevator','The next floor is five','The next floor is')],
 'test':[('aquarium','The fish needs fresh water','The fish needs fresh'),('tailor','The sleeve is too long','The sleeve is too'),('theatre','The spotlight is on my face','The spotlight is on my'),('pottery','I made a bowl for dinner','I made a bowl for'),('bicycle','The wheel needs more air','The wheel needs more'),('gallery','Hang the picture by the window','Hang the picture by the'),('postcard','Send the card to my cousin','Send the card to my'),('umbrella','I left the umbrella downstairs','I left the umbrella'),('piano','That note sounds very flat','That note sounds very'),('reception','The visitor has an appointment','The visitor has an')]
}
VOICES={'train':['en-us','en-sc'], 'dev':['en-uk-north'], 'test':['en-uk-rp','en-uk-wmids']}
CF=['The reservation is for tonight','I have already paid','The queue starts here','The ticket is in my pocket','That is the correct number','The door is open']
SEED=20261223
sha=lambda b:hashlib.sha256(b).hexdigest()
def synth(s,voice,speed):
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'v.wav'; subprocess.run(['espeak','-v',voice,'-s',str(speed),'-w',str(p),s+'.'],check=True,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
        sr,a=wavfile.read(p)
    x=resample_poly(a.astype(float)/32768,16000,sr)
    # find last active 10 ms frame; use ONLY the prefix at the decision point.
    n=len(x)//160; r=np.sqrt(np.mean(x[:n*160].reshape(n,160)**2,axis=1)); active=np.flatnonzero(r>0.008)
    end=(active[-1]+1)*160
    return x[:end],end

def pitch(a):
    a=a-np.mean(a); energy=np.dot(a,a)
    if energy<1e-5:return 0.
    ac=np.correlate(a,a,'full')[len(a)-1:]; lo,hi=40,200
    k=lo+np.argmax(ac[lo:hi]); return 16000/k if ac[k]/ac[0]>.35 else 0.

def feats(x):
    out=[]
    for ms in (200,400,800):
        a=x[-int(ms*16):]; a=np.pad(a,(max(0,ms*16-len(a)),0)); frames=a.reshape(-1,160)
        rms=np.sqrt(np.mean(frames**2,axis=1)); ps=np.array([pitch(a[i:i+480]) for i in range(0,len(a)-479,160)]); pv=ps[ps>0]
        z=np.mean(np.signbit(a[1:])!=np.signbit(a[:-1])); out += [float(np.mean(rms)),float(np.std(rms)),float(np.mean(rms>.008)),float(np.mean(rms[-5:])-np.mean(rms[:5])),float(np.mean(pv)) if len(pv) else 0.,float(np.std(pv)) if len(pv) else 0.,float(pv[-1]-pv[0]) if len(pv)>1 else 0.,float(z)]
    return out

def main():
    t=time.perf_counter(); rows=[]
    for split,scenes in SETS.items():
        for scene,done,hold in scenes:
            for voice in VOICES[split]:
                for speed in (145,175):
                    for label,s in [(1,done),(0,hold)]:
                        a,end=synth(s,voice,speed); rows.append(dict(split=split,scene=scene,voice=voice,speed=speed,label=label,text=s,pcm_sha=sha(a.astype('<f8').tobytes()),features=feats(a),end_samples=int(end)))
    def arrays(split):
        r=[x for x in rows if x['split']==split]; return r,np.array([x['features'] for x in r]),np.array([x['label'] for x in r])
    tr,X,y=arrays('train'); sc=StandardScaler().fit(X); model=LogisticRegression(C=.1,random_state=SEED,max_iter=1000).fit(sc.transform(X),y)
    ck={'mean':sc.mean_.tolist(),'scale':sc.scale_.tolist(),'coef':model.coef_[0].tolist(),'intercept':float(model.intercept_[0]),'feature_order':'8 acoustic features per trailing 200/400/800ms','seed':SEED,'C':.1,'train_rows':len(tr)}
    blob=json.dumps(ck,sort_keys=True,indent=2)+'\n'; (ROOT/'checkpoint.json').write_text(blob); c=json.loads((ROOT/'checkpoint.json').read_text())
    def predict(X):
        z=((X-np.array(c['mean']))/np.array(c['scale']))@np.array(c['coef'])+c['intercept']; return 1/(1+np.exp(-z))
    def metrics(y,p):return {'n':len(y),'auc':float(roc_auc_score(y,p)),'nll':float(log_loss(y,p)),'brier':float(brier_score_loss(y,p)),'accuracy':float(np.mean((p>=.5)==y)),'false_release':float(np.mean(p[y==0]>=.5)),'miss':float(np.mean(p[y==1]<.5))}
    out={};
    for split in SETS:
        r,X,y=arrays(split); p=predict(X); assert np.allclose(p,model.predict_proba(sc.transform(X))[:,1]); out[split]={'constant':metrics(y,np.full(len(y),.5)),'acoustic':metrics(y,p)}
        for i,x in enumerate(r):x['p_release']=float(p[i])
    # Identical waveform prefix, opposite future labels. Neither predictor can know which future occurs.
    cf=[]
    for s in CF:
        a,_=synth(s,'en-uk-rp',160); f=feats(a); p=float(predict(np.array([f]))[0]); cf.extend([{'text':s,'label':i,'p_release':p,'pcm_sha':sha(a.astype('<f8').tobytes())} for i in (0,1)])
    cy=np.array([r['label'] for r in cf]); cp=np.array([r['p_release'] for r in cf]); out['identical_prefix']={'constant':metrics(cy,np.full(len(cy),.5)),'acoustic':metrics(cy,cp)}
    data=json.dumps({'rows':rows,'counterfactual':cf},sort_keys=True,ensure_ascii=False,indent=2)+'\n'; (ROOT/'predictions.json').write_text(data)
    receipt={'status':'synthetic development only; no promotion','model':'local logistic regression, actual fit and checkpoint reload','skill_sha':'2241937f20c334db8f95f79a0e1c80dc5817742f (read only, not a generation condition)','prior_adaptive_zip_sha256':sha((ROOT.parent/'comedy_adaptive_timing.zip').read_bytes()) if (ROOT.parent/'comedy_adaptive_timing.zip').exists() else None,'sources':'original authored English synthetic text; eSpeak local voices; no third-party corpus; publication off','versions':{'python':sys.version.split()[0],'numpy':np.__version__,'scipy':scipy.__version__,'sklearn':sklearn.__version__,'espeak':subprocess.check_output(['espeak','--version'],text=True).strip()},'decision':'200ms after last active frame (oracle boundary for offline extraction shared by both methods; no future audio); all continuations assumed >200ms, no streaming VAD evaluation','train_dev_test':'disjoint scenes and voice variants; test known to experiment author, NOT independent human holdout','n':len(rows),'checkpoint_sha256':sha(blob.encode()),'predictions_sha256':sha(data.encode()),'metrics':out,'wall_seconds':time.perf_counter()-t,'human':'NOT_MEASURED','llm_judge':'NOT_RUN','audience':'NOT_MEASURED','cost':'no added paid compute'}
    (ROOT/'receipt.json').write_text(json.dumps(receipt,indent=2,ensure_ascii=False)+'\n'); print(json.dumps(receipt,indent=2))
if __name__=='__main__':main()
