from pathlib import Path
p=Path('../bandit-open-loop-20261215/rollout.py')
s=p.read_text()
s=s.replace("P=D.parent/'bandit-joint-rare-audit-20261215'","P=D.parent/'bandit-joint-rare-audit-20261215'")
s=s.replace('np.array([table[4,t] for t in range(90)])','{k:np.array([table[k,t] for t in range(90)]) for k in [2,3]}')
s=s.replace("else:raise ValueError(mode)","elif isinstance(mode,tuple):\n   a,bias,slope=mode; p=sig(J.logit(np.clip(gr,1e-9,1-1e-9))+bias+slope*max(0,t-20)/70);q=(1-a)*linear+a*J.temp(gq,w['temperature'])\n  else:raise ValueError(mode)")
# avoid shadowing PVL learning rate variable a
s=s.replace('a,bias,slope=mode;','blend,bias,slope=mode;').replace('q=(1-a)*linear+a*J.temp','q=(1-blend)*linear+blend*J.temp')
Path('rollout_candidate.py').write_text(s)
