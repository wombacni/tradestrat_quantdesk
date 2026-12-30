# ruff: noqa
import sys
import warnings

sys.path.insert(0,"scripts/research/center/cross_asset")
warnings.simplefilter("ignore")
from pathlib import Path

import numpy as np
import pandas as pd
from skeptic_r04 import *

out=Path(sys.argv[1])
t,by=load(out,clean=False); t=t[t.kind=="pfd"].set_index("ticker")
dv=pd.read_parquet(out/"r04_dividends.parquet"); g=dict(list(dv.groupby("ticker"))); found=set(dv[dv.how=="found"].ticker)
last={n:x.index[-1] for n,x in by.items()}; lp={n:float(x.closeunadj.iloc[-1]) for n,x in by.items()}
z={n:line(by[n][:END],g.get(n)) for n in t.index if n in by and len(by[n][:END])>=63}
cik=pd.Series({n:t.cik[n] for n in z})
st=[];cost=[];foundday=[0,0];fr=[];endheld=[];leave=0;exbase=[];young=[0,0]
for c,q in cik.groupby(cik):
    ns=list(q.index)
    if len(ns)<2: continue
    idx=pd.DatetimeIndex(sorted(set().union(*[z[n].index for n in ns])))
    on=np.column_stack([z[n].on.reindex(idx).fillna(False).astype(bool).to_numpy() for n in ns]); on[idx<"2015-01-01"]=False
    two=on.sum(1)>=2
    if not two.any(): continue
    e=np.diff(np.r_[0,two.astype(int),0]); a=np.flatnonzero(e==1); b=np.flatnonzero(e==-1)
    st+=[(c,i,y-x,y<len(idx)) for i,(x,y) in enumerate(zip(a,b))]
    m={k:np.column_stack([z[n][k].reindex(idx).to_numpy(float) for n in ns]) for k in("tr","usd","size","div","price")}
    tr=m["usd"]>0
    F=np.array([n in found for n in ns])
    foundday[0]+=on[two][:,F].sum(); foundday[1]+=on[two].sum()
    dev=gaps(m["tr"])
    # on list, issuer usable, yet no gap with any sister (under 60 shared sessions)
    k=on&two[:,None]
    has=np.array([[np.isfinite(dev[s,i,on[s]]).any() if k[s,i] else False for i in range(len(ns))] for s in range(len(idx))])
    young[0]+=(k&~has).sum(); young[1]+=k.sum()
    ex=(pd.DataFrame(m["div"]).fillna(0)>0).rolling(4).sum().to_numpy()>0
    exbase.append((ex[k].sum(),k.sum()))
    ch=changes(dev,on,tr)
    for s,x,y,f in ch:
        if f: continue
        cost.append(sum(.17 if m["size"][s,j]>=3e5 else .25 for j in (x,y)))
        fr.append((F[x] or F[y], bool(ex[s,x] or ex[s,y])))
    for (s,_,y,_),nx in zip(ch,[u[0] for u in ch[1:]]+[len(idx)]):
        if last[ns[y]]<=pd.Timestamp("2018-12-15") and nx>=np.searchsorted(idx,last[ns[y]]):
            i=np.searchsorted(idx,last[ns[y]])
            if on[max(i-5,0):i+1,y].any(): endheld.append((lp[ns[y]], m["price"][max(i-42,0),y], (i-s)))
st=pd.DataFrame(st,columns=["c","i","n","closed"])
print("stretches with two on the list:",len(st),"issuers",st.c.nunique(),"| length sessions quartiles",st.n.quantile([.1,.25,.5,.75]).tolist(),"| under 21:",int((st.n<21).sum()),"| ended before 2018-12:",int(st.closed.sum()))
print("headline cost of a change, mean %.3f"%np.mean(cost))
fr=np.array(fr); print("found share of line-days %.2f, of changes %.2f; near ex day: found %.2f others %.2f; base a line %.3f"%(foundday[0]/foundday[1],fr[:,0].mean(),fr[fr[:,0],1].mean(),fr[~fr[:,0],1].mean(),sum(a for a,_ in exbase)/sum(b for _,b in exbase)))
eh=pd.DataFrame(endheld,columns=["last","p42","held"]); print("held lines that ended on the list:",len(eh),"near 25:",int(eh["last"].between(24,26).sum()),"price 42 sessions before, quartiles",eh.p42.quantile([.1,.25,.5,.75,.9]).round(2).tolist(),"others last under 15:",int((eh["last"]<15).sum()))
print("line-days on list without a gap to any sister yet %.3f"%(young[0]/young[1]))
# made-up markets: what the lines 2 and 5 add to line 1
from r04_chances import market
from r04_plan_power import SHAPES

rng=np.random.default_rng(11); iss=[2]*30+[3]*14+[4]*8+[6]*6
def one(mk,need=2.0,look=126,lots=20):
    G=[];K=[];L=np.zeros((lots,len(mk)))
    for q,(true,noise) in enumerate(mk):
        seen=true+noise;n=len(seen);c=np.cumsum(np.vstack([np.zeros(seen.shape[1]),seen]),0);dev=np.full(seen.shape,np.nan)
        dev[look:]=seen[look:]-(c[look+1:]-c[1:n-look+1])/look
        r=np.diff(true,axis=0);r=r-r.mean(1,keepdims=True);cum=np.vstack([np.zeros(r.shape[1]),np.cumsum(r,0)])
        held=0;at=[260];who=[0]
        for t_ in range(260,n-1):
            s,s0=dev[t_-1],dev[t_-2];b=int(np.argmin(s))
            if s[held]-s[b]>need and s0[held]-s0[b]>need: held=b;at.append(t_);who.append(b)
        yrs=(n-261)/252;ends_=at[1:]+[n-1]
        f=lambda w:sum(cum[y,h]-cum[x,h] for x,y,h in zip(at,ends_,w))/yrs
        G.append(f(who));K.append((len(at)-1)/yrs)
        for l in range(lots):
            w=[0]
            for _ in at[1:]: w.append(int(rng.choice([v for v in range(r.shape[1]) if v!=w[-1]])))
            L[l,q]=f(w)
    return np.array(G),np.array(K),L
for name,sh in SHAPES.items():
    for half in(False,True):
        o=[]
        for _ in range(40):
            G,K,L=one(market(sh,iss,4.0,rng,half))
            e=rng.normal(0,.25);y=G-.4*K;lead=y.mean()+e
            wo=np.sort(y)[:-3].mean()+e
            lot=np.quantile((L-.4*K).mean(1)+e,.95)
            o.append((lead,wo,lot,(G-.7*K).mean()+e,(G-.35*K).mean()+e))
        o=np.array(o);p1=(o[:,0]>.5)&(o[:,3]>0);p1b=(o[:,0]>.5)&(o[:,4]>0)
        print(name,"half" if half else "full","lead %.2f without best three %.2f, 95th of lots %.2f | passes line 1 as in the power table %.0f%%, with a hard fill of 0.35%% %.0f%%; of those (second) dropped by line 2 %d, by line 5 %d of %d"%(o[:,0].mean(),o[:,1].mean(),o[:,2].mean(),100*p1.mean(),100*p1b.mean(),(p1b&(o[:,1]<=0)).sum(),(p1b&(o[:,0]<=o[:,2])).sum(),p1b.sum()))
