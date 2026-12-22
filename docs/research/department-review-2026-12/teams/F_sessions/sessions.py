"""Team F: time-of-day / calendar structure. EXPLORATORY, all data cut at 2021-12-31 on load."""
import json, numpy as np, pandas as pd
R='<repo>/data/store/'; END='2021-12-31'
OUT='<teams>/F_sessions/'
rfr=pd.read_csv(R+'ext/fx_rates/raw/fred/DTB3.csv'); rfr.columns=['d','v']; rfr=pd.to_numeric(rfr.set_index(pd.to_datetime(rfr.d)).v,errors='coerce').ffill()
def load(t):
    d=pd.read_parquet(R+f'daily/{t}.parquet'); d.index=pd.to_datetime(d.index); d=d.loc[:END]
    d=d[(d[['open','high','low','close']]>0).all(axis=1)].copy()
    d['cc']=d.close/d.close.shift(1)-1; d['on']=d.open/d.close.shift(1)-1; d['id']=d.close/d.open-1
    gap=d.index.to_series().diff().dt.days.fillna(1)
    d['rf']=rfr.reindex(d.index,method='ffill').shift(1).fillna(0)/100/360*gap
    rng=(d.high-d.low); d['ibs']=((d.close-d.low)/rng).where(rng>0)
    return d.iloc[1:]
EQ=['SPY','QQQ','IWM','DIA']; SEC=['XLK','XLF','XLE','XLV','XLI','XLP','XLY','XLU','XLB']
LIQ={'SPY','QQQ','IWM','DIA','TLT','GLD'}; cost=lambda a:2e-4 if a in LIQ else (1.25e-4 if a=='_iGDAXI' else 5e-4)  # per side
PER={'2000-2009':('2000','2009'),'2010-2021':('2010','2021'),'2016-2021':('2016','2021')}
def nw(x,lag=5):
    x=np.asarray(x,float); x=x[~np.isnan(x)]; n=len(x); u=x-x.mean(); s=u@u/n
    for l in range(1,lag+1): s+=2*(1-l/(lag+1))*(u[l:]@u[:-l])/n
    return x.mean()/np.sqrt(s/n)
def ols(y,X,lag=5):
    X=np.column_stack([np.ones(len(y)),X]); b=np.linalg.lstsq(X,y,rcond=None)[0]; u=y-X@b; Z=X*u[:,None]; S=Z.T@Z
    for l in range(1,lag+1): G=Z[l:].T@Z[:-l]; S+=(1-l/(lag+1))*(G+G.T)
    XI=np.linalg.inv(X.T@X); V=XI@S@XI; return b,b/np.sqrt(np.diag(V)),1-u.var()/y.var()
sh=lambda x:np.nanmean(x)/np.nanstd(x,ddof=1)*252**.5
from math import erfc
pval=lambda t:erfc(abs(t)/2**.5)
D={a:load(a) for a in EQ+SEC+['TLT','GLD','EFA','EEM','_iGDAXI']}
for a in D: assert D[a].index.max()<=pd.Timestamp(END)
tests=[]   # everything looked at
# ---------- 1 decomposition
rows=[];net=[]
for a,d in D.items():
    for p,(s,e) in list(PER.items())[:2]:
        x=d.loc[s:e]
        if len(x)<700: continue
        for k,c in [('overnight','on'),('intraday','id'),('close_to_close','cc')]:
            ex=x[c]-(x.rf if c!='id' else 0)
            rows.append((a.strip('_'),k,round(x[c].mean()*252,5),round(sh(ex),3),p))
        n=x.on-x.rf-2*cost(a); exc=x.cc-x.rf
        net.append(dict(asset=a,period=p,on_gross=x.on.mean()*252,id_gross=x.id.mean()*252,on_excess_bp=(x.on-x.rf).mean()*1e4,breakeven_side_bp=(x.on-x.rf).mean()*1e4/2,cost_side_bp=cost(a)*1e4,net_ann_excess=n.mean()*252,net_sr=sh(n),sr_at_0p5bp=sh(x.on-x.rf-1e-4),bh_sr=sh(exc),t_on_minus_id=nw(x.on-x.id)))
        tests.append(dict(family='overnight_uncond',effect='overnight',asset=a,period=p,t=nw(n),net_sr=sh(n)))
pd.DataFrame(rows,columns=['asset','segment','ann_return','sharpe','period']).to_csv(OUT+'chart_sessions.csv',index=False)
N=pd.DataFrame(net); N.to_csv(OUT+'t_overnight_net.csv',index=False); print(N.round(3).to_string())
# ---------- minute bars
def mins(t):
    m=pd.concat([pd.read_parquet(R+f'intraday/{t}/{y}.parquet') for y in range(2013 if t=='_iGDAXI' else 2016,2022) if __import__('os').path.exists(R+f'intraday/{t}/{y}.parquet')]).loc[:END]
    assert m.index.max()<pd.Timestamp('2022-01-01'); return m
