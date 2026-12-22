"""Team C, exploratory: month-end offset of the frozen 6-1 top-5 rotations, data to 2021-12-31 only. Signal close t-1, fill close t."""
import sys,os
R='<repo>';sys.dont_write_bytecode=True
os.environ['QUANTDESK_STORE']=R+'/data/store';sys.path[:0]=[R,R+'/scripts'];os.chdir(R)
import numpy as np,pandas as pd,yaml
import research_momentum_rotation as RM
from quantdesk.strategies import momentum_rotation as MR
T=os.path.dirname(os.path.abspath(sys.argv[0])) if os.path.isabs(sys.argv[0]) else '<teams>/C_execution'
CFG=yaml.safe_load(open(R+'/config/research/momentum_rotation.yaml'))
orig=MR.rebalance_dates;OFF=0
def shifted(index,freq='monthly'):
    d=orig(index,freq);idx=pd.DatetimeIndex(index);k=idx.get_indexer(d)+OFF;return pd.DatetimeIndex(idx[k[(k>=0)&(k<len(idx))]]).unique()
MR.rebalance_dates=shifted
rows=[]
for sid,a in(('mom_rot_ndx100','2010-03-01'),('mom_rot_sp500','2005-01-03')):
    data=RM.Data(CFG['strategies'][sid],CFG,'2021-12-31');b=data.bench[CFG['strategies'][sid]['benchmark']]
    p=dict(signal='mom_6_1',top_n=5,overlay='none',buffer=1.0,weighting='inv_vol' if 'sp500' in sid else 'equal',lag=1)
    nets={}
    for OFF in(-3,-1,0,1,3):
        s=RM.Runner(data,CFG).sim(p);s=s[a:'2021-12-31'];n=MR.net_returns(s,5);n2=MR.net_returns(s,10);nets[OFF]=n;bb=b.reindex(n.index)
        rows.append(dict(book=sid,offset=OFF,cagr=RM.cagr(n),ir=RM.info_ratio(n,bb),ir2x=RM.info_ratio(n2,bb),sharpe=RM.sharpe(n),max_dd=RM.max_dd(n),turnover=s.turnover.mean()*252,cost_pa=s.turnover.mean()*252*5e-4,gross_excess_pa=(MR.net_returns(s,0)-bb).mean()*252))
    m=pd.DataFrame(nets).mean(axis=1);rows.append(dict(book=sid,offset='mean of 5 (tranches)',cagr=RM.cagr(m),ir=RM.info_ratio(m,b.reindex(m.index)),sharpe=RM.sharpe(m),max_dd=RM.max_dd(m)))
    for k in(-3,-1,1,3):
        z=nets[k]-nets[0];print(sid,'offset',k,'minus 0: pa',round(z.mean()*252,4),'t',round(z.mean()/z.std()*len(z)**.5,2))
q=pd.DataFrame(rows);print(q.round(3).to_string());q.to_csv(T+'/chart_mom_offset.csv',index=False)
