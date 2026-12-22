from common import *
from scipy.stats import norm
pd.set_option('display.width',250,'display.max_columns',99,'display.max_rows',200)
s=pd.read_csv('stats.csv').set_index('id'); z=norm.ppf(.95)+norm.ppf(.80)
# ---- power
R=[]
for i,r in s.iterrows():
    o={'id':i}
    for m,v in [('sharpe',r.sr_full),('alpha_ratio',r.ar_full)]+([('ir',r.ir_full)] if 'mom' in i else []):
        o[m]=v; o[f'yrs_{m}']=(z/v)**2; o[f'yrs_{m}_half']=(2*z/v)**2
        for y in (.5,1): o[f'pw_{m}_{y}y']=norm.cdf(v*y**.5-norm.ppf(.95)); 
        o[f'p_loss_{m}_1y']=norm.cdf(-v)
    R.append(o)
p=pd.DataFrame(R).set_index('id'); p.to_csv('power_full.csv'); print(p.T.round(2).to_string())
p[['yrs_sharpe','yrs_sharpe_half','yrs_alpha_ratio','yrs_alpha_ratio_half']].round(1).rename(columns={'yrs_sharpe':'years_at_point','yrs_sharpe_half':'years_at_half','yrs_alpha_ratio':'years_alpha_at_point','yrs_alpha_ratio_half':'years_alpha_at_half'}).to_csv('chart_power.csv')
print('min detectable SR 80% power:',{y:round(z/y**.5,2) for y in(.5,1,2,3,5,10)})
# ---- multiple testing
g=.5772156649
em=lambda N:(1-g)*norm.ppf(1-1/N)+g*norm.ppf(1-1/(N*np.e))
print('E max z',{N:round(em(N),2) for N in(100,554,1450,5015)})
q=pd.DataFrame({N:{T:(em(N)+norm.ppf(.95))/T**.5 for T in(5,11,16.25,22)} for N in(100,1450,5015)}); print('SR needed for DSR .95\n',q.round(2).to_string())
bz={N:norm.ppf(1-.05/N) for N in(100,1450,5015)}; print('Bonferroni t one-sided',bz); print(pd.DataFrame({N:{T:bz[N]/T**.5 for T in(5,11,16.25,22)} for N in bz}).round(2).to_string())
H=[]
for i,r in s.iterrows():
    for m,v,t0 in [('sharpe',r.sr_full,None),('alpha',r.ar_full,r.at_full)]:
        T=r.years; d=v/252**.5; k=r.exkurt+3; adj=np.sqrt(1-r['skew']*d+(k-1)/4*d*d) if m=='sharpe' else 1
        o={'id':i,'m':m,'v':v,'t':v*T**.5 if t0 is None else t0}
        for N in(100,1450,5015):
            o[f'dsr_{N}']=norm.cdf((v-em(N)/T**.5)*T**.5/adj)
            pa=min(1,N*norm.sf(o['t'])); o[f'hl_sr_{N}']=max(0,norm.isf(pa) if pa<1 else 0)/T**.5
        o['need_dsr95_5015']=(em(5015)+1.645*adj)/T**.5; H.append(o)
h=pd.DataFrame(H); h.to_csv('multiple_testing.csv',index=False); print(h.round(3).to_string())
for i in ('portfolio_core','meanrev_etf_opt_1540'):
    d=load(i); T=len(d)/252; print('SPY itself in window of',i,sr(d.b),'DSR1450',norm.cdf((sr(d.b)*T**.5-em(1450))))
# ---- Bayes
def post(v,se,mu=0,sd=.4):
    w=sd**2/(sd**2+se**2); return mu+w*(v-mu), np.sqrt(w)*se
def comb(r,pre,w):  # dev weight w on inverse variance
    a,b=r[f'{pre}_pre'],r[f'{pre}_post']; A=w/r[{'sr':'se','ar':'ar_se'}[pre]+'_pre']**2; B=1/r[{'sr':'se','ar':'ar_se'}[pre]+'_post']**2
    return (a*A+b*B)/(A+B),(A+B)**-.5
ff=pd.read_parquet(P+'data/store/ext/french/daily.parquet').mkt_rf; print('US market excess SR 1963-2026',sr(ff))
B=[]
for i,r in s.iterrows():
    for pre,sek,sds,main in [('sr','se_full',(.3,.4,.5),.4),('ar','ar_se_full',(.2,.3,.5),.3)]:
        o={'id':i,'metric':pre,'raw':r[pre+'_full'],'se':r[sek]}
        P3=[]
        for sd in sds:
            m,q_=post(r[pre+'_full'],r[sek],0,sd); p3=norm.sf(.3,m,q_); P3.append(p3); o[f'shr_{sd}']=m; o[f'P3_{sd}']=p3; o[f'P0_{sd}']=norm.sf(0,m,q_)
            if sd==main: o['sd_post']=q_; o['P05']=norm.sf(.5,m,q_)
        v,se=comb(r,pre,.5); m,q_=post(v,se,0,main); o['shr_halfdev']=m;o['P3_halfdev']=norm.sf(.3,m,q_);P3.append(o['P3_halfdev']); o['P0_halfdev']=norm.sf(0,m,q_)
        m,q_=post(r[pre+'_post'],r[{'sr':'se','ar':'ar_se'}[pre]+'_post'],0,main); o['shr_post']=m;o['P3_post']=norm.sf(.3,m,q_);P3.append(o['P3_post'])
        if i.startswith('mom'):
            v=r[pre+'_full']-(.025/(r.vol_full if pre=='sr' else r.alpha_full/r.ar_full)); m,q_=post(v,r[sek],0,main); o['shr_surv']=m;o['P3_surv']=norm.sf(.3,m,q_);P3.append(o['P3_surv'])
        o['P3_min'],o['P3_max']=min(P3),max(P3); B.append(o)
b=pd.DataFrame(B); b.to_csv('bayes.csv',index=False); print(b.round(2).T.to_string())
c=s[['sr_full','lo_full','hi_full','sr_pre','sr_post']].copy(); c.columns=['sharpe','lo','hi','sharpe_pre2022','sharpe_2022on']; c['shrunk']=b[b.metric=='sr'].set_index('id')['shr_0.4']; a=b[b.metric=='ar'].set_index('id'); c['alpha_ratio']=a.raw; c['alpha_ratio_shrunk']=a['shr_0.3']; c.round(3).to_csv('chart_sharpe_ci.csv')
