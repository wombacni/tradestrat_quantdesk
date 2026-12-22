"""Follow-up AFTER seeing sessions.py results (post hoc, labelled). Dev data to 2021-12-31 only."""
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open('<teams>/F_sessions/sessions.py').read())
from statistics import NormalDist
P=NormalDist()
# A. DAX last half hour ~ sign(return prev close -> signal time)
m=M['_iGDAXI']; g=grid(m,[1010,1015,1019,1020,1021,1025,1050]); pc=g[1050].shift(1)
rows=[]
def rec(nm,sig,ent,pts=None,mult=1):
    r=np.sign(g[sig]/pc-1)*(g[1050]/g[ent]-1); r=r.dropna(); px=g[1050].reindex(r.index); return r,px
for nm,s,e in [('signal 17:00 fill 17:00',1020,1020),('signal 17:00 fill 17:01',1020,1021),('signal 16:55 fill 17:00',1015,1020),('signal 17:00 fill 17:05',1020,1025),('signal 16:50 fill 16:55',1010,1015)]:
    r,px=rec(nm,s,e); d=dict(rule=nm,n=len(r),gross_bp=r.mean()*1e4,t=nw(r),gross_sr=sh(r))
    for lab,pt in [('0.5pt',.5),('1.5pt',1.5),('3pt_CFD',3.)]: n=r-pt/px; d['netSR_'+lab]=sh(n); d['net_t_'+lab]=nw(n)
    n=(r-1.5/px); d['ex2020_1.5pt']=sh(n[n.index.year!=2020]); d['breakeven_pts']=(r*px).mean(); d['long_bp']=r[np.sign(g[s]/pc-1).reindex(r.index)>0].mean()*1e4; d['short_bp']=r[np.sign(g[s]/pc-1).reindex(r.index)<0].mean()*1e4; rows.append(d)
A=pd.DataFrame(rows);A.to_csv(OUT+'t_dax_last_half_hour.csv',index=False);print(A.round(3).T.to_string())
r,px=rec('',1020,1021); n=r-1.5/px; y=pd.DataFrame({'gross_bp':r.groupby(r.index.year).mean()*1e4,'gross_sr':r.groupby(r.index.year).apply(sh),'net_sr_1.5pt':n.groupby(n.index.year).apply(sh)});y.to_csv(OUT+'t_dax_lhh_years.csv');print(y.round(2)); print('best10 removed net SR',sh(n.sort_values()[:-10]))
rng=np.random.default_rng(1)
def boot(x,B=2000,L=10):
    x=np.asarray(x);N=len(x);o=[]
    for _ in range(B):
        st=rng.random(N)<1/L; st[0]=True; s=rng.integers(0,N,N); idx=np.where(st,s,0); k=np.maximum.accumulate(np.where(st,np.arange(N),0)); o.append(sh(x[(s[k]+np.arange(N)-k)%N]))
    return np.percentile(o,[2.5,97.5])
print('boot net 1.5pt fill17:01',boot(n)); 
# B. pooled IBS legs, date-clustered basket
def pool(sigs,p):
    on={};i={};uo=[];ui=[]
    for a,s in sigs.items():
        d=D[a]; f=pd.DataFrame({'on':(d.on-d.rf).shift(-1),'id':d.id.shift(-1)}).loc[slice(*PER[p])].dropna(); f=f[f.index.isin(s.index)]; q=s.reindex(f.index).astype(bool)
        on[a]=f.on[q];i[a]=f.id[q];uo.append(f.on[~q].mean());ui.append(f.id[~q].mean())
    o=pd.DataFrame(on).mean(axis=1);j=pd.DataFrame(i).mean(axis=1)
    return dict(period=p,event_days=len(o),on_bp=o.mean()*1e4,on_t=nw(o,0),id_bp=j.mean()*1e4,id_t=nw(j,0),other_on_bp=np.mean(uo)*1e4,other_id_bp=np.mean(ui)*1e4)
