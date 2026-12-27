import sys, json, time, itertools, numpy as np
PUB='jobs/03/public'
sys.path.insert(0,'jobs/03'); import os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
import rivals, v0_model as m, v0_fit as F
M, names, ids, jobs, by_id = F.load_public(PUB)
sp=json.load(open(PUB+'/split.json'))
hs={names.index(s) for s in sp['held_out_systems']}; hj={ids.index(j) for j in sp['held_out_jobs']}
ts=np.array([i for i in range(len(names)) if i not in hs]); tj=np.array([i for i in range(len(ids)) if i not in hj])
NEW=29; tr_s=ts[:-NEW]; nw_s=ts[-NEW:]

def prep(seed, hyper=None, n_uns=67):
    rng=np.random.default_rng(seed); perm=rng.permutation(len(tj)); un=np.sort(tj[perm[:n_uns]]); kn=np.sort(tj[perm[n_uns:]])
    hy=dict(F.HYPER); hy.update(hyper or {})
    p=F.fit(M[np.ix_(tr_s,kn)], [by_id[ids[j]] for j in kn], jobs, hy)
    p['vocab']={w:i for i,w in enumerate(json.loads(p['vocab_json']))}; p['repos']=json.loads(p['repos_json']); p['hyper']=hy
    p['known_index']={ids[j]:i for i,j in enumerate(kn)}; p['known_tfidf']=p['known_tfidf'].astype(float)
    m._CACHE.clear(); du=np.array([m.difficulty_index(by_id[ids[j]],p) for j in un]); m._CACHE.clear()
    R=rivals.Rivals(M[np.ix_(tr_s,kn)])
    books=[(np.sort(rng.choice(len(nw_s),20,replace=False)), np.sort(rng.choice(len(un),20,replace=False))) for _ in range(80)]
    return dict(un=un,kn=kn,p=p,du=du,R=R,books=books,audit=M[np.ix_(nw_s,kn)],target=M[np.ix_(nw_s,un)])

def run(S, fc):
    """fc(S, audit_book, job_local_idx) -> (pmf, ceiling). returns losses, held, ceil share"""
    L=[];H=[];C=[]
    for si,ji in S['books']:
        a=S['audit'][si]; obs=(1-S['target'][np.ix_(si,ji)]).sum(0).astype(int)
        pmf,ceil=fc(S,a,ji); pmf=np.clip(pmf,0,None); pmf/=pmf.sum(1,keepdims=True)
        L.append(-np.log(np.maximum(pmf[np.arange(len(ji)),obs],1e-12)).mean()); H.append(obs.sum()<=ceil); C.append(min(ceil,400)/400)
    return np.mean(L),np.mean(H),np.mean(C)

def fc_rival(name):
    def f(S,a,ji):
        r=getattr(S['R'],name)(a,None,[None]*len(ji)); return r['count_pmf'],r['total_ceiling_95']
    return f
def fc_model(**over):
    def f(S,a,ji):
        h=dict(S['p']['hyper']); h.update(over); n,J=a.shape; counts=(n-a.sum(0)).astype(int)
        pmf,pooled,_=m.job_pmfs(counts,n,S['p']['d_known_loo'],S['du'][ji],h)
        tot=m.total_distribution(pmf,pooled,n,J,h); return pmf,float(np.searchsorted(np.cumsum(tot),h['level']-1e-12))
    return f
def table(Ss, cfgs):
    for name,fc in cfgs:
        r=np.array([run(S,fc) for S in Ss]); print('%-46s loss %.3f  held %.3f  ceil %.3f   per-seed %s'%(name,*r.mean(0),np.round(r[:,0],2)))
