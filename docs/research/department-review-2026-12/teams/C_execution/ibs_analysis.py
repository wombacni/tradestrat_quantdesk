"""Team C: re-analysis of the frozen index-ETF IBS rule (entry <0.15, exit >0.5). Exploratory. Reads the store only."""
import sys, os, json
R='<repo>'; sys.dont_write_bytecode=True
os.environ['QUANTDESK_STORE']=R+'/data/store'; sys.path.insert(0,R)
import numpy as np, pandas as pd
from quantdesk import store
from quantdesk.strategies import meanrev_index as mi
T=os.path.dirname(os.path.abspath(__file__)); ALL=['SPY','QQQ','IWM','DIA']; TWO=['SPY','QQQ']
COST=pd.Series(dict(SPY=2,QQQ=2,IWM=4,DIA=2))/1e4
d=store.read_daily(ALL,start='2000-01-01',fields=('open','high','low','close','close_raw'))
C,H,L,O=d['close'],d['high'],d['low'],d['open']
rt=pd.read_csv(R+'/data/store/meta/rates.csv'); print(rt.columns.tolist(), rt.head(2).to_string())
dc=[c for c in rt.columns if 'date' in c.lower()][0]
vc=[c for c in rt.columns if c!=dc and pd.api.types.is_numeric_dtype(rt[c])]
s=pd.Series(rt[vc[0]].to_numpy(),index=pd.to_datetime(rt[dc])).dropna().sort_index()
if s.median()>0.2: s=s/100
rf=(s.reindex(C.index.union(s.index)).ffill().shift(1).reindex(C.index)/360*pd.Series(C.index,index=C.index).diff().dt.days).fillna(0)
ret=C.pct_change(fill_method=None)
def pos(px,hi,lo,valid=None): return mi.ibs_positions(px,hi,lo,H[px.columns].shift(1),0.15,'ibs_gt_0.5',None,valid)
def book(P,mult=1,r=None,slot=.25):
    """excess net daily return; P row t held over t+1"""
    r=ret[P.columns] if r is None else r
    W=P*slot; held=W.shift(1).fillna(0)
    to=(W-held).abs()                       # traded at close t
    return (held*r.fillna(0)).sum(axis=1)-held.sum(axis=1)*rf-(to*COST[P.columns]*mult).sum(axis=1)
def sh(x): return float(x.mean()/x.std()*np.sqrt(252)) if x.std()>0 else np.nan
def boot(x,n=2000,b=10,seed=1):
    rng=np.random.default_rng(seed);x=x.to_numpy();N=len(x);o=[]
    for _ in range(n):
        st=rng.integers(0,N,N);new=rng.random(N)<1/b;new[0]=True
        k=np.where(new)[0];g=np.maximum.accumulate(np.where(new,np.arange(N),0))
        o.append((lambda y:y.mean()/y.std()*252**.5)(x[(st[g]+np.arange(N)-g)%N]))
    return [round(float(q),2) for q in np.percentile(o,[2.5,97.5])]
def trades(P,fill=None):
    out=[]
    F=C if fill is None else fill
    for t in P.columns:
        p=P[t].to_numpy();on=None
        for i in range(len(p)):
            if p[i]>0 and on is None: on=i
            elif p[i]==0 and on is not None:
                out.append((t,P.index[on],P.index[i],i-on,F[t].iloc[i]/F[t].iloc[on]-1-2*COST[t],F[t].iloc[i]/F[t].iloc[on]-1));on=None
    return pd.DataFrame(out,columns=['sym','entry','exit','days','net','gross'])
res={}
# ---------- daily rule, four ETFs, since 2000
P0=pos(C,H,L); P1=P0.shift(1).fillna(0)
b0,b1=book(P0),book(P1); t0,t1=trades(P0),trades(P1)
def row(b,t,lo,hi):
    x=b[lo:hi];y=t[(t.entry>=lo)&(t.entry<=pd.Timestamp(hi))]
    return dict(n=len(y),avg_bp=y.net.mean()*1e4,gross_bp=y.gross.mean()*1e4,t_trade=y.net.mean()/y.net.std()*len(y)**.5 if len(y)>2 else np.nan,sharpe=sh(x),win=(y.net>0).mean(),days=y.days.mean())
