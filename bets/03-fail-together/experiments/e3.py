# final-design check on the inner split (same books as e1/e2), plus the id-number feature check
import sys, re; sys.path.insert(0,'/home/user/agent-court/bets/03-fail-together/experiments')
from dev import *
sys.path.insert(0,'/home/user/agent-court/bets/03-fail-together/catmodel'); import importlib.util
def imp(name,path):
    s=importlib.util.spec_from_file_location(name,path); mod=importlib.util.module_from_spec(s); s.loader.exec_module(mod); return mod
NM=imp('nm','/home/user/agent-court/bets/03-fail-together/catmodel/model.py'); NF=imp('nf','/home/user/agent-court/bets/03-fail-together/catmodel/fit.py')
# id number: does the issue number (rank within repository) predict difficulty?  dev part only
kj=[by_id[ids[j]] for j in tj]; y=F.job_difficulty(M[np.ix_(ts[:-NEW],tj)].astype(float))
num=np.array([int(re.findall(r'(\d+)$',j['id'])[0]) for j in kj],float); rk=np.zeros(len(kj))
for r in {j['repo'] for j in kj}:
    ix=[i for i,j in enumerate(kj) if j['repo']==r]; rk[ix]=(np.argsort(np.argsort(num[ix]))+0.5)/len(ix)
print('corr(difficulty, within-repo rank of issue number) %.3f ; corr with log statement length %.3f'%(np.corrcoef(y,rk)[0,1], np.corrcoef(y,[np.log(len(j['statement'])) for j in kj])[0,1]))
Ss=[prep(s) for s in range(5)]
for S in Ss:
    p=NF.fit(M[np.ix_(tr_s,S['kn'])]); p['hyper']=dict(NF.HYPER); S['np']=p
def fc_new(**over):
    def f(S,a,ji):
        p=dict(S['np']); p['hyper']=dict(p['hyper'],**over); NM._P=p; r=NM.forecast(a,None,[None]*len(ji)); return r['count_pmf'],r['total_ceiling_95']
    return f
table(Ss,[('independence',fc_rival('independence')),('hard_jobs',fc_rival('hard_jobs')),('three_scenarios',fc_rival('three_scenarios')),
  ('MODEL as frozen (tau0 300 eps .1)',fc_new()),('histogram alone (tau0 2)',fc_new(tau0=2.0)),('prior alone (tau0 1e9)',fc_new(tau0=1e9))])
