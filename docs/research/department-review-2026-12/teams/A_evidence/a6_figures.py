from common import *
s=pd.read_csv('stats.csv').set_index('id'); c=pd.read_csv('credibility.csv').set_index('id'); b=pd.read_csv('bayes.csv'); p=pd.read_csv('power_full.csv').set_index('id'); f=pd.read_csv('factors.csv'); m=pd.read_csv('multiple_testing.csv'); k=pd.read_csv('paper_bands.csv').set_index('id'); o=pd.read_csv('rule_oc.csv')
F=[]
def a(l,v,u,src,n=''): F.append({'label':l,'value':round(float(v),4),'unit':u,'source':'computed:'+OUT+src,'note':n})
N='exploratory; full out-of-sample record to 2026-12-11, net, excess of T-bill'
for i,r in s.iterrows():
    for q,l in [('sr_full','excess Sharpe, full'),('lo_full','excess Sharpe, 95% low'),('hi_full','excess Sharpe, 95% high'),('sr_pre','excess Sharpe, before 2022'),('sr_post','excess Sharpe, 2022 on'),('ar_full','alpha ratio')]: a(f'{i}: {l}',r[q],'ratio','a1_stats.py',N)
    a(f'{i}: alpha a year',r.alpha_full*100,'%','a1_stats.py',N); a(f'{i}: alpha t',r.at_full,'t','a1_stats.py','Newey-West, 21 lags')
    a(f'{i}: worst drawdown',r.maxdd*100,'%','a1_stats.py','total return'); a(f'{i}: best 10 days share of profit',r.best10_share*100,'%','a1_stats.py','sum of excess returns')
    a(f'{i}: skew',r['skew'],'','a1_stats.py'); a(f'{i}: excess kurtosis',r.exkurt,'','a1_stats.py')
    x=b[(b.id==i)&(b.metric=='sr')].iloc[0]; a(f'{i}: shrunk Sharpe',x['shr_0.4'],'ratio','a3_power_bayes.py','prior N(0,0.4)'); a(f'{i}: P(Sharpe>0.3)',x['P3_0.4']*100,'%','a3_power_bayes.py','prior N(0,0.4)')
    a(f'{i}: P(Sharpe>0.3), 2022 on only',x['P3_post']*100,'%','a3_power_bayes.py','prior N(0,0.4)')
    a(f'{i}: P(alpha ratio>0.3)',c.P_AR3[i]*100,'%','a5_extra.py','prior N(0,0.3)'); a(f'{i}: P(alpha ratio>0.3), stressed',c.P_AR3_stress[i]*100,'%','a5_extra.py','double cost, development years half weight, 2.5 points survivorship off the two stock momentum books')
    for q,l in [('yrs_sharpe','years to prove Sharpe>0, at estimate'),('yrs_sharpe_half','years to prove Sharpe>0, at half'),('yrs_alpha_ratio','years to prove alpha>0, at estimate'),('yrs_alpha_ratio_half','years to prove alpha>0, at half')]: a(f'{i}: {l}',p[q][i],'years','a3_power_bayes.py','80% power, 5% one-sided')
    a(f'{i}: power of 12-month alpha test',p['pw_alpha_ratio_1y'][i]*100,'%','a3_power_bayes.py','if the estimate is true')
    a(f'{i}: deflated Sharpe, 1450 trials',m[(m.id==i)&(m.m=='sharpe')].dsr_1450.iloc[0],'probability','a3_power_bayes.py','null variance'); a(f'{i}: deflated alpha ratio, 1450 trials',m[(m.id==i)&(m.m=='alpha')].dsr_1450.iloc[0],'probability','a3_power_bayes.py','null variance')
for i,mod in [('mom_rot_ndx100','QQQ+MOM'),('mom_rot_ndx100','FF5+MOM'),('portfolio_core','QQQ+MOM'),('mom_rot_sp500','FF5+MOM')]:
    for _,x in f[(f.id==i)&(f.model==mod)&(f.window!='pre2022')].iterrows(): a(f'{i}: alpha vs {mod}, {x.window}',x.alpha*100,'% a year','a2_factors.py',f't {x.t:.2f}; factors end 2026-10-30')
for i,r in k.iterrows(): a(f'{i}: tripwire, 12-month drawdown at 1% level',r.dd1_12m*100,'%','a4_paper_rules.py','record bootstrap; reversal is the SPY/QQQ record, live book holds four ETFs; dual momentum from the 21 Dec file')
for y,v in [('6 months',3.52),('12 months',2.49),('5 years',1.11),('10 years',.79)]: a(f'smallest Sharpe detectable in {y}',v,'ratio','a3_power_bayes.py','80% power')
a('Sharpe needed for deflated 0.95, 16 years, 5015 trials',1.32,'ratio','a3_power_bayes.py');a('Sharpe needed for deflated 0.95, 16 years, 1450 trials',1.24,'ratio','a3_power_bayes.py')
a('SPY excess Sharpe in the core window',s.bsr_full.portfolio_core,'ratio','a1_stats.py');a('SPY deflated Sharpe in the core window, 1450 trials',.42,'probability','a3_power_bayes.py')
a('15:40 reversal: alpha without 2020 and 2022',.06,'% a year','a5_extra.py','t 0.07; excluded years picked after seeing them')
for _,x in o[o.rule.str.startswith('annual')&o.true_AR.isin([0,.5])].iterrows():
    a(f'proposed rule, true alpha ratio {x.true_AR}: stopped within 3 years',x.stop3y*100,'%','a4_paper_rules.py','simulation, futility and promotion rules only'); a(f'proposed rule, true alpha ratio {x.true_AR}: promoted within 10 years',x.grad10y*100,'%','a4_paper_rules.py')
json.dump(F,open('figures.json','w'),indent=1); print(len(F))
