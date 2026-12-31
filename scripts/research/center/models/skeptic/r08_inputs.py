# ruff: noqa
# Skeptic of models-r08 (31 December 2026). First r08_prep.py <file>, then the others with the same <file>; from the repository root, QUANTDESK_STORE set.
# the four inputs as the plan words them (weekly stand-in): how fast they change, how many funds they speak about, traded money.
# No later price is joined to any of them; no return, mean or swing of a rule.
import sys, pickle, warnings; warnings.filterwarnings("ignore")
sys.path.insert(0, "scripts/research/center/models")
import numpy as np, pandas as pd
from r08_lot import fee, spread, pick
S, ret, p, w = pickle.load(open(sys.argv[1], "rb"))
B=w[["SPY","EFA","EEM","IEF"]]; firstwk=p.apply(lambda s:s.first_valid_index())
rk=lambda v: (pd.Series(v).rank()-1)/(len(v)-1)-.5
rows=[]; scores=[]
for b in S:
    F=b["funds"]; o=b["o"]; n=len(F); raw=w.loc[o.index,F]-(B.loc[o.index]@b["slope"].T).set_axis(F,axis=1)
    s1=o.iloc[-52:-4].sum()/b["own"]; s2=raw.iloc[-52:-4].sum()/b["own"]
    c=b["c"].copy(); np.fill_diagonal(c,-1); last=o.iloc[-1].to_numpy(); rr=np.zeros(n); norel=0
    for i in range(n):
        t=np.argsort(-c[i])[:3]; t=t[c[i][t]>=.5]
        if len(t): rr[i]=-(last[i]-np.nanmean(last[t]))/b["own"][i]
        else: norel+=1
    a63=raw.iloc[-13:].sum().to_numpy(); A=np.where((b["att"]>0)&(a63>0),-np.nan_to_num(b["att"],posinf=0,neginf=0),0)
    H=np.zeros(n); youngs=0
    for i,f in enumerate(F):
        fw=firstwk[f]
        if b["age"][i]<=1260 and fw>pd.Timestamp("1998-01-05"):
            youngs+=1; pos=p.index.get_loc(fw)
            if pos<52: continue
            old=[g for g in F if firstwk[g]<=p.index[pos-52] and g!=f]
            if not old: continue
            l=w.loc[fw:b["day"],old].corrwith(w.loc[fw:b["day"],f]); l=l[l>=.8].nlargest(3).index
            if len(l)==0: continue
            ru=(np.log(p.loc[p.index[pos-1],l]/p.loc[p.index[pos-52],l])).mean()-np.log(p.SPY.iloc[pos-1]/p.SPY.iloc[pos-52])
            H[i]=-max(ru,0)*(1260-b["age"][i])/1260
    P=pd.DataFrame(dict(H=rk(H),A=rk(A),S=rk(s1.to_numpy()),R=rk(rr)));P.index=F
    P["score"]=P[["H","A","S","R"]].mean(axis=1); scores.append(P)
    short=(b["usd"]>=2e7)
    rows.append(dict(year=b["day"].year,n=n,short=int(short.sum()),young=youngs,H=int((H!=0).sum()),H_short=int(((H!=0)&short).sum()),A=int((A!=0).sum()),norel=norel,under56=int((b["age"]<=280).sum()),S2=np.corrcoef(rk(s1.to_numpy()),rk(s2.to_numpy()))[0,1],
       zero=float(o.sum().abs().max()),**{"var_"+k:P[k].var() for k in "HASR"}))
t=pd.DataFrame(rows); print(t.groupby("year").median().round(2).to_string())
print("decisions with fewer than 20 / 25 / 30 funds that may be sold short", (t.short<20).sum(),(t.short<25).sum(),(t.short<30).sum(),"of",len(t),"| 2008-14:",*(int(((t.short<k)&t.year.between(2008,2014)).sum()) for k in (20,25,30)),"of",int(t.year.between(2008,2014).sum()),"| fewer than 40 to buy",int(((t.n<40)&t.year.between(2008,2014)).sum()))
for lab,(u,v) in {"2008-14":(2008,2014),"2015-21":(2015,2021)}.items():
    q={k:[] for k in ["H","A","S","R","score"]}
    for i in range(1,len(S)):
        if u<=S[i]["day"].year<=v:
            for k in q: q[k].append(scores[i-1][k].corr(scores[i][k]))
    print(lab,"link of each input with itself four weeks before",{k:round(np.nanmean(z),2) for k,z in q.items()})
# traded money of the plan's picks, holdings only
m=ret.shape[1]; cols={t:i for i,t in enumerate(ret.columns)}; side={1:np.zeros(m),-1:np.zeros(m)}; out=[]
for b,P in zip(S,scores):
    z=P.score.to_numpy(); A=np.column_stack([np.ones(len(z)),b["slope"]]); z=z-A@np.linalg.lstsq(A,z,rcond=None)[0]; ix=np.array([cols[f] for f in b["funds"]]); g=b["group"]
    price=np.full(m,8e-4*(2 if b["day"].year<2010 else 1)); price[ix]=spread(b["usd"],b["day"].year); fe=np.zeros(m); fe[ix]=fee(b["usd"],b["age"]); tr=sp=0; q={}
    for s in (1,-1):
        may=np.where((s>0)|(b["usd"]>=2e7),s*z,-np.inf); held={j for j,c in enumerate(ix) if side[s][c]>0}; got=pick(may,g,10,2,held); new=np.zeros(m); new[ix[got]]=.05; d=abs(new-side[s]); tr+=d.sum(); sp+=(d*price).sum(); side[s]=new; q[s]=got
    y=(b["age"]<=1260); out.append((b["day"].year,tr,sp,(side[-1]*fe).sum(),int(y[q[-1]].sum()),int(((side[1]>0)&(side[-1]>0)).sum()),len(set(q[-1])&set(np.argsort(np.where(b["usd"]>=2e7,-z,-np.inf)*-1)[:10]))))
o=pd.DataFrame(out,columns="year traded spread fee young_shorts both in_first_ten".split())
for lab,(u,v) in {"2008-14":(2008,2014),"2015-21":(2015,2021)}.items():
    k=o[o.year.between(u,v)]; print(lab,"traded a year",round(13*k.traded.mean(),1),"spread %",round(1300*k.spread.mean(),2),"fee %",round(100*k.fee.mean(),2),"| young among ten shorts",round(k.young_shorts.mean(),1),"| same fund bought and sold short, decisions",int((k.both>0).sum()),"of",len(k),"| shorts that are among the worst ten",round(k.in_first_ten.mean(),1))
print(o.groupby("year").young_shorts.mean().round(1).to_dict())
