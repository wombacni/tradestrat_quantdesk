import runpy,io,contextlib
with contextlib.redirect_stdout(io.StringIO()): g=runpy.run_path('<teams>/E_vol_carry/run_e.py')
R,rf,VX,C1,W,on,nw,mon,dd=[g[k] for k in 'R rf VX C1 W on nw mon dd'.split()]
print('blend of equal beta in crash windows')
for n,b,per in [('PBP',.6745,'2008'),('XYLD',.8272,'2013-07')]:
  for w,(a,z) in W.items():
    if a<per: continue
    r=R[n].loc[a:z]
    if r.isna().any(): continue
    print(n,w,round((1+r).prod()-1,3),'blend',round((1+(b*R.SPY+(1-b)*rf).loc[a:z]).prod()-1,3))
# XYLD on PBP-comparable daily beta check and regression on monthly alpha CI
import numpy as np
for n,a in [('PBP','2008-01-01'),('XYLD','2013-07-01')]:
  y=(mon(R[n].loc[a:])-mon(rf.loc[a:])).values;x=(mon(R.SPY.loc[a:])-mon(rf.loc[a:])).values
  b,t=nw(y,x,3);se=b[0]*12/t[0];print(n,'alpha pa',b[0]*12,'95%',b[0]*12-1.96*se,b[0]*12+1.96*se)
k='VIXY short 5% if VIX<VIX3M net'
r=VX[k].loc['2011-01-05':];e=r-rf.reindex(r.index);print('ann excess',e.mean()*252,'corr SPY m',np.corrcoef(mon(r),mon(R.SPY.loc['2011-01-05':]))[0,1])
print('feb18 month',mon(r).loc['2018-02'],'mar20',mon(r).loc['2020-03']);h=-.05*on
print('VIXY max 1d',R.VIXY.max(),R.VIXY.idxmax(),'while on lag',(R.VIXY*on.shift(1)).max())
print('SVXY Feb5-6',(1+R.SVXY.loc['2018-02-05':'2018-02-06']).prod()-1)
