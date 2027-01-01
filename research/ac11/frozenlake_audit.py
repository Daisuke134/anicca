"""AC11 official FrozenLake-v1 environment-only audit, Gymnasium==1.2.3.
No model training, no LLM, no human benefit. Fixed policies, 1,000 seeds each.
"""
import hashlib,inspect,json,math,random,sys,time
from pathlib import Path
import gymnasium as gym
import numpy as np

N=1000
# Action 0=L,1=D,2=R,3=U. No learning; fixed state lookup.
ROUTE=(1,2,1,0,1,0,1,0,2,1,1,0,0,2,2,0)
ROBUST=(0,3,3,3,0,0,0,0,3,1,0,0,0,2,1,0)
HOLES={5,7,11,12}
GOAL=15
def policy(name,state,rng):
    if name=="random":return rng.randrange(4)
    return (ROUTE if name=="route" else ROBUST)[state]
def verify(state,reward,term,trunc,steps):
    # independent event-derived reward; candidate returns only action.
    if not math.isfinite(reward) or reward!=int(state==GOAL):
        raise ValueError("reward mismatch")
    if term!=(state in HOLES or state==GOAL) or trunc!=(steps>=100):
        raise ValueError("termination mismatch")
def exact(env,name):
    # Forward probability propagation from official transition table;
    # no fitted model, independent of rollout RNG.
    mass=np.zeros(16);mass[0]=1.
    win=lose=0.
    for _ in range(100):
        nxt=np.zeros(16)
        for s in range(16):
            acts=range(4) if name=="random" else [policy(name,s,None)]
            for a in acts:
                for p,j,r,done in env.unwrapped.P[s][a]:
                    m=mass[s]*p/len(acts)
                    if done:
                        if j==GOAL:win+=m
                        else:lose+=m
                    else:nxt[j]+=m
        mass=nxt
    if not math.isclose(win+lose+mass.sum(),1.,abs_tol=1e-10):raise RuntimeError("mass mismatch")
    return {"goal":win,"hole":lose,"timeout":float(mass.sum())}
def run():
    t=time.perf_counter()
    rows=[];digest=hashlib.sha256()
    for slip in [False,True]:
        for name in ["random","route","robust"]:
            e=gym.make("FrozenLake-v1",map_name="4x4",is_slippery=slip,max_episode_steps=100)
            observed={"goal":0,"hole":0,"timeout":0,"steps":0}
            theory=exact(e,name)
            for seed in range(N):
                s,_=e.reset(seed=seed);rng=random.Random(seed+100000)
                if s!=0:raise ValueError("reset")
                for i in range(1,101):
                    a=policy(name,s,rng)
                    if type(a)!=int or not e.action_space.contains(a):raise ValueError("invalid action")
                    j,r,term,trunc,_=e.step(a)
                    verify(j,r,term,trunc,i)
                    digest.update(f"{int(slip)},{name},{seed},{i},{s},{a},{j},{r},{int(term)},{int(trunc)}\n".encode())
                    s=j;observed["steps"]+=1
                    if term or trunc:
                        observed["goal" if j==GOAL else "hole" if term else "timeout"]+=1
                        break
                else:raise RuntimeError("missing terminal")
            if sum(observed[k] for k in ("goal","hole","timeout"))!=N:raise RuntimeError("coverage")
            rows.append(dict(slippery=slip,policy=name,n=N,observed=observed,exact=theory))
            e.close()
    # Negative engineering fixtures only; not empirical model evidence.
    rejected=0
    for args in [(15,0.,True,False,5),(5,1.,True,False,5),(0,0.,True,False,5),(0,0.,False,False,100),(15,float("nan"),True,False,5)]:
        try:verify(*args)
        except ValueError:rejected+=1
    if rejected!=5:raise RuntimeError("negative test failure")
    import gymnasium.envs.toy_text.frozen_lake as fl
    print(json.dumps(dict(scope="official environment evaluation, fixed non-learning policies",gym=gym.__version__,numpy=np.__version__,python=sys.version.split()[0],source_sha256=hashlib.sha256(Path(inspect.getfile(fl)).read_bytes()).hexdigest(),trace_sha256=digest.hexdigest(),rows=rows,rejected_fixtures=rejected,seconds=time.perf_counter()-t),allow_nan=False))
if __name__=="__main__":run()