def grid(m,times):  # price known at time T = close of the last bar starting before T
    out={}
    day=m.index.normalize(); mn=m.index.hour*60+m.index.minute
    for T in times:
        k=mn<T; out[T]=m.close[k].groupby(day[k]).last().where(m.close[k].groupby(day[k]).apply(lambda s:s.index[-1].hour*60+s.index[-1].minute)>=T-3)
    return pd.DataFrame(out)
M={t:mins(t) for t in ['SPY','QQQ','_iGDAXI']}
vix=pd.read_parquet(R+'ext/cboe_indices/clean/indices.parquet'); print(vix.head(2).to_string())
v=vix[vix.symbol=='VIX'].close.sort_index().loc[:END]; assert len(v)>5000
v=v[~v.index.duplicated()]
# ---------- 1b conditional overnight and IBS legs
cond=[];ibs=[]
sig1549={}
for a in ['SPY','QQQ']:
    m=M[a]; mn=m.index.hour*60+m.index.minute; k=mn<15*60+49; day=m.index.normalize(); g=m[k].groupby(day[k]); full=m.groupby(day).size()>=380
    hi,lo,px=g.high.max(),g.low.min(),g.close.last(); pc=D[a].close_raw.shift(1).reindex(px.index)
    sig1549[a]=pd.DataFrame({'down':px/pc-1<0,'ibs':(px-lo)/(hi-lo)<.2})[full]
for a in EQ:
    d=D[a]; vv=v.reindex(d.index,method='ffill'); hv=vv>vv.rolling(252).median()
    S={'down_day':d.cc<0,'high_vix':hv,'low_ibs':d.ibs<.2}
    fw=pd.DataFrame({'on':(d.on-d.rf).shift(-1),'id':d.id.shift(-1),'cc':(d.cc-d.rf).shift(-1)})
    for nm,s in S.items():
        s=s.astype(bool)
        for tm,ss in [('same_close_impossible',s),('lag1',s.shift(1,fill_value=False))]:
            for p in ['2000-2009','2010-2021']:
                f=fw.loc[slice(*PER[p])].dropna(); q=ss.reindex(f.index); y=f.on[q]; n=(y-2*cost(a)).reindex(f.index).fillna(0)
                b,t,_=ols(f.on.values,q.astype(float).values)
                cond.append(dict(asset=a,cond=nm,timing=tm,period=p,n=int(q.sum()),on_bp=y.mean()*1e4,other_bp=f.on[~q].mean()*1e4,t_diff=t[1],t_net=nw(n),net_sr=sh(n)))
                tests.append(dict(family='overnight_cond_'+tm,effect=nm,asset=a,period=p,t=nw(n),t_diff=t[1],net_sr=sh(n)))
    T={'same_close_impossible':S['low_ibs'],'lag1':S['low_ibs'].shift(1,fill_value=False)}
    if a in sig1549:
        for nm,c in [('down_day','down'),('low_ibs','ibs')]:
            ss=sig1549[a][c].astype(bool); f=fw.reindex(ss.index).dropna(); q=ss.reindex(f.index); y=f.on[q]; n=(y-2*cost(a)).reindex(f.index).fillna(0); b,t,_=ols(f.on.values,q.astype(float).values)
            cond.append(dict(asset=a,cond=nm,timing='signal_1549',period='2016-2021',n=int(q.sum()),on_bp=y.mean()*1e4,other_bp=f.on[~q].mean()*1e4,t_diff=t[1],t_net=nw(n),net_sr=sh(n)))
            tests.append(dict(family='overnight_cond_1549',effect=nm,asset=a,period='2016-2021',t=nw(n),t_diff=t[1],net_sr=sh(n)))
        T['signal_1549']=sig1549[a].ibs
    for tm,ss in T.items():
        for p in (['2016-2021'] if tm=='signal_1549' else ['2000-2009','2010-2021']+(['2016-2021'] if a in sig1549 else [])):
            f=fw.loc[slice(*PER[p])].dropna(); f=f[f.index.isin(ss.index)]; q=ss.reindex(f.index).astype(bool); y=f[q]
            r=dict(asset=a,timing=tm,period=p,n=len(y))
            for k in y: r[k+'_bp']=y[k].mean()*1e4; r[k+'_t']=nw(y[k],0); r[k+'_uncond_bp']=f[k].mean()*1e4
            for k in ['on','cc','id']: 
                z=(y[k]-2*cost(a)).reindex(f.index).fillna(0); r[k+'_netSR']=sh(z)
            ibs.append(r)
            tests.append(dict(family='ibs_legs',effect='IBS<0.2 '+tm,asset=a,period=p,t=nw((y.cc-2*cost(a)).reindex(f.index).fillna(0)),net_sr=r['cc_netSR']))
