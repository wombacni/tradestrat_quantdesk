"""Team E exploratory. Data cut at 2021-12-31 on load. No Cboe-hold files, no pysystemtrade prices."""
import pandas as pd,numpy as np,json
B='<repo>/data/store/ext/';T='<teams>/E_vol_carry/'
END='2021-12-31'
d=pd.read_parquet(B+'etf_daily/clean/daily.parquet',columns=['adj_close','ticker']).sort_index().loc[:END]
v=pd.read_parquet(B+'vol_etps/clean/etps.parquet',columns=['adj_close','ticker']).sort_index().loc[:END]
P=d[d.ticker.isin('SPY PBP XYLD IEF FXA FXE FXY FXB FXC FXF'.split())].reset_index().pivot(index='date',columns='ticker',values='adj_close')
P.columns=P.columns.astype(str)
P=P.join(v[v.ticker.isin(['VIXY','SVXY'])].reset_index().pivot(index='date',columns='ticker',values='adj_close'))
R=P.pct_change(fill_method=None)
f=pd.read_parquet(B+'fx_rates/clean/fred.parquet').sort_index().loc[:END]
s=lambda n:f[f.series==n].value
rf=(s('DTB3')/100/252).reindex(R.index,method='ffill').shift(1)
def nw(y,X,L):
    X=np.column_stack([np.ones(len(y)),X]);b=np.linalg.lstsq(X,y,rcond=None)[0];u=(y-X@b)[:,None]*X
    S=u.T@u
    for l in range(1,L+1):
        G=u[l:].T@u[:-l];S+=(1-l/(L+1))*(G+G.T)
    I=np.linalg.inv(X.T@X);return b,b/np.sqrt(np.diag(I@S@I))
dd=lambda r:float(((1+r).cumprod()/(1+r).cumprod().cummax().clip(lower=1)-1).min())
mon=lambda r:(1+r).resample('ME').prod()-1
def boot(e,n=2000,b=21,seed=7):
    g=np.random.default_rng(seed);e=e.values;N=len(e);o=[]
    for _ in range(n):
        st=g.random(N)<1/b;st[0]=True;ix=np.where(st)[0];start=g.integers(0,N,len(ix))
        k=np.cumsum(st)-1;x=e[(start[k]+np.arange(N)-ix[k])%N];o.append(x.mean()/x.std()*252**.5)
    return np.percentile(o,[2.5,97.5]).round(2).tolist()
rows=[];OUT={}
def stat(name,r,per,save=True):
    r=r.loc[per[0]:per[1]].dropna();q=rf.reindex(r.index);spy=R.SPY.reindex(r.index);e=r-q;m=(mon(r)-mon(q));ms=mon(spy)-mon(q)
    b,t=nw(m.values,ms.values,3)
    x=dict(series=name,period=f'{r.index[0].date()}..{r.index[-1].date()}',sharpe=e.mean()/e.std()*252**.5,ci=boot(e),cagr=(1+r).prod()**(252/len(r))-1,vol=r.std()*252**.5,maxdd=dd(r),beta=b[1],alpha_pa=b[0]*12,alpha_t=t[0],worst_day=r.min(),worst_day_date=str(r.idxmin().date()),worst_month=mon(r).min(),skew_m=m.skew(),spy_sharpe=(spy-q).mean()/(spy-q).std()*252**.5,blend_maxdd=dd(b[1]*spy+(1-b[1])*q))
    x={k:(round(z,4) if isinstance(z,float) else z) for k,z in x.items()};rows.append(x);return x
# 1 VRP
for n in ['PBP','XYLD']:
    st=str(R[n].first_valid_index().date())
    for per in [(st,END),(st,'2012-12-31'),('2013-07-01','2017-12-31'),('2018-01-01',END)]:
        if per[1]>st and per[0]>=st: stat(n,R[n],per)
stat('PBP fee added back 0.75pa (upper)',R.PBP+.0075/252,('2008-01-01',END));stat('SPY',R.SPY,('2008-01-01',END))
W={'2008':('2008-09-01','2009-03-09'),'Feb2018':('2018-02-01','2018-02-28'),'Mar2020':('2020-02-19','2020-03-23'),'rebound2020':('2020-03-24','2020-08-31')}
cr={w:{n:round(float((1+R[n].loc[a:b]).prod()-1),4) for n in ['PBP','XYLD','SPY','VIXY','SVXY'] if R[n].loc[a:b].notna().all()} for w,(a,b) in W.items()}
# VRP measured: VIX^2 vs next 21d realised variance of SPY
vix=s('VIXCLS').reindex(R.index);rv=(np.log1p(R.SPY)**2).rolling(21).sum().shift(-21)*252/21*1e4
X=pd.DataFrame(dict(iv=vix**2,rv=rv)).dropna().iloc[::21]
vr={}
for a,b in [('1993','2007'),('2008','2012'),('2013','2017'),('2018','2021')]:
    x=X.loc[a:b];g=x.iv-x.rv;vr[a+'-'+b]=dict(n=len(x),mean_spread_varpts=round(g.mean(),1),t=round(g.mean()/g.std()*len(g)**.5,2),median=round(g.median(),1),share_pos=round((g>0).mean(),2),vol_pts=round((x.iv**.5-x.rv**.5).mean(),2),worst=round(g.min(),0))
# 2 VIX roll; weight set at close t from ratio(t-1) (lag 1), earns t+1
ratio=(s('VIXCLS')/s('VXVCLS')).reindex(R.index).ffill(limit=3)
on=(ratio.shift(1)<1).astype(float)
def port(w,r,cost,borrow):
    w=w.where(r.shift(-1).notna(),0);h=w.shift(1).fillna(0);to=(w-h*(1+r.fillna(0))).abs().shift(1).fillna(0)
    return h*r.fillna(0)+(1-h.clip(lower=0))*rf-to*cost+h.clip(upper=0)*borrow/252   # no interest on short proceeds
