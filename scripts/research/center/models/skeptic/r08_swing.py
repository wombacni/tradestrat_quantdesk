# ruff: noqa
# Skeptic of models-r08 (31 December 2026). First r08_prep.py <file>, then the others with the same <file>; from the repository root, QUANTDESK_STORE set.
# own dealt books: swings, costs, counts only. No signal: scores are lots. z kinds:
#  page  = the page's lots (group leader 0.7, fade)
#  links = own moves of weeks 5..52 back times random weekly multipliers, common to all funds: has the funds' true links and the fade of a 48-week sum, says nothing about strength
#  both  = half links, half fresh lots each time (one slow, one fast signal)
import sys, pickle
sys.path.insert(0, "scripts/research/center/models")
import numpy as np, pandas as pd
from r08_lot import fee, spread, pick
S, ret, p, w = pickle.load(open(sys.argv[1], "rb"))
R = ret.to_numpy(); cols = {t:i for i,t in enumerate(ret.columns)}; dates = ret.index; loc = {d:i for i,d in enumerate(dates)}
B4 = ret[["SPY","EFA","EEM","IEF"]]
SP = {"08-14":("2008","2014"),"15-21":("2015","2021")}
def book(kind, n=10, cap=2, neutral=True, short_from=2e7, seed=0, phase=0, least=.10, hedge=False, invvol=False, hold=2):
    rng = np.random.default_rng(seed); m = R.shape[1]
    a = rng.standard_normal(len(dates)); lot = rng.standard_normal(m); f = .5**(4/13)
    side = {1:np.zeros(m), -1:np.zeros(m)}; rows=[]; both=0; cnt=0; empty=0; stay=[]; swapfull=0
    for q in range(len(S)):
        b = S[q]; i0 = loc[b["day"]]; i1 = loc[S[q+1]["day"]] if q+1 < len(S) else min(i0+4, len(dates)-1)
        lot = f*lot + np.sqrt(1-f*f)*rng.standard_normal(m)
        k = b["own"] >= least; ix = np.array([cols[t] for t in b["funds"]]); g = b["group"]
        if kind == "page":
            lead = {h: ix[g==h][np.argmax(b["usd"][g==h])] for h in set(g)}
            z = np.sqrt(.3)*lot[ix] + np.sqrt(.7)*lot[[lead[h] for h in g]]
        else:
            o = b["o"].iloc[-52:-4]; mult = a[[loc[d] for d in o.index]]
            z = (o.fillna(0).to_numpy()*mult[:,None]).sum(0)/b["own"]; z = z/z.std()
            if kind == "both": z = pd.Series(z).rank().to_numpy()+pd.Series(rng.standard_normal(len(z))).rank().to_numpy(); z=(z-z.mean())/z.std()
        if neutral:
            A = np.column_stack([np.ones(len(ix)), b["slope"]]); z = z - A@np.linalg.lstsq(A,z,rcond=None)[0]
        z = np.where(k, z, np.nan); t=sp=0.; fees=np.zeros(m); fees[ix]=fee(b["usd"],b["age"])
        price=np.full(m,8e-4*(2 if b["day"].year in(2008,2009) else 1)); price[ix]=spread(b["usd"],b["day"].year)
        for s in (1,-1):
            may = np.where(np.isnan(z),-np.inf,s*z)
            if s<0: may=np.where(b["usd"]>=short_from,may,-np.inf)
            if s<0 and hedge: continue
            held={j for j,c in enumerate(ix) if side[s][c]>0}; got=pick(may,g,n,cap,held); new=np.zeros(m)
            new[ix[got]]=.5/n
            if invvol and got: v=1/b["own"][got]; new[ix[got]]=.5*v/v.sum()
            empty+= n-len(got)
            d=np.abs(new-side[s]); t+=d.sum(); sp+=(d*price).sum(); side[s]=new
        both += int(((side[1]>0)&(side[-1]>0)).sum()); cnt+=1
        for i in range(i0, i1):
            r=np.nan_to_num(R[i+1]); rows.append((dates[i+1], side[1]@r-side[-1]@r, side[1]@r, t if i==i0 else 0, sp if i==i0 else 0, (side[-1]*fees).sum()/52))
    d=pd.DataFrame(rows,columns=["date","net","long","traded","spread","fee"]).set_index("date")
    return d, both/cnt, empty/cnt
def sw(d,c="net"): return [100*d.loc[u:o,c].std()*52**.5 for u,o in SP.values()]
def resid(d):  # what the four broad funds explain of the book's swing
    out=[]
    for u,o in SP.values():
        y=d.net.loc[u:o]; X=np.column_stack([np.ones(len(y)),B4.reindex(y.index).fillna(0)]); e=y-X@np.linalg.lstsq(X,y,rcond=None)[0]; out.append(1-e.var()/y.var())
    return out
J=30
def show(tag,**k):
    V=[];C=[];M=[];BB=[];EE=[]
    for j in range(J):
        d,bo,em=book(seed=j,**k); V.append(sw(d)); M.append(resid(d)); BB.append(bo); EE.append(em)
        C.append([x for u,o in SP.values() for x in (52*d.traded.loc[u:o].mean(),5200*d.spread.loc[u:o].mean(),5200*d.fee.loc[u:o].mean())])
    v=np.mean(V,0);c=np.mean(C,0);r=(.14,.41)
    bill=[c[1]+c[2]+r[0],c[4]+c[5]+r[1]]
    print(f"{tag:44s} swing {v[0]:.2f} {v[1]:.2f} (one draw {np.min(V):.1f}-{np.max(V):.1f}) traded {c[0]:.1f} {c[3]:.1f} spread {c[1]:.2f} {c[4]:.2f} fee {c[2]:.2f} {c[5]:.2f} | bill in swings {bill[0]/v[0]:.2f} {bill[1]/v[1]:.2f} | broad funds explain {100*np.mean(M,0)[0]:.0f}% {100*np.mean(M,0)[1]:.0f}% | same fund on both sides, a decision {np.mean(BB):.2f} | empty stakes {np.mean(EE):.2f}")
show("page lots, plan's form",kind="page")
show("true links, plan's form",kind="links")
show("half true links, half fresh each time",kind="both")
show("true links, not made neutral",kind="links",neutral=False)
show("true links, no cap",kind="links",cap=99)
show("true links, no cap, not neutral",kind="links",cap=99,neutral=False)
show("true links, 5 a side",kind="links",n=5)
show("true links, 5 a side, no cap, not neutral",kind="links",n=5,cap=99,neutral=False)
show("true links, own swing 15%",kind="links",least=.15)
show("true links, 5 a side, own swing 15%",kind="links",n=5,least=.15)
show("true links, stakes by 1/own swing",kind="links",invvol=True)
show("true links, shorts from 100 m, 5 a side",kind="links",short_from=1e8,n=5)
