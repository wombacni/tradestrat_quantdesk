# ruff: noqa
import sys
import warnings

sys.path.insert(0,"scripts/research/center/cross_asset")
warnings.simplefilter("ignore")
from pathlib import Path

from skeptic_r04 import *

out=Path(sys.argv[1])
t,by=load(out,clean=False); t=t[t.kind=="pfd"].set_index("ticker")
dv=pd.read_parquet(out/"r04_dividends.parquet"); g=dict(list(dv.groupby("ticker")))
z={n:line(by[n][:END],g.get(n)) for n in t.index if n in by and len(by[n][:END])>=63}
cik=pd.Series({n:t.cik[n] for n in z})
why={"size":0,"unpaid":0,"unsteady":0,"price":0,"ended":0}; nline=[];back=0;tilt=[];fac={};mon=[0,0];books=[]
for c,q in cik.groupby(cik):
    ns=list(q.index)
    if len(ns)<2: continue
    idx=pd.DatetimeIndex(sorted(set().union(*[z[n].index for n in ns])))
    O={k:np.column_stack([z[n][k].reindex(idx).fillna(False).astype(bool).to_numpy() for n in ns]) for k in("on","big","paid","steady","par")}
    on=O["on"].copy(); on[idx<"2015-01-01"]=False
    if not (on.sum(1)>=2).any(): continue
    for i,n in enumerate(ns):
        off=np.flatnonzero(on[:-1,i]&~on[1:,i])
        for s in off:
            if s+1>=len(idx): continue
            r="ended" if idx[s+1]>z[n].index[-1] else "size" if not O["big"][s+1,i] else "unpaid" if not O["paid"][s+1,i] else "unsteady" if not O["steady"][s+1,i] else "price"
            why[r]+=1
            if r!="ended" and on[s+1:s+22,i].any(): back+=1
    v=np.column_stack([z[n].tr.reindex(idx).to_numpy(float) for n in ns]); tr=np.column_stack([z[n].usd.reindex(idx).to_numpy(float) for n in ns])>0
    ch=changes(gaps(v),on,tr)
    nline+=[on[s].sum() for s,_,_,f in ch if not f]
    cp=np.column_stack([(z[n]["div"].where(z[n]["div"]>0).ffill()*4/25).reindex(idx).to_numpy(float) for n in ns]); cp=np.where(on,cp,np.nan)
    d=cp-np.nanmean(cp,1,keepdims=True); gross=np.nansum(np.abs(d),1); r=np.vstack([np.full(len(ns),np.nan),np.diff(v,axis=0)]); r=np.clip(np.where(on,r,np.nan),-.1,.1)
    ok=(on.sum(1)>=2)&(np.nanmax(np.abs(np.nan_to_num(d)),1)>=.001)
    fac[c]=pd.Series(np.where(ok,np.nansum(d*r,1)/gross*2,np.nan),idx)
    # tilt of held line: its coupon less the mean, over the distance between high and low halves
    sp=gross/2/np.maximum(on.sum(1)/2,1)*2
    hold=np.full(len(idx),-1)
    for (s,_,b,_),nx in zip(ch,[k[0] for k in ch[1:]]+[len(idx)-1]): hold[s+1:nx+1]=b
    tilt.append(pd.Series([d[i,h]/sp[i] if h>=0 and ok[i] and on[i,h] else np.nan for i,h in enumerate(hold)],idx))
nline=np.array(nline)
print("why a listed line leaves:",why,"| back within 21 sessions",back)
print("changes at issuers with two lines on the list %.2f, three %.2f, more %.2f"%((nline==2).mean(),(nline==3).mean(),(nline>3).mean()))
F=pd.DataFrame(fac)["2015":].mean(axis=1); T=pd.concat(tilt,axis=1)["2015":].mean(axis=1)
m=F.resample("ME").sum(); print("high less low coupon, equal mix, swing a year %.2f%% (from months)"%(100*m.std()*12**.5))
print("tilt of the held lines, share of the full step from low to high: mean %.2f, months 10 to 90 in 100 %s"%(T.mean(),T.resample("ME").mean().quantile([.1,.5,.9]).round(2).tolist()))
print("implied swing of the lead by the tilt %.2f%% a year"%(100*m.std()*12**.5*(T**2).mean()**.5))
