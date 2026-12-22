"""EXPLORATORY description of published portfolios (not a tradable backtest). Data cut at 2021-12-31.
Portfolios are gross, lag 0, include small stocks; the short leg would need borrow."""
import re, numpy as np, pandas as pd
b='<repo>/data/store/ext/'
out='<teams>/G_scan/'
S,E='2005-01-31','2021-12-31'
def cut(d): d=d.copy(); d['date']=pd.to_datetime(d['date']); return d[(d.date>=S)&(d.date<=E)]
sr=lambda x: x.mean()/x.std()*12**.5
tt=lambda x: x.mean()/x.std()*len(x)**.5
rd=lambda f: pd.read_parquet(b+f+'.parquet')
# --- 1. JKP themes, long-short (theme = average factor of the cluster)
th=cut(rd('jkp/clean/usa_all_themes_monthly_vw_cap')).pivot(index='date',columns='name',values='ret')
nf=cut(rd('jkp/clean/usa_all_themes_monthly_vw_cap')).groupby('name').n_factors.max()
mk=cut(rd('jkp/clean/usa_mkt_monthly_vw_cap')).set_index('date').ret
fac=cut(rd('jkp/clean/usa_all_factors_monthly_vw_cap'))
LS=fac.pivot(index='date',columns='name',values='ret'); direc=fac.groupby('name').direction.first()
P=cut(rd('jkp/clean/portfolios__usa_all_factors_monthly_vw_cap')).pivot(index='date',columns=['name','pf'],values='ret')
# consistency: LS = direction*(pf3-pf1)
chk=max((LS[n]-direc[n]*(P[n][3]-P[n][1])).abs().max() for n in LS if n in P); print('max |LS - rebuilt|',chk)
long=pd.DataFrame({n:P[n][3 if direc[n]>0 else 1] for n in LS})
# factor -> theme by highest correlation is a guess; use documentation table if present
print('mkt excess? mean',mk.mean()*12,'n months',len(mk))
long.sub(mk,axis=0).to_pickle(out+'_long.pkl'); LS.to_pickle(out+'_ls.pkl')
rows=[dict(theme=t,n_factors=int(nf[t]),ls_ret_pa=th[t].mean()*12,sharpe_ls=sr(th[t]),t_ls=tt(th[t])) for t in th]
T=pd.DataFrame(rows).set_index('theme'); print(T.round(3).to_string())
# --- 2. OSAP value-weighted deciles
d=cut(rd('osap/clean/ports_decilesvw')); doc=rd('osap/clean/signaldoc').set_index('Acronym'); doc=doc[doc['Cat.Signal']=='Predictor']
W=d.pivot(index='date',columns=['signalname','port'],values='ret')
import sys; sys.path.insert(0,'<repo>/scripts/nl/data'); sys.dont_write_bytecode=True
ff=pd.concat([pd.read_parquet(b+'french/clean/f-f_research_data_factors__factors_monthly.parquet')]); print(ff.head(2))
ff.to_pickle(out+'_ff.pkl'); W.to_pickle(out+'_osap.pkl')
# --- 3. recover factor -> theme membership: the theme return is the equal average of its factors (exact least squares)
A=LS.fillna(0).values; mem={}
for t in th:
    w=np.linalg.lstsq(A,th[t].values,rcond=None)[0]; sel=[n for n,x in zip(LS.columns,w) if x>0.5/nf[t]]
    err=(LS[sel].mean(axis=1)-th[t]).abs().max(); mem[t]=sel; print(t,len(sel),int(nf[t]),'max err %.1e'%err)
assert sum(map(len,mem.values()))==len({x for v in mem.values() for x in v})
L=long.sub(mk,axis=0)
def alpha(y,x):
    X=np.c_[np.ones(len(x)),x]; bb=np.linalg.lstsq(X,y,rcond=None)[0]; e=y-X@bb; n=len(y); Z=X*e.values[:,None]
    Sg=Z.T@Z
    for l in range(1,7): G=Z[l:].T@Z[:-l]; Sg+=(1-l/7)*(G+G.T)
    iX=np.linalg.inv(X.T@X); V=iX@Sg@iX; return bb[0]*12, bb[0]/V[0,0]**.5, bb[1]