C=pd.DataFrame(cond);I=pd.DataFrame(ibs);C.to_csv(OUT+'t_overnight_conditional.csv',index=False);I.to_csv(OUT+'t_ibs_legs.csv',index=False)
print(C.round(2).to_string());print(I.round(2).to_string())
# ---------- 2 intraday momentum
im=[]
for a,(o,c) in {'SPY':(570,960),'QQQ':(570,960),'_iGDAXI':(540,1050)}.items():
    g=grid(M[a],[o+30,c-60,c-30,c]); g['pc']=g[c].shift(1); day=M[a].index.normalize(); g['op']=M[a].open.groupby(day).first()
    if a!='_iGDAXI':  # dividend: prior close on raw basis; adjust with daily factor
        fac=(D[a].close/D[a].close_raw); g['pc']=g.pc*(fac.shift(1)/fac).reindex(g.index)
    g=g.dropna(); last=g[c]/g[c-30]-1
    P={'r1_from_prev_close':g[o+30]/g.pc-1,'r1_from_open':g[o+30]/g.op-1,'rest_of_day':g[c-30]/g.pc-1,'half_hour_before':g[c-30]/g[c-60]-1}
    P['agree_r1_r12']=(P['r1_from_prev_close'].apply(np.sign)+P['half_hour_before'].apply(np.sign))/2
    rt=2e-4 if a!='_iGDAXI' else 2.5e-4   # round trip: 1 bp a side for SPY/QQQ; 3 DAX points
    for k,x in P.items():
        b,t,r2=ols(last.values,x.values); s=np.sign(x) if k!='agree_r1_r12' else x.where(x.abs()==1,0)
        gr=s*last; n=gr-s.abs()*rt; n2=gr-s.abs()*2*rt; lo=(s.clip(lower=0)*last)
        im.append(dict(asset=a,first=str(g.index[0])[:10],predictor=k,n=len(g),beta=b[1],t_beta=t[1],R2_pct=r2*100,hit=(gr>0).sum()/(s!=0).sum(),gross_bp=gr[s!=0].mean()*1e4,t_gross=nw(gr),gross_sr=sh(gr),net_sr=sh(n),net_sr_double=sh(n2),t_net=nw(n),net_sr_ex2020=sh(n[n.index.year!=2020])))
        tests.append(dict(family='intraday_momentum',effect=k,asset=a,period='minute sample',t=nw(n),net_sr=sh(n)))
IM=pd.DataFrame(im);IM.to_csv(OUT+'t_intraday_momentum.csv',index=False);print(IM.round(3).to_string())
# ---------- 3 calendar
cal=R+'ext/calendars/clean/'
ev=pd.read_parquet(cal+'events.parquet'); ev['date']=pd.to_datetime(ev.date).astype('datetime64[ns]')
se=pd.read_parquet(cal+'nyse_sessions.parquet'); se.index=pd.to_datetime(se.date).astype('datetime64[ns]')
ex=pd.read_parquet(cal+'expiries.parquet'); opx=pd.DatetimeIndex(pd.to_datetime(ex[ex.kind=='MONTHLY_OPTIONS'].date).astype('datetime64[ns]')).normalize()
print(se[['session_of_month','sessions_to_month_end']].loc['2021-11-22':'2021-12-06'])
fo=ev[(ev.event=='FOMC_SCHEDULED')&(ev.date<=END)]; pcf=set(ev[ev.event=='FOMC_PRESSCONF'].date.dt.normalize()); 
if 'cancelled_on' in fo: fo=fo[fo.cancelled_on.isna()]
fomc=pd.DatetimeIndex(fo.date).normalize(); print('fomc n 2000-2021',((fomc>='2000')&(fomc<='2021-12-31')).sum())
evd=lambda n:pd.DatetimeIndex(ev[(ev.event==n)].date).normalize()
def masks(ix):
    s=se.reindex(ix); wk=ix.to_period('W-FRI'); ow=set(opx.to_period('W-FRI'))
    z={'turn_of_month_-1_+3':(s.sessions_to_month_end==s.sessions_to_month_end.min())|(s.session_of_month<=3),
       'fomc_day':ix.isin(fomc),'fomc_presser_day':ix.isin(list(pcf)),'cpi_day':ix.isin(evd('CPI')),'jobs_day':ix.isin(evd('EMPLOYMENT')),
       'opex_week':np.array([w in ow for w in wk])}
    for i,n in enumerate(['mon','tue','wed','thu','fri']): z[n]=ix.day_of_week==i
    return {k:pd.Series(np.asarray(m,bool),ix) for k,m in z.items()}
