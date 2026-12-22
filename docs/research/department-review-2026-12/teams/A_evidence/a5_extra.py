from common import *
from scipy.stats import norm
s=pd.read_csv('stats.csv').set_index('id'); rng=np.random.default_rng(3); O=[]
def post(v,se,sd): w=sd**2/(sd**2+se**2); return w*v,np.sqrt(w)*se
for i,r in s.iterrows():
    j=json.load(open(S+f'local-2026-12-22/{i}/summary.json'))
    o={'id':i}
    # beta-aware: SR = rho*M + sqrt(1-rho^2)*AR ; M ~ N(.45,.13) (1963-2026 US market), AR posterior prior sd .3
    d=load(i); rho=np.corrcoef(d.ex,d.b)[0,1]; m,q=post(r.ar_full,r.ar_se_full,.3)
    x=rho*rng.normal(.45,.13,400000)+np.sqrt(1-rho**2)*rng.normal(m,q,400000)
    o.update(rho=rho,SR_betaaware=x.mean(),P_SR3_betaaware=(x>.3).mean(),P_AR3=norm.sf(.3,m,q),P_AR0=norm.sf(0,m,q))
    # stress: double cost shift + half-weight development + survivorship 2.5pt for the stock momentum books
    c=(j['excess_sharpe'] if j['metric']=='information_ratio' else j['point']); sh=j['point']-j['double_cost']
    if 'mom' in i: sh=sh*d.act.std()/(r.alpha_full/r.ar_full/ANN**.5)
    else: sh=sh/np.sqrt(1-rho**2)  # sharpe units -> alpha-ratio units
    A,B=.5/r.ar_se_pre**2,1/r.ar_se_post**2; v=(A*r.ar_pre+B*r.ar_post)/(A+B); se=(A+B)**-.5
    sv=.025/(r.alpha_full/r.ar_full) if 'mom' in i else 0
    m,q=post(v-sh-sv,se,.3); o.update(cost_shift=sh,surv=sv,AR_stress_raw=v-sh-sv,AR_stress=m,P_AR3_stress=norm.sf(.3,m,q),P_AR0_stress=norm.sf(0,m,q))
    m,q=post(r.ar_full-sh,r.ar_se_full,.3); o['P_AR3_costonly']=norm.sf(.3,m,q)
    O.append(o)
o=pd.DataFrame(O).set_index('id').round(3); o.to_csv('credibility.csv'); pd.set_option('display.width',250,'display.max_columns',99); print(o.T.to_string())
BK=['mom_rot_ndx100','mom_rot_sp500','mom_rot_sectors','dual_momentum_etf','meanrev_etf_opt','portfolio_core']
X=pd.DataFrame({i:load(i).ex for i in BK}).dropna(); p=X.mean(axis=1); b=(SPY.reindex(p.index)-RF.reindex(p.index)); B,t,rv,r2=nw(p.values,b.values[:,None]); e=p-B[1]*b; ar=B[0]*ANN/rv
print('pooled 6 equal weight',p.index[0],'SR',sr(p),'alpha',B[0]*ANN,'t',t[0],'beta',B[1],'AR',ar,'se',boot(e).std(),'yrs',(2.4865/ar)**2)
d=load('meanrev_etf_opt_1540'); q=d.copy(); q=q[~q.index.year.isin([2020,2022])]; print('1540 ex 2020,2022: SR',sr(q.ex),'nw',nw(q.ex.values,q[['b']].values)[:2])
