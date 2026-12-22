"""Team E2, exploratory. Cboe strategy indices and VX futures; prices cut at 2021-12-31 on load.
Fixed before the first run: 5 indices (gross, haircut); VX rules: front month contango (headline), front month always,
constant 30-day M1/M2 contango (like VIXY). Weight -5% of equity, reset daily, roll 5 trading days before expiry."""
import sys;sys.dont_write_bytecode=True
import pandas as pd,numpy as np,json
O='<teams>/'
exec(open(O+'E_vol_carry/run_e.py').read().split('# 1 VRP')[0])   # same data, stat(), nw(), boot() as the old run
sys.path.insert(0,'<repo>/.claude/worktrees/nl/scripts/nl/data')
from loaders_vol import held_expiry,roll_weights,weighted_returns
O+='E2_cboe_rerun/';ix=R.index
P1=[('2007-12-28',END),('2007-12-28','2012-12-31'),('2013-07-01','2017-12-31'),('2018-01-01',END)]
c=pd.read_parquet(B+'cboe_indices/clean/indices.parquet').sort_index().loc[:END]
S={'PUT':.0025,'BXM':.0025,'BXMD':.0025,'PPUT':.0025,'CNDR':.01}  # haircut per year: 0.25% per monthly option leg
L={n:c[c.symbol==n].close.reindex(ix) for n in S}
I={n:l.ffill(limit=3).pct_change(fill_method=None) for n,l in L.items()}   # a missing day earns 0, the next day the whole gap
missing={n:[str(d.date()) for d in l.loc['2007-12-28':].index[l.loc['2007-12-28':].isna()]] for n,l in L.items()}
for n,h in S.items():
    f0=max(I[n].first_valid_index(),pd.Timestamp('1993-02-01')).strftime('%Y-%m-%d')
    stat(n+' gross',I[n],(f0,END))
    for p in P1: stat(n+' gross',I[n],p)
    stat(n+' haircut',I[n]-h/252,P1[0])
beta={r['series'][:-6]:r['beta'] for r in rows if r['series'].endswith('gross') and r['period'].startswith('2007-12-28') and r['period'].endswith('2021-12-31')}
W={'2008':('2008-09-01','2009-03-09'),'Feb2018':('2018-02-01','2018-02-28'),'Mar2020':('2020-02-19','2020-03-23'),'rebound2020':('2020-03-24','2020-08-31')}
cum=lambda r,a,z:round(100*float((1+r.loc[a:z]).prod()-1),1)
crash={w:{**{n:(cum(I[n],*p),cum(beta[n]*R.SPY+(1-beta[n])*rf,*p)) for n in S},'SPY':cum(R.SPY,*p)} for w,p in W.items()}
ann=lambda r:(1+r).prod()**(252/len(r))-1
gap={}
for e in ['PBP','XYLD']:
    x=pd.DataFrame(dict(i=I['BXM'],e=R[e])).dropna();x=x.loc[P1[0][0]:];gap[f'BXM minus {e} %/y from {x.index[0].date()}']=round(100*(ann(x.i)-ann(x.e)),2)
# VX
q=pd.read_parquet(B+'cboe_vix_futures/clean/contracts.parquet').sort_index().loc[:END];q=q[(q.symbol=='VX')&~q.weekly]
M=q.reset_index().pivot(index='trade_date',columns='expiry',values='settle').sort_index().loc['2007-06-01':]
days=pd.DatetimeIndex(pd.read_parquet(B+'cboe_vix_futures/clean/trading_days.parquet')['date'])
ex=pd.DatetimeIndex(pd.read_parquet(B+'cboe_vix_futures/clean/monthly_expiries.parquet')['expiry'])
held=held_expiry(days,ex,5).loc[M.index[0]:END]
H=pd.DataFrame(0.,index=M.index,columns=M.columns)
for t,e in held.items():
    if t in H.index and e in H.columns:H.loc[t,e]=1.
w=roll_weights(days,ex,1,2).loc[M.index[0]:END];K=H*0
for t,r in w.iterrows():
    if t in K.index and r.e1 in K and r.e2 in K:
        a=r.w1*M.at[t,r.e1] if r.w1>0 else 0;b=r.w2*M.at[t,r.e2] if r.w2>0 else 0
        if a+b>0:K.at[t,r.e1]=a/(a+b);K.at[t,r.e2]=b/(a+b)
ratio=(s('VIXCLS')/s('VXVCLS')).reindex(ix).ffill(limit=3);on=(ratio.shift(1)<1).astype(float)   # known at t: t-1
m=M.reindex(ix);fr=m.pct_change(fill_method=None)   # each column is one contract: same-contract return
def fut(A,sig,mult):
    W=-.05*A.reindex(ix).fillna(0).mul(sig,axis=0);h=W.shift(1).fillna(0)
    bad=int(((h!=0)&fr.isna()).any(axis=1).loc['2007-12-06':].sum())
    g=(h*fr.fillna(0)).sum(axis=1)
    tc=((W-h*(1+fr.fillna(0))).abs()*((.05+.0025)/m)).sum(axis=1)*mult   # 1 tick + fee a side, paid at t
    return rf+g-tc,bad,((W-h).abs()).sum(axis=1).loc['2011-01-05':].mean()*252
rules={'VX front month if VIX<VIX3M':(H,on),'VX front month always':(H,on*0+1),'VX 30-day M1/M2 if VIX<VIX3M':(K,on)}
V={};miss={}
for n,(A,g) in rules.items():
    for lab,k in [('gross',0),('net',1),('net 2x',2)]:
        r,b,to=fut(A,g,k);V[n+' '+lab]=r;miss[n]=dict(days_without_price=b,turnover_pa=round(to,2))
        stat(n+' '+lab,r,('2011-01-05',END))
    for p in [('2011-01-05','2017-12-31'),('2018-01-01',END),('2007-12-06',END)]: stat(n+' net',V[n+' net'],p)
k='VX front month if VIX<VIX3M net';r=V[k]
chk={'feb18':{str(d.date()):[str(held.get(d-pd.offsets.BDay(1),''))[:10],round(100*r[d],2)] for d in r.loc['2018-02-02':'2018-02-07'].index},
 'worst5':{str(d.date()):round(100*x,2) for d,x in r.loc['2011-01-05':].nsmallest(5).items()},'months':{str(d.date())[:7]:round(100*x,2) for d,x in mon(r.loc['2008-01-01':]).nsmallest(5).items()},
 'corr 30d fut vs VIXY daily':round((K.reindex(ix).shift(1)*fr).sum(axis=1).loc['2011-01-05':].corr(R.VIXY.loc['2011-01-05':]),3),
 'ann_excess_net %':round(float((r-rf).loc['2011-01-05':].mean()*25200),2)}
t=pd.DataFrame(rows);t.to_csv(O+'all_results.csv',index=False)
pd.set_option('display.width',300,'display.max_columns',40);print(t.drop(columns=['skew_m','cagr']).to_string())
x=dict(missing=missing,crash=crash,beta=beta,gap=gap,vx=miss,checks=chk);json.dump(x,open(O+'extra.json','w'),indent=1);print(json.dumps(x))
