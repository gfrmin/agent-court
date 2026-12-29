from dev import *
# 1. is difficulty predictable beforehand?  dev part only: 87 systems x 200 jobs (leave-one-out R2)
kj=[by_id[ids[j]] for j in tj]; y=F.job_difficulty(M[np.ix_(ts[:-NEW],tj)].astype(float))
for top in (5,10,30):
  for ridge in (3,30,300,3000):
    p=F.fit(M[np.ix_(ts[:-NEW],tj)],kj,jobs,dict(F.HYPER,top=top,ridge=ridge)); print('top',top,'ridge',ridge,'loo r2 %.3f'%p['loo_r2'])
repos=sorted({j['repo'] for j in kj}); X=np.array([[j['repo']==r for r in repos] for j in kj],float)
# repo-only LOO: mean of others in repo, shrunk
for sh in (2,5,20):
    pred=np.array([ (y[(X@X[i]>0)].sum()-y[i]+sh*(y.sum()-y[i])/(len(y)-1))/((X@X[i]>0).sum()-1+sh) for i in range(len(y))])
    print('repo only shrink',sh,'loo r2 %.3f'%(1-((y-pred)**2).sum()/((y-y.mean())**2).sum()))
nb_=None
Ss=[prep(s) for s in range(5)]
def fc_blend(tau0, eps=0.05, w_feat=False, **over):
    def f(S,a,ji):
        h=dict(S['p']['hyper']); h.update(over); h['eps']=eps; n,J=a.shape; counts=(n-a.sum(0)).astype(int)
        r=S['R'].hard_jobs(a,None,[None]*len(ji)); prior=r['count_pmf'][0]
        K=m.count_kernel(n,eps); hist=K[counts].sum(0)
        pooled=(hist+tau0*prior)/(J+tau0)
        if w_feat:
            z=(S['du'][ji][:,None]-S['p']['d_known_loo'][None])/h['band']; W=np.exp(-0.5*z*z)
            pmf=(W@K[counts]+h['tau1']*pooled[None])/(W.sum(1,keepdims=True)+h['tau1'])
        else: pmf=np.tile(pooled[None],(len(ji),1))
        tot=m.total_distribution(pmf,pooled,n,J,h); return pmf,float(np.searchsorted(np.cumsum(tot),h['level']-1e-12))
    return f
cfgs=[('hard_jobs',fc_rival('hard_jobs'))]
for tau0 in (30,100,300,1000):
    for eps in (0.0,0.05,0.1): cfgs.append(('blend tau0 %d eps %.2f'%(tau0,eps),fc_blend(tau0,eps)))
cfgs.append(('blend 100 + feat band .8 tau1 40',fc_blend(100,0.05,True,band=0.8,tau1=40)))
cfgs.append(('blend 100 gamma0',fc_blend(100,0.05,gamma=0.0)))
cfgs.append(('blend 100 level .93',fc_blend(100,0.05,level=0.93)))
table(Ss,cfgs)
