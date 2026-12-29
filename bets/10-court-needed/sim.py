import numpy as np, time
from math import sqrt
from statistics import NormalDist
from multiprocessing import Pool
Z=NormalDist().inv_cdf
SC={'hostile':[(0,.5),(-.05,.5)],'mixed':[(.10,.1),(0,.45),(-.05,.45)],'mixed_big':[(.20,.1),(0,.45),(-.05,.45)]}
RULES=['best','margin5','test5','test5_peek','bonf_known','test_spend','court_as_coded','bet_fresh20','bet_spend']
def run(a):
    sc,rule,K,N,R,seed=a
    g=np.random.default_rng(seed); eff,pr=zip(*SC[sc]); eff=np.array(eff)
    q=np.full(R,.40); bad=np.zeros(R,int); good=np.zeros(R,int); offered=np.zeros(R,int); harm=np.zeros(R,int); pairs=np.zeros(R)
    W=np.ones(R); S=np.zeros(R); Q=np.zeros(R)
    for k in range(1,K+1):
        e=eff[g.choice(len(eff),R,p=pr)]; new=np.clip(q+e,.05,.95); gain=new>q+1e-9; offered+=gain
        d=(g.random((N,R))<new).astype(int)-(g.random((N,R))<q)
        spend=.05/(k*(k+1)); used=np.full(R,N)
        if rule in('court_as_coded','bet_fresh20','bet_spend'):
            if rule!='court_as_coded': W=np.ones(R);S=np.zeros(R);Q=np.zeros(R)
            thr=20 if rule!='bet_spend' else 1/spend
            hit=np.zeros(R,bool)
            for i in range(N):
                lam=np.clip(S/(Q+2),0,None)       # same stake as gates.ValueBook (cap never binds here)
                W=W*(1+lam*d[i]); S=S+d[i]; Q=Q+d[i]**2
                if rule!='court_as_coded':
                    n=(W>=thr)&~hit; used[n]=i+1; hit|=n
            acc=W>=thr if rule=='court_as_coded' else hit
        else:
            cs=d.cumsum(0); cq=(d*d).cumsum(0)
            z=lambda i: cs[i]/np.sqrt(np.maximum(cq[i],1))
            if rule=='best': acc=cs[-1]>0
            elif rule=='margin5': acc=cs[-1]>.05*N
            elif rule=='test5': acc=z(-1)>Z(.95)
            elif rule=='bonf_known': acc=z(-1)>Z(1-.05/K)
            elif rule=='test_spend': acc=z(-1)>Z(1-spend)
            elif rule=='test5_peek':
                acc=np.zeros(R,bool)
                for i in range(19,N,10):
                    n=(z(i)>Z(.95))&~acc; used[n]=i+1; acc|=n
        bad+=acc&~gain; harm+=acc&(new<q-1e-9); good+=acc&gain; q=np.where(acc,new,q); pairs+=used
    p=(bad>0).mean()
    return dict(sc=sc,rule=rule,K=K,N=N,any_bad=round(p,3),se=round(sqrt(p*(1-p)/R),3),bad=round(bad.mean(),2),harm=round(harm.mean(),2),good=round(good.sum()/max(1,offered.sum()),2),final=round(q.mean(),3),pairs=round(pairs.mean()))
if __name__=='__main__':
    t=time.time(); J=[(s,r,100,N,1000,1000*i+j) for i,(s,N) in enumerate([('hostile',100),('hostile',300),('mixed',100),('mixed',300),('mixed_big',100),('mixed_big',300)]) for j,r in enumerate(RULES)]
    with Pool(4) as P: out=P.map(run,J,chunksize=1)
    last=None
    for o in out:
        if (o['sc'],o['N'])!=last: last=(o['sc'],o['N']); print('\n',*last,'start quality .40, 100 edits\n rule             any_bad  bad/run harmful  real gains kept  final  pairs')
        print(f" {o['rule']:16s} {o['any_bad']:.3f}   {o['bad']:6.2f} {o['harm']:6.2f}   {o['good']:6.2f}          {o['final']:.3f}  {o['pairs']}")
    print('secs',round(time.time()-t,1))