W5=[('2000-06-01','2004-12-31'),('2005-01-01','2009-12-31'),('2010-01-01','2014-12-31'),('2015-01-01','2019-12-31'),('2020-01-01','2024-12-31'),('2025-01-01','2026-12-31'),('2000-06-01','2007-12-31'),('2008-01-01','2021-12-31'),('2022-01-01','2026-12-31'),('2000-06-01','2026-12-31')]
print('FOUR ETFs daily'); 
for nm,b,t in (('lag0',b0,t0),('lag1',b1,t1)):
    for w in W5: r=row(b,t,*w); r['ci']=boot(b[w[0]:w[1]]); res[f'{nm}_{w[0][:4]}_{w[1][:4]}']=r; print(nm,w,{k:(round(v,3) if isinstance(v,float) else v) for k,v in r.items()})
# ---------- 15:40
def iday(cols,off=20,closes_only=False):
    out={k:{} for k in('px','hi','lo','last','fh','fl')}
    f=C/d['close_raw']
    for t in cols:
        b=store.read_intraday_1min(t,start='2016-01-01'); day=b.index.normalize(); m=b.index.hour*60+b.index.minute
        end=pd.Series(m,index=b.index).groupby(day).transform('max').to_numpy()+1
        cut=np.minimum(960-off,end-off); q=b[m<cut]; qd=q.index.normalize()
        lm=pd.Series(m[m<cut],index=q.index).groupby(qd).max(); cd=pd.Series(cut[m<cut],index=q.index).groupby(qd).first(); ok=(cd-lm)<=2
        g=q.groupby(qd); hh,ll=('close','close') if closes_only else ('high','low')
        for k,v in(('px',g['close'].last()),('hi',g[hh].max()),('lo',g[ll].min())): out[k][t]=(v*f[t].reindex(v.index)).where(ok)
        G=b.groupby(day)
        for k,v in(('last',G['close'].last()),('fh',G['high'].max()),('fl',G['low'].min())): out[k][t]=v*f[t].reindex(v.index)
    return {k:pd.DataFrame(v).reindex(C.index) for k,v in out.items()}
I=iday(TWO); valid=I['px'].notna()&I['hi'].notna()&I['lo'].notna()
s16=slice('2016-01-04',None); wins=(('all','2016-01-04','2026-12-31'),('dev','2016-01-04','2021-12-31'),('late','2022-01-01','2026-12-31'))
Pi=pos(I['px'],I['hi'],I['lo'],valid); Q0,Q1=P0[TWO],P1[TWO]
dec=[]
rec=pd.read_csv(R+'/history/snapshots/local-2026-12-22/meanrev_etf_opt_1540/returns.csv',parse_dates=['date']).set_index('date')
bi=book(Pi)[s16]; print('check vs record: corr',np.corrcoef(bi.reindex(rec.index),(rec.ret-rec.rf))[0,1],'sharpes',sh(bi[:'2021-12-31']),sh((rec.ret-rec.rf)[:'2021-12-31']))
start=pd.Timestamp('2016-01-04')
def cut16(P): P=P.copy(); P.loc[:start-pd.Timedelta(days=1)]=0; return P
for nm,P in (('lag0_same_close',Q0),('decision_1540',Pi),('lag1',Q1)):
    P=cut16(P);b=book(P);b2=book(P,2);t=trades(P)
    for wn,a,z in wins:
        r=row(b,t,a,z);r.update(ci=boot(b[a:z]),sharpe2x=sh(b2[a:z]),expo=float((P*.25).sum(axis=1)[a:z].mean()));res[f'two_{nm}_{wn}']=r;print(nm,wn,{k:(round(v,3) if isinstance(v,float) else v) for k,v in r.items()})
        dec.append(dict(variant=nm,window={'all':'2016-2026','dev':'2016-2021','late':'2022-2026'}[wn],sharpe=round(r['sharpe'],3),avg_trade_bp=round(r['avg_bp'],2),n_trades=r['n'],ci_lo=r['ci'][0],ci_hi=r['ci'][1]))
    for x in [10,9]:
        pass