res=[]
for t in th:
    x=L[mem[t]].mean(axis=1); a,ta,be=alpha(x+mk,mk)
    ind=[sr(LS[n]) for n in mem[t]]
    res.append(dict(theme=t,n_factors=int(nf[t]),sharpe_2005_2021_longshort=sr(th[t]),sharpe_long_only_excess_mkt=sr(x),
      t_longshort=tt(th[t]),t_long_only_excess=tt(x),longshort_pct_pa=th[t].mean()*1200,long_only_excess_pct_pa=x.mean()*1200,
      long_alpha_pct_pa=a*100,long_alpha_t_nw=ta,long_beta=be,median_single_factor_sharpe=np.median(ind)))
R=pd.DataFrame(res).sort_values('sharpe_2005_2021_longshort',ascending=False).round(3)
R.insert(1,'source','JKP US vw_cap, long leg = top tercile'); R.to_csv(out+'chart_factor_themes.csv',index=False); print(R.drop(columns='source').to_string())
print('avg theme LS SR',sr(th.mean(axis=1)),'| themes with |t|>=2:',int((R.t_longshort>=2).sum()),'long:',int((R.t_long_only_excess>=2).sum()),
 '| single factors LS t>=2:',int((LS.apply(tt)>=2).sum()),'of',LS.shape[1],'median SR',LS.apply(sr).median().round(3))
print('long legs t>=2',int((L.apply(tt)>=2).sum()),'median active SR',L.apply(sr).median().round(3))
# --- 4. OSAP vw deciles, all predictors; long leg = port with the higher expected return ('10' after OSAP signing), market = French raw market
f=ff.pivot(columns='series',values='value'); f.index=pd.to_datetime(f.index); m=(f['Mkt-RF']+f['RF']).loc[S:E]; print(W.shape,(W.index==m.index).all())
ls=W.xs('LS',axis=1,level='port'); lo=W.xs('10',axis=1,level='port'); s1=W.xs('01',axis=1,level='port')
print('LS==10-01',np.nanmax(((lo-s1)-ls).abs().values))
ok=[n for n in ls if n in doc.index and ls[n].notna().sum()>=180 and n in lo and lo[n].notna().sum()>=180]
o=pd.DataFrame({'cat':doc.loc[ok,'Cat.Data'],'yr':doc.loc[ok,'Year'],'sr_ls':[sr(ls[n].dropna()) for n in ok],'t_ls':[tt(ls[n].dropna()) for n in ok],
 'sr_lo':[sr((lo[n]-m).dropna()) for n in ok],'t_lo':[tt((lo[n]-m).dropna()) for n in ok]},index=ok)
g=o.groupby('cat').agg(n_factors=('sr_ls','size'),median_sharpe_ls=('sr_ls','median'),share_ls_t2=('t_ls',lambda x:(x>=2).mean()),median_sharpe_long_vs_mkt=('sr_lo','median'),share_long_t2=('t_lo',lambda x:(x>=2).mean()))
for c in g.index:
    ii=o.index[o.cat==c]; g.loc[c,'sharpe_avg_ls']=sr(ls[ii].mean(axis=1)); g.loc[c,'sharpe_avg_long_vs_mkt']=sr(lo[ii].mean(axis=1)-m)
g=g.round(3); g.to_csv(out+'chart_osap_categories.csv'); print(g.to_string()); print('OSAP all n',len(o),o[['sr_ls','sr_lo']].median(),'share t2',(o.t_ls>=2).mean(),(o.t_lo>=2).mean())
print('variants looked at: 13 themes x 2 legs (JKP) +',len(g),'categories x 2 legs (OSAP); one window, one weighting each')
