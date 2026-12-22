import json, numpy as np, pandas as pd
P='<repo>/'; S=P+'history/snapshots/'
OUT='<teams>/A_evidence/'
IDS=['portfolio_core','meanrev_etf_opt_1540','meanrev_etf_opt','mom_rot_ndx100','mom_rot_sp500','vix_term_regime','portfolio_multi','orb_dax_futures']
BENCH={'mom_rot_ndx100':'QQQ'}
ANN=252
def px(s):
    return pd.read_parquet(P+f'data/store/daily/{s}.parquet')['close'].pct_change()
SPY,QQQ=px('SPY'),px('QQQ')
RF=pd.read_csv(S+'local-2026-12-22/mom_rot_sp500/returns.csv',index_col=0,parse_dates=True)['rf']
def load(i):
    """excess returns, total returns, benchmark excess; oos days only"""
    f={'vix_term_regime':'local-2026-12-21','dual_momentum_etf':'local-2026-12-21-lag1'}.get(i,'local-2026-12-22')
    d=pd.read_csv(S+f'{f}/{i}/returns.csv',index_col=0,parse_dates=True)
    d=d[d.oos==1] if 'oos' in d else d
    rf=d['rf'] if 'rf' in d else RF.reindex(d.index).ffill().fillna(0)
    b=(QQQ if BENCH.get(i)=='QQQ' else SPY).reindex(d.index)
    o=pd.DataFrame({'tot':d.ret,'rf':rf,'ex':d.ret-rf,'b':b.fillna(0)-rf})
    o['act']=o.ex-o.b
    if 'exposure' in d: o['exposure']=d.exposure
    return o
def sr(x): x=np.asarray(x); return x.mean()/x.std(ddof=1)*np.sqrt(ANN)
def sb_idx(n,B,L,rng):
    """stationary bootstrap indices (B,n)"""
    new=rng.random((B,n))<1/L; new[:,0]=True
    st=rng.integers(0,n,(B,n)); pos=np.arange(n)
    last=np.maximum.accumulate(np.where(new,pos,0),axis=1)
    return (np.take_along_axis(st,last,1)+pos-last)%n
def boot(x,B=5000,L=21,seed=7):
    x=np.asarray(x); rng=np.random.default_rng(seed); out=[]
    for k in range(0,B,500):
        y=x[sb_idx(len(x),500,L,rng)]; out.append(y.mean(1)/y.std(1,ddof=1)*np.sqrt(ANN))
    return np.concatenate(out)
def nw(y,X,L=21):
    X=np.column_stack([np.ones(len(y)),X]); y=np.asarray(y)
    XtX=np.linalg.inv(X.T@X); b=XtX@X.T@y; e=y-X@b; u=X*e[:,None]; G=u.T@u
    for l in range(1,L+1):
        g=u[l:].T@u[:-l]; G+=(1-l/(L+1))*(g+g.T)
    se=np.sqrt(np.diag(XtX@G@XtX)); r2=1-e.var()/y.var()
    return b,b/se,e.std(ddof=X.shape[1])*np.sqrt(ANN),r2