pd.DataFrame(dec).to_csv(T+'/chart_ibs_decomp.csv',index=False)
# IBS move, disagreement
v=valid[s16]; x0=mi.ibs(C[TWO],H[TWO],L[TWO])[s16].where(v); x4=mi.ibs(I['px'],I['hi'],I['lo'])[s16].where(v)
m=(x0-x4).stack(); print('IBS move abs mean/median/p90',m.abs().mean(),m.abs().median(),m.abs().quantile(.9),'P(|m|>.1)',(m.abs()>.1).mean())
e0,e4=(x0<.15).where(v),(x4<.15).where(v); a=e0.stack().astype(bool);b_=e4.stack().astype(bool)
n=len(a); print('entry flags: n',n,'both',(a&b_).sum(),'only official',(a&~b_).sum(),'only 1540',(~a&b_).sum(),'overlap Jaccard',(a&b_).sum()/(a|b_).sum())
pa=(Q0[s16]>0).where(v).stack().astype(bool);pb=(Pi[s16]>0).where(v).stack().astype(bool);print('position agree',(pa==pb).mean(),'in-pos official',pa.mean(),'jaccard',(pa&pb).sum()/(pa|pb).sum())
nxt=ret[TWO].shift(-1)[s16].stack().reindex(a.index)
for nm,k in(('both',a&b_),('only official',a&~b_),('only 1540',~a&b_),('neither',~a&~b_)): print(nm,'n',k.sum(),'next-day bp',nxt[k].mean()*1e4,'se',nxt[k].std()/k.sum()**.5*1e4)
# 15:40 -> close
lc=(C[TWO]/I['px']-1)[s16].stack().reindex(a.index)
for wn,A,Z in wins:
    k=(a.index.get_level_values(0)>=A)&(a.index.get_level_values(0)<=Z)
    for nm,g in(('entry1540',b_&k),('official',a&k),('all',pd.Series(k,index=a.index))): z=lc[g].dropna(); print(wn,'15:40->close bp on',nm,round(z.mean()*1e4,2),'se',round(z.std()/len(z)**.5*1e4,2),'sd',round(z.std()*1e4,1),'n',len(z))
# entries/exits of the position path
en=((Pi>0)&(Pi.shift(1)<=0))[s16].stack().reindex(a.index); ex=((Pi<=0)&(Pi.shift(1)>0))[s16].stack().reindex(a.index)
for nm,g in(('new entries',en),('exits',ex)): z=lc[g.astype(bool)].dropna(); print('15:40->close',nm,z.mean()*1e4,'se',z.std()/len(z)**.5*1e4,len(z))
# official close vs last minute bar (auction dislocation) & Yahoo vs tape H/L
dl=(C[TWO]/I['last']-1)[s16]
for t in TWO: z=dl[t].dropna()*1e4; print(t,'official close vs last 1-min bar bp: mean',z.mean(),'abs median',z.abs().median(),'abs mean',z.abs().mean(),'p95',z.abs().quantile(.95))
z=(dl.stack().reindex(a.index))[en.astype(bool)]*1e4; print('on entry days signed',z.mean(),'se',z.std()/len(z)**.5); z=(dl.stack().reindex(a.index))[ex.astype(bool)]*1e4; print('exit days signed',z.mean(),'se',z.std()/len(z)**.5)
xt=mi.ibs(I['last'],I['fh'],I['fl'])[s16]; q=(x0-xt).abs().stack(); print('IBS Yahoo bar vs tape bar abs mean',q.mean(),'entry flag differs',((x0<.15)!=(xt<.15)).where(v).stack().mean())
# feed stress: high/low from minute closes only
J=iday(TWO,closes_only=True); xj=mi.ibs(J['px'],J['hi'],J['lo'])[s16].where(v)
print('FEED STRESS entry flags changed',((xj<.15)!=(x4<.15)).where(v).stack().mean(),'of entry days',((xj<.15)&(x4<.15)).stack().sum()/(x4<.15).stack().sum()); Pj=pos(J['px'],J['hi'],J['lo'],valid); 
for wn,A,Z in wins[:2]: print('feed stress sharpe',wn,sh(book(cut16(Pj))[A:Z]))
# decision-time sensitivity: 15:38 live time vs 15:40/15:48 : dev only (new variants)
for off in (30,22,12,5):
    K=iday(TWO,off); vv=K['px'].notna(); Pk=cut16(pos(K['px'],K['hi'],K['lo'],vv)); print('decision min before close',off,'dev sharpe',round(sh(book(Pk)['2016-01-04':'2021-12-31']),3))
# concentration
x=bi; print('sum',x.sum(),'without best10',x.sum()-x.nlargest(10).sum(), 'no 2020', sh(x[x.index.year!=2020]))
# break-even cost bp/side
for nm,b_c in(('1540',Pi),('lag1_2',Q1)):
    P=cut16(b_c); g=book(P,0)[s16]; c1=g-book(P)[s16]
    for wn,A,Z in wins: print(nm,wn,'break-even (bp/side, mean excess=0)',2*g[A:Z].mean()/c1[A:Z].mean(),'gross ann',g[A:Z].mean()*252,'cost ann',c1[A:Z].mean()*252)
