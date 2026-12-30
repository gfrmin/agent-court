import numpy as np,json,time
from pathlib import Path
from multiprocessing import Pool
from sim import Z
F=Path(__file__).resolve().parent.parent/'05-self-improving/pilot-results/runs.jsonl'
def bet(d,stop=True):  # d: steps x R in [-1,1]
    W=np.ones(d.shape[1]);S=W*0;Q=W*0;path=[]
    for n,x in enumerate(d):  # stake and cap as in gates.ValueBook
        W=W*(1+np.clip(S/(Q+2),0,1-1/(n+2))*x);S=S+x;Q=Q+x*x;path.append(W)
    return np.array(path)
def decide(d,T,m,a_):  # d: (T,m,R)
    R=d.shape[2]; f=d.reshape(T*m,R); z=f.cumsum(0)/np.sqrt(np.maximum((f*f).cumsum(0),1))
    t=d.mean(1); zt=t.cumsum(0)/np.sqrt(np.maximum((t*t).cumsum(0),1e-9))
    return dict(ordinary_end=z[-1]>Z(1-a_),ord_tasks=zt[-1]>Z(1-a_),ord_tasks_stop=(zt[min(20,T)-1:]>Z(1-a_)).any(0),bet_pairs=(bet(f)>=1/a_).any(0),bet_tasks=(bet(d.mean(1))>=1/a_).any(0))
def run(a):
    T,m,tau,gain,seed=a; K,R=100,1000; g=np.random.default_rng(seed); bad={}; sw=[]; gn=[]
    for k in range(1,K+1):
        base=g.beta(1.2,1.8,(T,1,R)); s=g.choice([-1,1],(T,1,R))*tau
        # symmetric per-task shift, limited so it cannot leave [0,1]: average effect is exactly zero
        s=np.sign(s)*np.minimum(tau,np.minimum(base,1-base)); new=np.clip(base+s+gain,0,1); sw.append(abs(s).mean()); gn.append((new-base).mean())
        d=(g.random((T,m,R))<new).astype(float)-(g.random((T,m,R))<base)
        for n,v in decide(d,T,m,.05/(k*(k+1))).items(): bad.setdefault(n,[]).append(v)
        if gain: # power on a first edit only, at its own bar
            break
    return T,m,tau,gain,{n:np.any(v,0).mean() for n,v in bad.items()},np.mean(sw),np.mean(gn)
def real():
    g=np.random.default_rng(5); by={}
    for l in open(F):
        r=json.loads(l)
        if r['policy']=='v0' and '-inc-' in r['run']: by.setdefault(r['task'],[]).append(r['reward'])
    print('real v0 attempts:',{t:f'{sum(v)}/{len(v)}' for t,v in by.items()})
    P=np.array([v for v in by.values()],float); R=1000;m=43;bad={}
    for k in range(1,101):
        i=lambda: np.stack([p[g.integers(0,len(p),(m,R))] for p in P])
        for n,v in decide(i()-i(),len(P),m,.05/(k*(k+1))).items(): bad.setdefault(n,[]).append(v)
    return {n:np.any(v,0).mean() for n,v in bad.items()}
if __name__=='__main__':
    t=time.time()
    J=[(T,m,tau,g,9+i) for i,(T,m,tau,g) in enumerate([(300,1,.3,0),(100,3,.3,0),(30,10,.1,0),(30,10,.3,0),(7,43,.1,0),(7,43,.3,0),(300,1,.3,.2),(100,3,.3,.2),(30,10,.3,.2),(7,43,.3,.2)])]
    with Pool(4) as p: r=p.apply_async(real); O=p.map(run,J,chunksize=1); rr=r.get()
    print('gain 0: any bad edit in 100; gain > 0: accepted on the first edit. swing and gain are averages after limits at 0 and 1')
    print('tasks x tries  swing  gain   | ordinary: attempts  tasks  tasks,free stop | betting: attempts  tasks')
    for T,m,tau,_,b,sw,gn in O: print(f'{T:4d} x {m:<3d}     {sw:.3f}  {gn:+.3f} |           {b["ordinary_end"]:.3f}     {b["ord_tasks"]:.3f}  {b["ord_tasks_stop"]:.3f}           |          {b["bet_pairs"]:.3f}     {b["bet_tasks"]:.3f}')
    print('REAL no-edit, 100 looks:',{n:float(v) for n,v in rr.items()})
    print('secs',round(time.time()-t,1))
