"""Scores (judgements, 1-5, 5 = best; decay 5 = little decay), base-rate arithmetic, figures.json."""
import csv, json
from statistics import NormalDist as N
A=[("Futures trend + carry (micro contracts)",4,3,3,3,5,5,"SG CTA Index net Sharpe 0.56 since 2000; the desk's own futures checks gave 0.41 (trend) and 0.38 (value/momentum/yield)"),
("Small-cap quality / profitability, long-only",3,3,4,4,5,1,"only theme with t>2 in step 3; institutions are size-limited, but the desk stays long equity"),
("Crypto funding / cash-and-carry",2,1,2,5,4,5,"averaged above 10% a year, now 3 to 5%, about the T-bill; no crypto shorting at Alpaca"),
("Closed-end fund discounts, tenders, rights",3,3,2,3,4,3,"strong gross evidence to 2011, capacity-limited; NAV history and EU access unsolved"),
("Insider purchases (Form 4)",2,2,4,4,4,2,"reaction lasts 2 to 3 sessions; portfolio skipping day 1 has no significant alpha"),
("Short interest / borrow fee as a long-only exclusion",3,3,4,3,4,1,"real, but earned on the short leg and lost to fees; only avoidance is usable"),
("Odd-lot tenders, small corporate actions",1,4,3,3,2,5,"true small-account priority; evidence is anecdotal, few events, tiny money"),
("FX carry (G10)",2,2,3,5,4,2,"free data, equity-like crash risk; no clean post-2008 net evidence found"),
("Post-earnings drift, earnings-day effects",2,2,4,3,4,2,"gone in large caps since 2006, in microcaps since about 2016; disputed"),
("Micro-cap anomalies in general (<200m USD)",2,3,3,4,3,2,"returns sit here but so do 1% a side costs"),
("Merger arbitrage",3,2,4,2,2,4,"spread fell more than 400 bp after 2002; needs a hand-built deal file"),
("Spin-offs",2,3,4,3,4,1,"mostly theses; sign depends on holding period"),
("Index changes, Russell reconstitution",1,1,3,4,4,3,"S&P addition effect from 7.4% (1990s) to under 1%"),
("Seasonal commodity spreads",1,2,2,3,3,5,"no net evidence found; commodity rules weakened after financialisation"),
("ETF flows, leveraged-ETF rebalancing",2,1,2,3,1,4,"effect shrinking, intraday, reverts next open"),
("Analyst revisions",2,1,4,1,3,2,"drift about zero 2003-2010; estimate history probably costs more than the budget"),
("Prediction markets",1,2,1,3,1,5,"German regulator: not licensable, participation prohibited")]
A=[(*a[:7],sum(a[1:7]),a[7]) for a in A]; A.sort(key=lambda a:-a[7])
w=csv.writer(open('chart_scan.csv','w')); w.writerow("area,evidence,decay,reachability,data,fit,independence,total,reason".split(',')); w.writerows(A)
for a in A: print(a[0],a[1:8])
n=N(); fig=[]
for s in (.3,.5):
    for y in (20,):
        pw=1-n.cdf(1.96-s*y**.5)
        for p in (.10,.15,.20):
            hit=p*pw; fp=(1-p)*.025; print(f"true SR {s}, {y}y, share real {p}: power {pw:.2f}, ideas per true pass {1/hit:.0f}, false share of passes {fp/(fp+hit):.2f}")
            if p==.15:
                fig+=[dict(label=f"Ideas tested per true pass (true Sharpe {s}, 20 years, 15% of ideas real)",value=round(1/hit),unit="ideas",source="computed:scan.py",note="arithmetic on assumed inputs; t>1.96 gate only, the desk's bar has more gates")
                     ,dict(label=f"Power at true Sharpe {s}, 20 years",value=round(pw,2),unit="probability",source="computed:scan.py",note="one-sided use of t>1.96")]
T=list(csv.DictReader(open('chart_factor_themes.csv')))
for r in T:
    for k,l in (("sharpe_2005_2021_longshort","long-short"),("sharpe_long_only_excess_mkt","long leg minus market")):
        fig.append(dict(label=f"{r['theme']}: Sharpe {l}, 2005-2021",value=float(r[k]),unit="Sharpe",source="computed:factor_themes.py",note="EXPLORATORY description of published JKP portfolios, gross, lag 0, long leg = top tercile, not tradable"))
q=[r for r in T if r['theme']=='quality'][0]
for k in ("t_longshort","t_long_only_excess","long_only_excess_pct_pa"): fig.append(dict(label="quality "+k,value=float(q[k]),unit="t" if k[0]=='t' else "% a year",source="computed:factor_themes.py",note="best of 13 themes, so the t is flattered; exploratory"))
fig+=[dict(label=l,value=v,unit=u,source="computed:factor_themes.py",note="exploratory, 2005-2021, gross") for l,v,u in
 [("JKP single factors with long-short t>=2",18,"of 153"),("JKP long legs with t>=2 versus market",23,"of 153"),("JKP median single-factor long-short Sharpe",.122,"Sharpe"),("OSAP value-weighted deciles: median long-short Sharpe",.118,"Sharpe (176 signals)"),("OSAP top decile minus market, median",-.037,"Sharpe (176 signals)"),("OSAP top deciles with t>=2 versus market",2.8,"% of 176 signals")]]
R="record:docs/research/next-level/results/"
fig+=[dict(label=l,value=v,unit=u,source=s,note=n_) for l,v,u,s,n_ in [
("xa_trend on 46 futures, 2008 to Mar 2024",.41,"Sharpe",R+"xa_trend/RESULT.md","95% -0.18 to 0.99; long or cash"),
("xs_premia on 36 futures, 1990 to Mar 2024",.38,"Sharpe",R+"xs_premia/RESULT.md","0.15 at double cost"),
("eq_composite net active return, development",-.24,"% a year",R+"eq_composite/RESULT.md","2006-2018"),
("New ideas passed in the December programme",0,"of 13","record:docs/research/next-level/results/","")]]
fig+=[dict(label=a[0]+": scan total",value=a[7],unit="of 30",source="computed:scan.py",note="judgement score") for a in A]
W=[("Decline of anomaly returns out of sample",26,"%","McLean, Pontiff 2016 JF"),("Decline of anomaly returns after publication",58,"%","McLean, Pontiff 2016 JF"),("Anomalies failing t 1.96",65,"% of 452","Hou, Xue, Zhang 2020 RFS"),("Anomalies failing multiple-testing hurdle",82,"% of 452","Hou, Xue, Zhang 2020 RFS"),("Anomalies that replicate (CAPM alpha)",82.4,"%","Jensen, Kelly, Pedersen 2023 JF, secondary summary"),("Average anomaly net of costs after publication",4,"bp a month","Chen, Velikov 2023 JFQA"),("Median anomaly, non-micro stocks after 2005, gross",7,"bp a month","Chen, Welch 2026, arXiv 2607.06502"),("SG CTA Index Sharpe since 2000",.56,"Sharpe","CFM blog, https://www.cfm.com/steady-trends-the-reality-of-cta-return-dispersion/"),("Sharadar bundle, full history",69,"USD a month","https://sharadar.com/subscribe")]
fig+=[dict(label=a,value=b,unit=c,source="web:"+d,note="external source, not a desk number") for a,b,c,d in W]
json.dump(fig,open('figures.json','w'),indent=1); print(len(fig))
