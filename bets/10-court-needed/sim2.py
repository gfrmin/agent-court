import numpy as np,time
from multiprocessing import Pool
from sim import SC,Z
def run(a):
    sc,kind,counted,stop,seed=a; K,N,R=100,300,2000
    g=np.random.default_rng(seed); eff,pr=map(np.array,zip(*SC[sc])); q=np.full(R,.4); bad=np.zeros(R,int); good=np.zeros(R,int); off=np.zeros(R,int)
    for k in range(1,K+1):
        new=np.clip(q+eff[g.choice(len(eff),R,p=pr)],.05,.95); gain=new>q+1e-9; off+=gain
        d=(g.random((N,R))<new).astype(int)-(g.random((N,R))<q); a_=.05/(k*(k+1)) if counted else .025
        if kind=='bet':
            W=np.ones(R);S=np.zeros(R);Q=np.zeros(R);acc=np.zeros(R,bool)
            for i in range(N):
                W*=1+np.clip(S/(Q+2),0,None)*d[i];S+=d[i];Q+=d[i]**2
                if stop: acc|=W>=1/a_
            if not stop: acc=W>=1/a_
        else:
            z=d.cumsum(0)/np.sqrt(np.maximum((d*d).cumsum(0),1)); hit=z>Z(1-a_)
            acc=hit[19:].any(0) if stop else hit[-1]
        bad+=acc&~gain; good+=acc&gain; q=np.where(acc,new,q)
    return sc,kind,counted,stop,(bad>0).mean(),bad.mean(),good.sum()/max(1,off.sum()),q.mean()
if __name__=='__main__':
    J=[(s,k,c,p,77+i) for i,(s,k,c,p) in enumerate((s,k,c,p) for s in('hostile','mixed_big') for k in('ordinary','bet') for c in(1,0) for p in(0,1))]
    t=time.time()
    with Pool(4) as P: O=P.map(run,J,chunksize=1)
    print('scenario   test      tries counted  agent stops at will | any bad  bad/run  gains kept  final')
    for o in O: print(f'{o[0]:10s} {o[1]:9s} {"yes" if o[2] else "NO ":13s} {"YES" if o[3] else "no ":19s} | {o[4]:.3f}  {o[5]:6.2f}   {o[6]:.2f}       {o[7]:.3f}')
    print('secs',round(time.time()-t,1))
