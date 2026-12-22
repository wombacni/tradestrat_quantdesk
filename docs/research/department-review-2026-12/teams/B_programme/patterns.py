"""Group the corrected 30-strategy table (docs/STRATEGIES.md, markers T:main). Class assignment is this team's judgement."""
import re, statistics as st
txt=open('<repo>/docs/STRATEGIES.md').read()
rows=txt.split('<!-- T:main -->')[1].split('<!-- /T -->')[0].strip().split('\n')[2:]
def num(s):
    m=re.search(r'-?\d+\.\d+',s.replace('−','-')); return float(m.group()) if m else None
R={}
for r in rows:
    c=[x.strip() for x in r.strip('|').split('|')]
    n=c[0].split('`')[1]
    R[n]=dict(head=num(c[2]),metric='IR' if '(IR)' in c[2] else 'SR',dbl=num(c[3]),at=num(c[7].split('(')[1]),alpha=num(c[7]),verdict=c[10])
G={'stock-level':'mom_rot_ndx100 mom_rot_sp500 pullback_stocks_st qm_breakout qm_episodic_pivot qm_parabolic_short resid_reversal_sp500 sector_rel_high_leaders sector_rel_resid_mom sector_rel_reversal_conditioned sector_rel_reversal_event sector_rel_reversal_monthly swing_ndx100 swing_sp500 pairs_distance',
   'ETF/index/futures level':'dual_momentum_etf mom_rot_sectors meanrev_etf_opt_1540 meanrev_etf_opt meanrev_etf_book meanrev_etf_fresh meanrev_index_etf vix_term_regime vix_vrp_spy vix_spike_spy open_eu_orb open_us_orb orb_dax_futures pairs_coint',
   'combined book':'portfolio_core portfolio_multi'}
for g,v in G.items():
    v=v.split(); al=[R[n]['alpha'] for n in v]; 
    sr=[R[n]['head'] for n in v if R[n]['metric']=='SR']
    print(g,len(v),'| alpha>0:',sum(a>0 for a in al),'| median alpha',st.median(al),'| alpha t>=1.5:',sum(R[n]['at']>=1.5 for n in v),'| SR-metric n',len(sr),'median',round(st.median(sr),2),'| head<=0:',sum(R[n]['head']<=0 for n in v))
print(len(R))
