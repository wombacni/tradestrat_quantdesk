"""EXPLORATORY Monte Carlo of the PROTOCOL section 6 bar. Synthetic data only.
Strategy excess return = alpha + beta*market + noise, daily Student-t(5). Market Sharpe 0.5.
rho = correlation with the market; S = true net Sharpe of the strategy; alpha IR = (S-rho*0.5)/sqrt(1-rho^2).
Approximations: criterion 2 = t>=1.96 on the dev Sharpe and Sharpe-0.1>0 at double cost (0.1 = assumed cost drag);
criterion 4 = dev t>=2.2 (matched to the project's calibration table, bench/VALIDATION.md 3.2: DSR passes ~40% at S=0.5, 15y);
criteria 1,8,9 and the grid plateau assumed passed; own falsifiers ignored. Hence upper bounds."""
import numpy as np, json
M=0.5; Q=252; vol=0.10/np.sqrt(Q)
def block(rng,n,years,S,rho):
    T=int(years*Q)
    def t5(): return rng.standard_t(5,(n,T)).astype(np.float32)/np.float32(np.sqrt(5/3))
    m=t5()*vol+M*0.10/Q
    ir=(S-rho*M)/np.sqrt(1-rho**2)
    e=t5()*vol*np.sqrt(1-rho**2)+ir*0.10*np.sqrt(1-rho**2)/Q
    return rho*m+e, m
def sr(x): return x.mean(1)/x.std(1)*np.sqrt(Q)
def alpha_t(r,m):
    mc=m-m.mean(1,keepdims=True); b=(mc*r).sum(1)/(mc**2).sum(1)
    res=r-b[:,None]*m; a=res.mean(1)
    se=res.std(1)/np.sqrt(r.shape[1])*np.sqrt(1+(m.mean(1)/m.std(1))**2)
    return a/se
def run(S,rho,dev=11,lock=4,rep=15,n=20000,seed=1,chunk=2000):
    rng=np.random.default_rng(seed); acc={}
    for i in range(n//chunk):
        r,m=block(rng,chunk,dev,S,rho); s=sr(r); t=s*np.sqrt(dev)
        l,_=block(rng,chunk,lock,S,rho); ls=sr(l)
        p,_=block(rng,chunk,rep,S,rho); pt=sr(p)*np.sqrt(rep)
        c=dict(c2=(t>=1.96)&(s>0.1), c3=alpha_t(r,m)>=2.0, c4=t>=2.2, c5=(ls>=0.5*s)&(ls>0), c6=pt>=1.5)
        yr=r.reshape(chunk,dev,Q).sum(2); tot=r.sum(1)
        top=np.partition(r,-10,axis=1)[:,-10:].sum(1)
        c['c7']=(tot>0)&(yr.max(1)<=0.5*tot)&(tot-top>0)
        A=c['c2']&c['c3']&c['c4']&c['c5']&c['c6']&c['c7']
        B=c['c2']&c['c5']&c['c7']&(c['c3']|c['c6'])
        c.update(TierA=A, TierA_or_B=A|B,
          A_no_locked=c['c2']&c['c3']&c['c4']&c['c6']&c['c7'],
          A_no_alpha=c['c2']&c['c4']&c['c5']&c['c6']&c['c7'],
          A_no_dsr=c['c2']&c['c3']&c['c5']&c['c6']&c['c7'],
          A_no_alpha_no_dsr=c['c2']&c['c5']&c['c6']&c['c7'],
          A_no_alpha_no_dsr_no_c7=c['c2']&c['c5']&c['c6'],
          paper_gate=((sr(np.concatenate([r,l],1))*np.sqrt(dev+lock)>=1.65)&(pt>=1.5)&(ls>0)),
          pooled_only=sr(np.concatenate([r,l],1))*np.sqrt(dev+lock)>=1.65)
        for k,v in c.items(): acc[k]=acc.get(k,0)+v.sum()
    return {k:round(100*v/n,1) for k,v in acc.items()}
out=[]
for S,rho,label in [(0.5,0,'uncorrelated'),(0.6,0,'uncorrelated'),(0.7,0,'uncorrelated'),
                    (0.5,0.6,'long-only, corr 0.6'),(0.6,0.6,'long-only, corr 0.6'),(0.7,0.6,'long-only, corr 0.6'),
                    (0.0,0,'no edge'),(0.3,0.6,'market exposure only (no alpha)')]:
    res=run(S,rho); out.append(dict(S=S,rho=rho,label=label,dev=11,locked=4,rep=15,**res)); print(label,S,res,flush=True)
for S,rho,label in [(0.6,0,'uncorrelated, dev 15'),(0.6,0.6,'corr 0.6, dev 15')]:
    res=run(S,rho,dev=15); out.append(dict(S=S,rho=rho,label=label,dev=15,locked=4,rep=15,**res)); print(label,S,res,flush=True)
json.dump(out,open(__file__.replace('.py','.json'),'w'),indent=1)
