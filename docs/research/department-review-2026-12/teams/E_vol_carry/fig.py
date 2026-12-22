import pandas as pd,json
d=pd.read_csv('all_results.csv');ex=json.load(open('extra.json'));o=[]
S='computed:run_e.py'
def a(l,v,u,s=S,n='exploratory, to 2021-12'):o.append(dict(label=l,value=v,unit=u,source=s,note=n))
for r in d.itertuples():
    k=f'{r.series} [{r.period}]'
    a(k+' excess Sharpe',round(r.sharpe,2),'ratio',n='exploratory; 95% CI '+r.ci);a(k+' max drawdown',round(100*r.maxdd,1),'%')
    if r.series!='SPY':
        a(k+' beta to SPY',round(r.beta,2),'ratio');a(k+' alpha',round(100*r.alpha_pa,2),'% per year',n=f'Newey-West t {r.alpha_t:.2f}')
    a(k+' worst day',round(100*r.worst_day,1),'%',n=r.worst_day_date);a(k+' worst month',round(100*r.worst_month,1),'%')
for w,x in ex['crash'].items():
    for n,v in x.items(): a(f'{n} return in window {w}',round(100*v,1),'%')
for w,x in ex['vrp'].items(): a(f'VIX^2 minus next-21d realised variance {w}',x['mean_spread_varpts'],'variance points',n=f"t {x['t']}, n {x['n']}, share positive {x['share_pos']}")
for l,v in [('PBP equal-beta blend 2008',-33.0),('PBP equal-beta blend Mar2020',-23.5),('XYLD equal-beta blend Mar2020',-28.2),('SVXY 5-6 Feb 2018',-88.4)]: a(l,v,'%','computed:check.py')
a('Rules or funds tried',10,'count',n='none dropped; 25 result rows')
for l,v,u,n in [('SPY option history 2005+',455,'USD one-time','web: historicaloptiondata.com/product/allspy/'),('SPX option history 1990+',849,'USD one-time','web: historicaloptiondata.com/product/allspx-sp-500'),('Norgate futures data',270,'USD per year','web: norgatedata.com/futurespackage.php'),('ORATS delayed data API',199,'USD, read as monthly','web: orats.com/data-api')]: a(l,v,u,'web',n)
json.dump(o,open('figures.json','w'),indent=1);print(len(o))
c=pd.read_csv('chart_vrp.csv');c.loc[c.series=='SPY','alpha_t']=float('nan');c.to_csv('chart_vrp.csv',index=False)
e=pd.read_csv('chart_vrp_equity.csv');print(e.groupby('series').agg({'date':['min','max'],'equity':'last'}))
