from dev import *
t=time.time(); Ss=[prep(s) for s in range(5)]; print('prep',time.time()-t, 'loo r2',[round(float(S['p']['loo_r2']),3) for S in Ss])
cfgs=[('independence',fc_rival('independence')),('hard_jobs',fc_rival('hard_jobs')),
 ('hist only (band inf, eps0)',fc_model(band=1e6,eps=0.0,tau1=0.0)),
 ('hist eps.05',fc_model(band=1e6,eps=0.05,tau1=0.0)),
 ('hist eps.1',fc_model(band=1e6,eps=0.1,tau1=0.0)),
 ('default',fc_model())]
for band in (0.3,0.5,0.8,1.2):
    for tau1 in (5,15,40): cfgs.append(('band %.1f tau1 %d'%(band,tau1),fc_model(band=band,tau1=tau1)))
table(Ss,cfgs)
