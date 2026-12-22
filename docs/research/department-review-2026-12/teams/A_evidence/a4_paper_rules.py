from common import *
from scipy.stats import norm
BK=['mom_rot_ndx100','mom_rot_sp500','mom_rot_sectors','dual_momentum_etf','meanrev_etf_opt_1540','portfolio_core']; rng=np.random.default_rng(11); R=[]
z0=norm.ppf
for i in BK:
    d=load(i); be,t,rv,r2=nw(d.ex.values,d[['b']].values); res=(d.ex-be[1]*d.b).values; n=len(d); ar=be[0]*ANN/rv; ase=boot(res).std()
    m0=.09/(.09+ase**2)*ar; s0=np.sqrt(.09*ase**2/(.09+ase**2))
    o={'id':i,'beta':be[1],'resid_vol':rv,'alpha':be[0]*ANN,'AR':ar,'AR_se':ase,'prior_mean_AR':m0,'prior_sd':s0,'excess_SR':sr(d.ex)}
    dem=res-res.mean()
    for h,lab in [(126,'6m'),(252,'12m')]:
        ix=sb_idx(n,10000,21,rng)[:,:h] if False else sb_idx(n,4000,21,rng)[:,:h]
        W=np.cumprod(1+d.tot.values[ix],1); dd=(W/np.maximum(1,np.maximum.accumulate(W,1))-1).min(1); a0=dem[ix].sum(1); e=d.ex.values[ix].sum(1)
        o[f'dd1_{lab}']=np.percentile(dd,1);o[f'dd5_{lab}']=np.percentile(dd,5)
        o[f'a025_{lab}'],o[f'a975_{lab}']=np.percentile(a0,[2.5,97.5]); o[f'pneg_ex_{lab}']=(e<0).mean()
    # belief after one year with forward AR obs = -1,0,+1,+2  (forward se 1.0)
    for ob in(-1,0,1,2):
        w=1/s0**2; m=(m0*w+ob)/(w+1); sd=(w+1)**-.5; o[f'P3_after1y_{ob:+d}']=norm.sf(.3,m,sd)
    o['P3_now']=norm.sf(.3,m0,s0); R.append(o)
r=pd.DataFrame(R).set_index('id'); r.to_csv('paper_bands.csv'); print(r.T.round(3).to_string())
# operating characteristics (forward data only, monthly standardised normal increments, true AR theta)
def oc(theta,rule,Y=10,B=40000):
    x=rng.normal(theta/12**.5,1,(B,Y*12)); S=np.cumsum(x,1); n=np.arange(1,Y*12+1); T=n/12; ar=S/n*12**.5  # obs annual AR
    return rule(S,ar,T)
def first(M): return np.where(M.any(1),M.argmax(1),10**6)
O=[]
for th in(-.5,0,.2,.3,.5,.8):
    # SPRT H0 0 vs H1 .5, alpha .05 beta .2
    def sprt(S,ar,T):
        L=ar*T*.5-.125*T; up=first(L>=np.log(.8/.05)); dn=first(L<=np.log(.2/.95)); return up,dn
    # annual review: futility if forward t < -1 (from month 12) ; success if forward t>2 at year>=3
    def rev(S,ar,T):
        t=ar*T**.5; yr=(np.arange(1,len(T)+1)%12==0); dn=first((t<-1.0)&yr); up=first((t>2.33)&yr&(T>=2)); return up,dn
    # half-yearly from month 12, stop at t<-1.5
    def rev2(S,ar,T):
        t=ar*T**.5; yr=(np.arange(1,len(T)+1)%6==0)&(T>=1); dn=first((t<-1.5)&yr); up=first((t>2.33)&yr&(T>=2)); return up,dn
    for nm,f in [('SPRT 0 v .5',sprt),('annual t<-1 / t>2.33',rev),('6-monthly t<-1.5 / t>2.33',rev2)]:
        up,dn=oc(th,f); o={'rule':nm,'true_AR':th}
        for y in(1,2,3,5,10):
            k=y*12; o[f'stop{y}y']=((dn<k)&(dn<up)).mean(); o[f'grad{y}y']=((up<k)&(up<dn)).mean()
        o['undecided10y']=1-o['stop10y']-o['grad10y']; O.append(o)
o=pd.DataFrame(O); o.to_csv('rule_oc.csv',index=False); print(o.round(2).to_string())
# correlation of residuals: six books, pooled
X=pd.DataFrame({i:(lambda d,b:d.ex-b*d.b)(load(i),r.beta[i]) for i in BK}).dropna(); print(X.corr().round(2)); C=X.corr().values; ev=np.linalg.eigvalsh(C); print('eff bets',ev.sum()**2/(ev**2).sum(), len(X)/252)
# trades per year 1540 / opt
for i in('meanrev_etf_opt_1540','meanrev_etf_opt'):
    e=load(i).exposure; print(i,'days in market',(e>0).mean(),'exposure changes per yr',(e.diff().abs()>1e-6).sum()/len(e)*252, 'entries/yr',((e>0)&(e.shift()==0)).sum()/len(e)*252)
d=load('meanrev_etf_opt_1540'); e=d.ex-.164838*d.b; print('alpha by year\n',e.groupby(e.index.year).sum().round(4).to_dict(), '\nex by year', d.ex.groupby(d.index.year).sum().round(4).to_dict()); print(d.ex.nlargest(10))
