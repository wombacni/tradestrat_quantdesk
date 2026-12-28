
# ruff: noqa
"""Chance of passing ALL conditions of the plan ef_gap_auction (after the code of the skeptic, his sk4.py).
Stand-ins only: residuals of the SAME names on a common earlier/later day without a gap (keeps co-movement). Planted edge. To 2021."""
import contextlib, io, os, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent)); os.chdir(Path(__file__).resolve().parents[4])
from data_counts_lib import cases_base, OUT
K=(.75,1.,1.25,1.5)
def build():
    """Eligible stock-days x (stand-ins: signed move only where the opening gap is under half an ATR) and the orders o of the plan. Rebuilt from the store on every run."""
    with contextlib.redirect_stdout(io.StringIO()): d,x,_=cases_base()
    assert x.date.max()<=pd.Timestamp("2021-12-31")
    x=x.merge(pd.read_parquet(OUT/"pre.parquet",columns=["date","label","pre_last"]),on=["date","label"],how="left")
    x["ex"]=x.label.map(pd.read_csv(OUT/"exchange.csv",index_col=0).iloc[:,0]).fillna("unknown")
    dd=d.sort_values(["label","date"]).copy(); dd["turn"]=(dd.d_close*dd.d_volume).groupby(dd.label).transform(lambda v:v.rolling(20,min_periods=10).median().shift(1))
    x=x.merge(dd[["date","label","turn"]],on=["date","label"],how="left"); x=x[(x.turn>=5e6)&(x.atr_rel>=.01)].copy()
    x["g"]=(x.d_open/x.prevc-1)/x.atr_rel; x["m"]=(x.pre_last/x.prevc-1)/x.atr_rel; x["rng2"]=(np.log(x.d_high/x.d_low)/x.atr_rel)**2
    x["ra"]=(x.d_close/x.d_open-1)/x.atr_rel; x.loc[x.g.abs()>=.5,"ra"]=np.nan      # event stocks: the signed move is thrown away
    o=x[(x.m.abs()>=.5625)&((x.pre_last/x.prevc-1).abs()<=.4)].copy(); o["ra"]=np.nan; o["s"]=np.sign(o.m).astype(int)
    o["rk"]=o.m.abs().groupby([o.date,o.s]).rank(ascending=False,method="first"); o["w"]=0.
    for k in K:
        lim=o.prevc*(1+o.s*k*o.atr_rel); lim=np.where(o.s<0,np.floor(lim*100+1e-6),np.ceil(lim*100-1e-6))/100
        o[f"f{k}"]=(o.s*(o.d_open-lim)>=.0099); o["w"]+=o[f"f{k}"]*.25
    return x,o
ONLY=sys.argv[1] if len(sys.argv)>1 else None   # e.g. NASDAQ: orders of this listing exchange alone
x,o=build(); yy=x.date.nunique()/252
if ONLY: o=o[o.ex==ONLY].copy(); o['rk']=o.m.abs().groupby([o.date,o.s]).rank(ascending=False,method='first'); print('ONLY',ONLY)
print("orders a year",{int(k):round(v/yy) for k,v in o.groupby("s").size().items()},"; stocks filled",{int(k):round(v/yy) for k,v in o[o.w>0].groupby("s").size().items()},"; account turned, ten a side",{int(k):round(v/yy/10) for k,v in o[o.rk<=10].groupby("s").w.sum().items()})
rng=np.random.default_rng(7)
D=pd.DatetimeIndex(sorted(x.date.unique())); L=pd.Index(sorted(x.label.unique()))
x["di"]=D.get_indexer(x.date); x["li"]=L.get_indexer(x.label)
gm=x.groupby(["di","grp"]).ra.transform("mean"); x["res"]=x.ra-gm
disp=x.groupby(["di","grp"]).res.std(); x["z"]=x.res/x.groupby(["di","grp"]).res.transform("std")
Z=np.full((len(D),len(L)),np.nan); Z[x.di,x.li]=x.z
base=x[x.ra.notna()].groupby(["di","grp"]).rng2.median().rename("b0"); baseall=x[x.ra.notna()].rng2.median()
basem=x[x.ra.notna()].groupby(["di","grp"]).rng2.mean().rename("b1")
f=o[o.w>0].copy(); f["di"]=D.get_indexer(f.date); f["li"]=L.get_indexer(f.label)
f=f.join(disp.rename("disp"),on=["di","grp"]).join(base,on=["di","grp"]).join(basem,on=["di","grp"])
f["disp"]=f.disp.fillna(f.disp.median())
f=f.join(x.groupby(["di","grp"]).ra.mean().rename("M"),on=["di","grp"]); f["M"]=f.M.fillna(0).abs()
print("range ratio against stand-ins of the same list and day: median form", {int(s):round(float(np.sqrt((q.rng2/q.b0).median())),2) for s,q in f.groupby("s")}, " mean form", {int(s):round(float(np.sqrt((q.rng2/q.b1).mean())),2) for s,q in f.groupby("s")}, " power script", {int(s):round(float(np.sqrt(q.rng2.median()/baseall)),2) for s,q in f.groupby("s")})
di,li,s,w,atr,dis,M=f.di.to_numpy(),f.li.to_numpy(),f.s.to_numpy(),f.w.to_numpy(),f.atr_rel.to_numpy()*1e4,f.disp.to_numpy(),f.M.to_numpy()
F=np.stack([f[f"f{k}"].to_numpy() for k in K]); rk=f.rk.to_numpy(); ex=f.ex.to_numpy(); yr=f.date.dt.year.to_numpy()
pool=x.z.dropna().to_numpy(); cost_acc=np.maximum(7,1+50*np.sqrt(1e4/f.turn.to_numpy()*100))
def draw(block):
    if block: h=rng.integers(2,61,len(D))*rng.choice([-1,1],len(D)); t=(di+h[di])
    else: h=rng.integers(2,61,len(di))*rng.choice([-1,1],len(di)); t=di+h
    ok=(t>=0)&(t<len(D)); z=np.full(len(di),np.nan); z[ok]=Z[t[ok],li[ok]]
    b=np.isnan(z); z[b]=rng.choice(pool,b.sum()); return z*np.sign(1)  # signs of the legs applied below
