from pathlib import Path
s=Path('../bandit-trajectory-calibration-20261215/rollout_candidate.py').read_text()
s=s.replace('for t in range(T):\n  pg=',"""if isinstance(mode,dict):
  pi,AA,ee=[np.array(mode[k]) for k in ('pi','A','e')]; posterior=np.broadcast_to(pi,(n,len(pi))).copy()
 for t in range(T):
  pg=""")
s=s.replace("elif isinstance(mode,tuple):", """elif mode=='response_markov':p,q=mark,J.temp(gq,w['temperature'])
  elif mode=='response_logistic':p,q=log,J.temp(gq,w['temperature'])
  elif mode=='response_beta':p,q=b,J.temp(gq,w['temperature'])
  elif isinstance(mode,dict):p,q=posterior@ee,J.temp(gq,w['temperature'])
  elif isinstance(mode,tuple):""")
s=s.replace('ys[:,t]=yy;vs[:,t]=vv;',"""if isinstance(mode,dict):
   posterior*=np.where(vv[:,None],ee,1-ee);posterior/=posterior.sum(1,keepdims=True);posterior=posterior@AA
  ys[:,t]=yy;vs[:,t]=vv;""")
Path('rollout_latent.py').write_text(s)
