from common import *
ff=pd.read_parquet(P+'data/store/ext/french/daily.parquet')
q=pd.read_parquet(P+'data/store/ext/aqr/clean/quality_minus_junk_factors_daily__qmj_factors.parquet'); print([x for x in q.series.unique() if 'US' in x.upper()])
f=ff.copy(); f['qmj']=q[q.series=='USA'].value; f['qqq']=QQQ-ff.rf; f['spy']=SPY-ff.rf
SP={'bench_only_SPY':['spy'],'QQQ':['qqq'],'QQQ+MOM':['qqq','mom'],'QQQ+MOM+SMB+HML+RMW+CMA':['qqq','mom','smb','hml','rmw','cma'],'FF5+MOM':['mkt_rf','smb','hml','rmw','cma','mom'],'MKT+SMB+HML+MOM+QMJ':['mkt_rf','smb','hml','mom','qmj']}
R=[]
for i in IDS:
    d=load(i)
    for w,(a,z) in {'full':(None,None),'pre2022':(None,'2021'),'2022on':('2022',None)}.items():
        for n,c in SP.items():
            if n.startswith('QQQ') and i not in('mom_rot_ndx100','portfolio_core'): continue
            j=d[['ex']].join(f[c]).dropna()[a:z]; b,t,rv,r2=nw(j.ex.values,j[c].values)
            R.append({'id':i,'window':w,'model':n,'alpha':b[0]*ANN,'t':t[0],'resid_vol':rv,'AR':b[0]*ANN/rv,'r2':r2,'end':j.index[-1].date(),**{k:round(x,2) for k,x in zip(c,b[1:])}, **{'t_'+k:round(x,1) for k,x in zip(c,t[1:])}})
r=pd.DataFrame(R); r.to_csv(OUT+'factors.csv',index=False); print(r.drop(columns=[c for c in r if c.startswith('t_')]).round(3).to_string())