def daymean(v,ww,mask):
    a=np.bincount(di[mask],(v*ww)[mask],len(D)); b=np.bincount(di[mask],ww[mask],len(D)); r=np.full(len(D),np.nan); r[b>0]=a[b>0]/b[b>0]; return r
def both(v,ww,mask=None):
    mask=np.ones(len(di),bool) if mask is None else mask
    return np.nanmean(np.stack([daymean(v,ww,mask&(s==-1)),daymean(v,ww,mask&(s==1))]),axis=0)
import warnings; warnings.filterwarnings("ignore")
def se(r): r=r[~np.isnan(r)]; return r.std()/np.sqrt(len(r))
R={"power script":{-1:1.6,1:1.43},"same day":{int(k):float(np.sqrt((q.rng2/q.b0).median())) for k,q in f.groupby("s")},"same day, mean":{int(k):float(np.sqrt((q.rng2/q.b1).mean())) for k,q in f.groupby("s")}}
years=len(D)/252
place=2500.   # a tenth of 25,000 dollars
q_=place/f.turn.to_numpy()*100; cost=np.maximum(7,1+50*np.sqrt(q_)); cost100=np.maximum(7,1+50*np.sqrt(1e4/f.turn.to_numpy()*100))
gm_=x.groupby(["di","grp"]).g.median().rename("lg") if "g" in x else None
big=np.zeros(len(di),bool)
if gm_ is not None: big=(-s*-1*f.join(gm_,on=["di","grp"]).lg.to_numpy()*1.>=.5)|(s*f.join(gm_,on=["di","grp"]).lg.to_numpy()>=.5)
print("cost of a place of 2,500 dollars, mean of fills", round(np.average(cost,weights=w),1), "; of 10,000", round(np.average(cost100,weights=w),1), "; fills on days when the list gaps", round(w[big].sum()/w.sum(),2))
base_c=np.nanmean(both(cost,w)); print("the same as mean of days", round(base_c,1))
def joint(gross,rt,n=1000):
    names=["p 0.05","account over 0","without 2020","without 10 best days","NYSE and Nasdaq before cost","without days the list gaps","ALL","ALL and over 0 at twice the cost"]; c=np.zeros(len(names)); ac=[]
    for _ in range(n):
        sg=rng.choice([-1,1],len(D))[di]; noise=draw(True)*rt*dis*atr*rng.choice([-1,1],len(D))[di]
        v=-s*noise+gross; raw=-s*(noise+M*sg*atr)+gross; r=both(v-cost,w); q=r[~np.isnan(r)]; a=rk<=10
        acc=np.sum((raw-cost)[a]*w[a]); dy=D.year.to_numpy(); m=q.mean(); se_=q.std()/np.sqrt(len(q))
        t=[m/se_>=1.645, acc>0, np.nanmean(r[dy!=2020])>0, np.sort(q)[:-10].mean()>0, (ONLY is not None) or (np.nanmean(both(v,w,ex=="NYSE"))>0 and np.nanmean(both(v,w,ex=="NASDAQ"))>0), np.nanmean(both(v-cost,w,~big))>0]
        c[:6]+=t; c[6]+=all(t); c[7]+=all(t) and np.nanmean(both(v-2*cost,w))>0; ac.append(acc/1e4/10/years*100)
    print(f"true lead before cost {gross}: account {np.mean(ac):.1f}% a year (error {np.std(ac):.1f}); pass %: "+", ".join(f"{a} {b/n*100:.0f}" for a,b in zip(names,c)))
rr=R["same day"]; rt=np.where(s<0,rr[-1],rr[1])
r0=np.mean([se(both(-s*draw(True)*rt*dis*atr*rng.choice([-1,1],len(D))[di],w)) for _ in range(40)]); print("error of both legs",round(float(r0),2))
for g in (0,7.5,10,13.5,17,22): joint(g,rt)
