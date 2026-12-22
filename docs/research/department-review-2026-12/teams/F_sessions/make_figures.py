import pandas as pd, json
O='<teams>/F_sessions/'; F=[]
S='computed:'+O+'sessions.py'; U='computed:'+O+'followup.py'
def add(l,v,u,s,n=''): F.append(dict(label=l,value=round(float(v),3),unit=u,source=s,note=n))
N=pd.read_csv(O+'t_overnight_net.csv')
for a in ['SPY','QQQ','IWM','DIA','TLT','GLD','EFA','EEM','_iGDAXI']:
    r=N[(N.asset==a)&(N.period=='2010-2021')].iloc[0]; n='2010-2021, exploratory'
    add(f'{a} overnight return, gross',r.on_gross*100,'% a year',S,n);add(f'{a} intraday return, gross',r.id_gross*100,'% a year',S,n)
    add(f'{a} overnight only, net Sharpe',r.net_sr,'Sharpe',S,n+f', {r.cost_side_bp} bp a side');add(f'{a} overnight only, Sharpe at 0.5 bp a side',r.sr_at_0p5bp,'Sharpe',S,n+', optimistic cost');add(f'{a} buy and hold Sharpe',r.bh_sr,'Sharpe',S,n);add(f'{a} overnight break-even cost',r.breakeven_side_bp,'bp a side',S,n)
I=pd.read_csv(O+'t_ibs_pooled.csv')
for _,r in I.iterrows():
    for k in ['on','id']: add(f'IBS<0.2 next-session {"overnight" if k=="on" else "intraday"} leg, {r.timing}, {r.period}',r[k+'_bp'],'bp',U,f't {r[k+"_t"]:.2f}, {int(r.event_days)} days; other days {r["other_"+k+"_bp"]:.1f} bp; gross')
M=pd.read_csv(O+'t_intraday_momentum.csv')
for _,r in M[M.predictor.isin(['r1_from_prev_close','rest_of_day'])].iterrows():
    add(f'Last half hour, {r.asset}, {r.predictor}, gross',r.gross_bp,'bp a trade',S,f't {r.t_gross:.2f}, n {r.n}, from {r["first"]} to 2021');add(f'Last half hour, {r.asset}, {r.predictor}, net Sharpe',r.net_sr,'Sharpe',S,'2.5 bp round trip (DAX CFD), 2 bp (SPY, QQQ)')
A=pd.read_csv(O+'t_dax_last_half_hour.csv').iloc[1]
add('DAX last half hour, fill 17:01, net Sharpe at 1.5 points',A['netSR_1.5pt'],'Sharpe',U,'post hoc follow-up; 95% bootstrap [0.10, 1.55]; futures cost assumption from docs/STRATEGIES.md');add('same, excluding 2020',A['ex2020_1.5pt'],'Sharpe',U);add('same, at 3 points (CFD)',A['netSR_3pt_CFD'],'Sharpe',U);add('same, break-even',A['breakeven_pts'],'points round trip',U)
C=pd.read_csv(O+'t_calendar_full.csv')
for e in ['turn_of_month_-1_+3','fomc_day','fomc_presser_day','cpi_day','jobs_day','opex_week']:
    r=C[(C.effect==e)&(C.asset=='SPY')&(C.period=='2010-2021')].iloc[0]; add(f'SPY {e}',r.mean_bp_per_day,'bp a day',S,f'2010-2021; other days {r.other_bp:.1f} bp; t of difference {r.t_stat:.2f}; n {r.n}; net Sharpe {r.net_sharpe:.2f}')
P=pd.read_csv(O+'t_prefomc_windows.csv')
for a in ['SPY','QQQ']:
    r=P[(P.window.str.contains('to open'))&(P.asset==a)&(P.period=='2010-2021')].iloc[0]; add(f'{a} night before FOMC day',r.bp,'bp',S,f'2010-2021, t {r.t_mean:.2f}, n {r.n}, net Sharpe {r.net_sr:.2f}')
add('Tests in the main run',265,'count',S);add('Follow-up looks after seeing results',30,'count',U);add('Tradable tests with a net return significant after Benjamini-Hochberg (10%, one-sided)',0,'count',U,'of 231')
json.dump(F,open(O+'figures.json','w'),indent=1);print(len(F))
