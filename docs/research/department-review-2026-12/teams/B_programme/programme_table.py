"""13 candidates: all values from docs/research/next-level/results/<id>/RESULT.md unless noted (computed: double_cost.py)."""
import csv
cols='id,asset_class,dev_sharpe,locked_sharpe,lo,hi,double_cost,failure_class,double_cost_dev,dsr,note'.split(',')
rows=[
['crypto_trend','crypto',1.57,0.54,-0.52,1.45,0.36,'iv',1.47,'>0.99',''],
['eq_composite','US stocks (published portfolios)',-0.20,0.23,-0.54,1.04,'','i',"",0.00,'Sharpe of active return vs market; double cost only as return a year: -0.44% dev, +0.36% locked'],
['ind_trend','US industry portfolios',0.61,0.55,-0.11,1.17,0.51,'iii',0.58,0.98,'locked double cost computed'],
['index_reversal_live','US index ETFs (intraday price)',0.75,0.59,0.14,1.09,0.50,'iii',0.64,0.65,'locked double cost computed'],
['loser_eom','US stocks long/short vs SPY',-0.05,-0.11,-0.82,0.65,-0.28,'ii',-0.22,0.16,''],
['mom_div','US large-cap stocks',0.50,0.37,-0.33,1.08,0.35,'iii',0.49,0.96,''],
['multi_premium','multi-asset portfolio',1.09,0.78,0.19,1.42,0.70,'v',1.01,0.99,'locked not blind'],
['muni_cef_january','muni closed-end funds',1.10,0.48,-0.67,1.54,0.25,'iv',0.96,'>0.99','locked double cost computed'],
['rb_core','multi-asset ETFs',0.75,0.65,0.03,1.32,0.65,'iii',0.74,0.93,'locked double cost computed'],
['stockbond_flow','equity/Treasury long-short',0.15,-0.05,-1.13,0.95,-0.45,'ii',-0.10,0.19,''],
['tsy_eom','US Treasury ETFs',0.71,0.44,-0.15,1.04,0.13,'vi',0.41,0.96,''],
['xa_trend','multi-asset ETF trend',0.56,0.46,-0.18,1.14,0.40,'iii',0.50,0.63,'locked double cost computed'],
['xs_premia','40 ETFs market neutral',-0.71,-0.42,-1.19,0.50,-0.53,'i',-0.84,0.00,'']]
import os
with open(os.path.join(os.path.dirname(__file__),'chart_programme.csv'),'w') as f:
    w=csv.writer(f); w.writerow(cols); w.writerows(rows)
d=[r for r in rows if r[2]>0]
import statistics as s
print(len(d), sum(r[3]<r[2] for r in d), 'median ratio', s.median(r[3]/r[2] for r in d), 'locked CI>0', [r[0] for r in rows if r[4]>0])