s0={a:D[a].ibs<.2 for a in EQ}; s1={a:(D[a].ibs<.2).shift(1,fill_value=False) for a in EQ}; s15={a:sig1549[a].ibs for a in ['SPY','QQQ']}; s0b={a:(D[a].ibs<.2).reindex(sig1549[a].index).fillna(False) for a in ['SPY','QQQ']}
B=pd.DataFrame([dict(timing='same_close 4 ETF',**pool(s0,'2000-2009')),dict(timing='same_close 4 ETF',**pool(s0,'2010-2021')),dict(timing='lag1 4 ETF',**pool(s1,'2000-2009')),dict(timing='lag1 4 ETF',**pool(s1,'2010-2021')),dict(timing='same_close SPY+QQQ',**pool(s0b,'2016-2021')),dict(timing='15:49 SPY+QQQ',**pool(s15,'2016-2021'))]);B.to_csv(OUT+'t_ibs_pooled.csv',index=False);print(B.round(2).to_string())
# C. FOMC by sub-period + power
for a in ['SPY','QQQ']:
    for p in [('2010','2015'),('2016','2021')]:
        x=D[a].loc[slice(*p)]; q=x.index.isin(fomc); e=(x.cc-x.rf)[q]; o=(x.on-x.rf)[q]; print('FOMC',a,p,len(e),'cc bp',round(e.mean()*1e4,1),'t',round(nw(e,0),2),'on bp',round(o.mean()*1e4,1),'t',round(nw(o,0),2))
x=D['SPY'].loc['2010':'2021']; o=(x.on-x.rf)[x.index.isin(fomc)]; mu=o.mean()-4e-4; print('sd bp',o.std()*1e4,'net',mu*1e4,'events for 80% power (one-sided 5%)',(2.486*o.std()/mu)**2, 'annual net pct',mu*8*100)
# D. DAX overnight from tradable minute prices
gg=grid(m,[1050]); op=m.open.groupby(m.index.normalize()).first(); r=(op/gg[1050].shift(1)-1).dropna(); print('DAX CFD 17:30->09:00 2013-21 bp',r.mean()*1e4,'t',nw(r),'id bp',((gg[1050]/op-1).dropna()).mean()*1e4,len(r)); x=D['_iGDAXI'].loc['2013-10':]; print(' index file same period on bp',x.on.mean()*1e4)
# E. multiplicity: one-sided on net return, tradable only; and two-sided on event-minus-other difference
def bh(p,q=.1):
    p=np.sort(np.asarray(p));k=np.arange(1,len(p)+1);ok=p<=q*k/len(p);return (k[ok].max() if ok.any() else 0)
U=T[~T.family.str.contains('same_close')&~T.effect.str.contains('same_close')].copy(); U['p1']=U.t.map(lambda t:1-P.cdf(t)); U=U.sort_values('p1'); print('tradable tests',len(U),'BH10 one-sided passes',bh(U.p1),'bonf passes',(U.p1<.05/len(U)).sum(),'bonf t',P.inv_cdf(1-.05/len(U))); print(U.head(12)[['effect','asset','period','t','net_sr','p1']].round(4).to_string())
for sel,nm in [(U,'all'),(U[~U.period.eq('2000-2009')],'2010+ only')]: print(nm,len(sel),'BH',bh(sel.p1),'share net SR>0',(sel.net_sr>0).mean())
W=T.dropna(subset=['t_diff']); W=W[~W.family.str.contains('same_close')]; W=W.assign(p2=W.t_diff.map(pval)).sort_values('p2'); k=bh(W.p2); print('diff tests',len(W),'BH passes',k); print(W.head(max(k,8))[['family','effect','asset','period','t_diff','p2']].round(4).to_string())
c=CA[(CA.period=='2010-2021')&CA.asset.isin(EQ)]; print(c.groupby('effect')[['mean_bp_per_day','other_bp','t_stat','net_sharpe','exposure']].mean().round(2))
print('auction check', [(a,round(((M[a].close.groupby(M[a].index.normalize()).last()/D[a].close_raw-1).dropna()*1e4).std(),2)) for a in ['SPY','QQQ']])