per=('2011-01-05',END);VX={}
for nm,w in [('VIXY short 5% always',-.05+0*on),('VIXY short 5% if VIX<VIX3M',-.05*on)]:
    for lab,c,bo in [('gross',0,0),('net',.0005,.03),('net 2x',.001,.06)]: VX[nm+' '+lab]=port(w,R.VIXY,c,bo)
sw=pd.Series(np.where(R.index<'2018-02-27',.05,.10),R.index)
VX['SVXY equal exposure if VIX<VIX3M net']=port(sw*on,R.SVXY,.0005,0)
for k,r in VX.items(): stat(k,r,per if 'VIXY' in k and 'SVXY' not in k else ('2011-10-05',END))
for a in [('2011-01-05','2017-12-31'),('2018-01-01',END)]: stat('VIXY short 5% if VIX<VIX3M net',VX['VIXY short 5% if VIX<VIX3M net'],a)
stat('SVXY buy-hold -1x',R.SVXY,('2011-10-05','2018-02-27'));stat('SVXY buy-hold -0.5x',R.SVXY,('2018-02-28',END))
feb={n:{str(k.date()):round(x,3) for k,x in R[n].loc['2018-02-02':'2018-02-07'].items()} for n in ['VIXY','SVXY']}
feb['signal_on']={str(k.date()):x for k,x in on.loc['2018-02-02':'2018-02-07'].items()}
# 3 carry
ecb=pd.read_parquet(B+'fx_rates/clean/ecb_eur.parquet').loc['1999':END]
cc=dict(AUD='AU',CAD='CA',CHF='CH',EUR='EZ',GBP='GB',JPY='JP',NOK='NO',NZD='NZ',SEK='SE');ecb['EUR']=1.
fx=pd.DataFrame({c:ecb.USD/ecb[c] for c in cc})
def rate(c):
    q=f[f.series==f'IR3TIB01{c}M156N'];return pd.Series(q.value.values,pd.DatetimeIndex(q.available)).groupby(level=0).last()
rt=pd.DataFrame({k:rate(z).reindex(fx.index,method='ffill') for k,z in cc.items()});us=rate('US').reindex(fx.index,method='ffill')
def carry(ret,diff,n,cost):
    me=pd.Series(ret.index,ret.index).groupby(ret.index.to_period('M')).max();sig=diff.shift(1).loc[me];rk=sig.rank(axis=1)
    k=sig.notna().sum(axis=1);w=((rk.gt(k-n,axis=0)).astype(float)-(rk.le(n)).astype(float))/n*.5
    w=w.where(sig.notna().all(axis=1),0) ;W=w.reindex(ret.index).ffill().fillna(0);h=W.shift(1).fillna(0)
    return (h*ret.fillna(0)).sum(axis=1)-W.diff().abs().sum(axis=1).shift(1).fillna(0)*cost,h
fr=fx.pct_change(fill_method=None)+(rt.shift(1).sub(us.shift(1),axis=0))/100/252
diff=rt.sub(us,axis=0);x,h=carry(fr,diff,3,.0005)
C1=x.reindex(R.index).fillna(0)+rf
stat('FX carry G10 3x3 spot+rates net',C1,('2002-07-01',END));stat('FX carry G10 3x3 spot+rates net',C1,('2010-01-01',END))
et=dict(FXA='AUD',FXE='EUR',FXY='JPY',FXB='GBP',FXC='CAD',FXF='CHF')
de=pd.DataFrame({e:diff[c].reindex(R.index,method='ffill') for e,c in et.items()})
x,h=carry(R[list(et)],de,2,.0005);C2=x+rf+h.clip(upper=0).sum(axis=1)*.005/252-h.clip(lower=0).sum(axis=1)*rf
stat('FX carry 6 currency ETFs 2x2 net',C2,('2007-03-01',END))
sl=(s('DGS10')-s('DTB3')).reindex(R.index).ffill();w=(sl.shift(1)>0).astype(float)
C3=port(w,R.IEF,.0002,0);stat('IEF if 10y-3m>0 net',C3,('2002-08-01',END));stat('IEF buy-hold',R.IEF,('2002-08-01',END))
df=pd.DataFrame(rows);pd.set_option('display.width',300,'display.max_columns',40);print(df.to_string())
print(json.dumps(dict(crash=cr,vrp=vr,feb2018=feb,share_on=float(on.loc['2011':].mean())),indent=0))
df.to_csv(T+'all_results.csv',index=False)
json.dump(dict(crash=cr,vrp=vr,feb=feb),open(T+'extra.json','w'),indent=1)
df[['series','sharpe','maxdd','beta','alpha_t','period']].to_csv(T+'chart_vrp.csv',index=False)
eq=pd.DataFrame({'SPY':R.SPY,'T-bill':rf,'PBP buy-write ETF':R.PBP,'XYLD buy-write ETF':R.XYLD,'VIXY short 5% contango net':VX['VIXY short 5% if VIX<VIX3M net'].loc['2011-01-05':],'SVXY buy-hold':R.SVXY,'FX carry G10 net':C1}).loc['2008-01-01':]
E=eq.apply(mon).where(eq.resample('ME').count()>10);E=(1+E).cumprod();E.index.name='date'
E.reset_index().melt('date',var_name='series',value_name='equity').dropna().to_csv(T+'chart_vrp_equity.csv',index=False)