CA=[]
for a in EQ+['EFA','EEM']:
    d=D[a]; mk=masks(d.index)
    for k,m in mk.items():
        for p in ['2000-2009','2010-2021']:
            x=d.loc[slice(*PER[p])]; q=m.reindex(x.index); 
            if q.sum()<15 : continue
            e=x.cc-x.rf; pos=q.astype(float); tr=pos.diff().abs().fillna(pos)       # switches, charged one side each
            n=pos*e-(tr+0)*cost(a); b,t,_=ols(e.values,pos.values)
            CA.append(dict(effect=k,asset=a,period=p,mean_bp_per_day=e[q].mean()*1e4,other_bp=e[~q].mean()*1e4,t_mean=nw(e[q],0),t_stat=t[1],n=int(q.sum()),exposure=q.mean(),net_sharpe=sh(n),bh_sharpe=sh(e),t_net=nw(n)))
            tests.append(dict(family='calendar',effect=k,asset=a,period=p,t=nw(n),t_diff=t[1],net_sr=sh(n)))
CA=pd.DataFrame(CA)
# exact pre-FOMC windows with minute bars, and overnight leg on daily data
pf=[]
for a in EQ:
    d=D[a]
    for p in ['2000-2009','2010-2021']+(['2016-2021'] if a in M else []):
        x=d.loc[slice(*PER[p])]; q=x.index.isin(fomc); y=x.on-x.rf; b,t,_=ols(y.values,q.astype(float)); n=pd.Series(np.where(q,y-2*cost(a),0),x.index)
        pf.append(dict(window='prev close to open of FOMC day',asset=a,period=p,n=int(q.sum()),bp=y[q].mean()*1e4,other_bp=y[~q].mean()*1e4,t_mean=nw(y[q],0),t_diff=t[1],net_sr=sh(n)))
        tests.append(dict(family='pre_fomc_window',effect='overnight before FOMC',asset=a,period=p,t=nw(n),t_diff=t[1],net_sr=sh(n)))
for a in ['SPY','QQQ']:
    g=grid(M[a],[14*60-5,960]); fac=(D[a].close/D[a].close_raw).reindex(g.index); P14=g[835]*fac; PC=g[960]*fac
    for nm,y in {'prev close to 13:55':P14/PC.shift(1)-1,'prev 13:55 to 13:55 (Lucca-Moench)':P14/P14.shift(1)-1}.items():
        y=y.dropna(); q=y.index.isin(fomc); b,t,_=ols(y.values,q.astype(float)); n=pd.Series(np.where(q,y-2*cost(a),0),y.index)
        pf.append(dict(window=nm,asset=a,period='2016-2021',n=int(q.sum()),bp=y[q].mean()*1e4,other_bp=y[~q].mean()*1e4,t_mean=nw(y[q],0),t_diff=t[1],net_sr=sh(n)))
        tests.append(dict(family='pre_fomc_window',effect=nm,asset=a,period='2016-2021',t=nw(n),t_diff=t[1],net_sr=sh(n)))
PF=pd.DataFrame(pf);PF.to_csv(OUT+'t_prefomc_windows.csv',index=False)
CA.to_csv(OUT+'t_calendar_full.csv',index=False)
CA.assign(effect=CA.effect)[['effect','asset','mean_bp_per_day','t_stat','n','net_sharpe','period','other_bp','t_mean','exposure','bh_sharpe']].round(4).to_csv(OUT+'chart_calendar.csv',index=False)
print(CA.round(2).to_string());print(PF.round(2).to_string())
# ---------- multiplicity
T=pd.DataFrame(tests); T['t_use']=T.t_diff if 't_diff' in T else np.nan; T['t_use']=T.t_use.fillna(T.t); T['p']=T.t_use.map(pval); T=T.sort_values('p').reset_index(drop=True); m=len(T)
T['bh_thr']=.10*(T.index+1)/m; T['bh_line']=T.p<=T.bh_thr; k=T.index[T.bh_line].max() if T.bh_line.any() else -1; T['bh_pass']=T.index<=k; T['bonf_pass']=T.p<=.05/m
from statistics import NormalDist
T.to_csv(OUT+'t_all_tests.csv',index=False); print('TESTS',m,'bonf |t|',NormalDist().inv_cdf(1-.025/m)); print(T.family.value_counts()); print(T.head(30).round(4).to_string())
print('positive net t',T.sort_values('t',ascending=False).head(15).round(3).to_string())
