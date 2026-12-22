"""Re-analysis of saved (already published) paths: excess Sharpe at base and double cost. Read-only."""
import pandas as pd, numpy as np
b='<repo>/data/store/nl_results/'
def sr(x): return x.mean()/x.std()*np.sqrt(252)
for f,key in [('rb_core/dev_daily.parquet',None),('rb_core/locked_daily.parquet',None),('xa_trend/dev_daily.parquet',None),('xa_trend/locked_daily.parquet',None),
              ('muni_cef_january/dev_daily.csv',None),('muni_cef_january/locked_daily.csv',None),('index_reversal_live/dev_daily.csv','1540'),('index_reversal_live/locked_daily.csv','1540'),
              ('ind_trend/read_20261222T021129Z/locked_candidate_daily.parquet',None)]:
    d=pd.read_parquet(b+f) if f.endswith('parquet') else pd.read_csv(b+f)
    if key: print(f, round(sr(d[key+'_excess']),3), round(sr(d[key+'_excess_2x']),3), len(d)); continue
    col=next((c for c in ['path','series','book'] if c in d.columns),None)
    if col is None: print(f,list(d.columns),len(d),round(sr(d['excess']),3),round(sr(d['excess_2x']),3)); continue
    names=d[col].unique()
    g=[n for n in names if 'grid' in str(n) or str(n) in('rule','trend')]
    print(f,[str(n) for n in names][:4],'->',g)
    for n in g:
        s=d[d[col]==n]
        if col=='book':  # grid average = equal mean of the cells' daily returns
            s=s.groupby('date')[['excess','excess_2x']].mean()
        print('   ',n,round(sr(s['excess']),3),round(sr(s['excess_2x']),3),len(s))
