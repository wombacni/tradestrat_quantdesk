import pandas as pd,numpy as np,sys,os,json
R='<repo>';sys.dont_write_bytecode=True
r=pd.read_csv(R+'/history/snapshots/local-2026-12-22/orb_dax_futures/returns.csv',parse_dates=['date']).set_index('date')
dx=pd.concat([pd.read_parquet(f'{R}/data/store/intraday/_iGDAXI/{y}.parquet') for y in range(2016,2027)]).close.groupby(lambda i:i.normalize()).last()
r['dax']=dx.reindex(r.index).ffill(); r['x']=r.ret-r.rf
for nm,k in(('dev',r.holdout==0),('2024+',r.holdout==1)):
    z=r[k];tr=z[z.exposure.abs()>1e-9];print(nm,'days',len(z),'trades',len(tr),'per yr',len(tr)/len(z)*252,'exposure med',tr.exposure.abs().median())
    n=(tr.ret-tr.rf*0);c=1.5/tr.dax*tr.exposure.abs();g=n+c
    print(' net bp/trade',n.mean()*1e4,'cost bp',c.mean()*1e4,'gross bp',g.mean()*1e4,'gross pts',(g*tr.dax).mean(),'t gross',g.mean()/g.std()*len(g)**.5,'cost share of gross',c.mean()/g.mean())
    S=lambda pts:(lambda y:y.mean()/y.std()*252**.5)(z.x+(1.5-pts)/z.dax*z.exposure.abs())
    print(' sharpe by round-trip pts',{p:round(S(p),2) for p in(0,1,1.5,1.7,2,2.2,2.5,3,3.2,4,4.5,5,6)})
    print(' sharpe by yr',{y:round(float(v.mean()/v.std()*252**.5),2) for y,v in z.x.groupby(z.index.year)})