g=book(P1,0);c1=g-book(P1)
for a_,z_ in W5: print('lag1 four break-even multiple',a_,z_,g[a_:z_].mean()/c1[a_:z_].mean())
# by year chart
rows=[]
for nm,P,t,b in (('lag1_four_etfs',P1,t1,b1),('lag0_four_etfs_impossible',P0,t0,b0),('decision_1540_spy_qqq',cut16(Pi),trades(cut16(Pi)),book(cut16(Pi)))):
    for y in range(2000 if 'four' in nm else 2016,2027):
        u=t[t.entry.dt.year==y]; rows.append(dict(year=y,n_trades=len(u),avg_trade_bp=round(u.net.mean()*1e4,1),sharpe=round(sh(b[str(y)]),2),series=nm))
Y=pd.DataFrame(rows); Y.to_csv(T+'/chart_ibs_by_year.csv',index=False); print(Y.pivot(index='year',columns='series',values=['avg_trade_bp','sharpe']).to_string())
# trend test in trade returns
for nm,t in(('lag0',t0),('lag1',t1),('1540',trades(cut16(Pi)))):
    yy=(t.entry-t.entry.min()).dt.days/365.25; X=np.c_[np.ones(len(t)),yy]; be,*_=np.linalg.lstsq(X,t.net*1e4,rcond=None); e=t.net*1e4-X@be; se=np.sqrt((e**2).sum()/(len(t)-2)*np.linalg.inv(X.T@X)[1,1]); print('trend bp/trade per year',nm,be[1],'t',be[1]/se)
# VIX split
vx=None
import glob
c_=[p for p in glob.glob(R+'/data/store/daily/*VIX*')+glob.glob(R+'/docs/research/vix-data/*VIX*')+glob.glob(R+'/data/store/ext/cboe_indices/clean/*')]; print(c_[:12])
vixp=[p for p in c_ if os.path.basename(p) in('_iVIX.parquet','_VIX.parquet','^VIX.parquet','VIX.parquet')]
if vixp:
    v_=pd.read_parquet(vixp[0]); vx=(v_['close'] if 'close' in v_ else v_.iloc[:,0]); vx.index=pd.to_datetime(vx.index); vx=vx.reindex(C.index).ffill().shift(1)
    for nm,t in(('lag0',t0),('lag1',t1),('1540',trades(cut16(Pi)))):
        q=vx.reindex(t.entry).to_numpy(); 
        for lo,hi in((0,15),(15,20),(20,30),(30,99)): k=(q>=lo)&(q<hi); u=t.net[k]*1e4; print('VIX(t-1)',nm,lo,hi,'n',k.sum(),'net bp',round(u.mean(),1),'t',round(u.mean()/u.std()*k.sum()**.5,2))
# overnight vs intraday of holding days: pre-2022 only (close->open exit is a new variant)
on=(O/C.shift(1)-1); inn=(C/O-1)
for nm,P,cols,A in(('lag0',P0,ALL,'2000-06-01'),('lag1',P1,ALL,'2000-06-01'),('lag1',P1,ALL,'2010-01-01'),('1540',cut16(Pi),TWO,'2016-01-04')):
    h=P.shift(1).fillna(0)[A:'2021-12-31']>0; first=(P.shift(1)>0)&~(P.shift(2)>0); first=first.reindex(h.index)
    for lab,k in(('all held days',h),('first held day',first),('unconditional',h|True)):
        a1=on[cols].reindex(h.index)[k].stack().dropna()*1e4;a2=inn[cols].reindex(h.index)[k].stack().dropna()*1e4; print('ON/ID',nm,A,lab,'n',len(a1),'overnight',round(a1.mean(),2),'(se %.2f)'%(a1.std()/len(a1)**.5),'intraday',round(a2.mean(),2),'(se %.2f)'%(a2.std()/len(a2)**.5))
    # variant: buy close on entry signal, sell next open (in the opening auction)
    ent=(P>0)&(P.shift(1).fillna(0)<=0); hh=ent.shift(1).fillna(False).astype(bool)
    r=(hh*on[cols].fillna(0)*.25).sum(axis=1)-(hh*.25*2*COST[cols]).sum(axis=1); r2=(hh*on[cols].fillna(0)*.25).sum(axis=1)-(hh*.25*4*COST[cols]).sum(axis=1)
    print('  overnight-only variant sharpe',A,round(sh(r[A:'2021-12-31']),2),'2x',round(sh(r2[A:'2021-12-31']),2),'full rule',round(sh(book(P)[A:'2021-12-31']),2))
json.dump(res,open(T+'/ibs_results.json','w'),indent=1,default=float)
