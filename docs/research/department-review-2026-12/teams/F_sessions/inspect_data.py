import pandas as pd,glob,os
r='<repo>/data/store/'
for t in 'SPY QQQ IWM DIA XLK XLF XLE XLV XLI XLP XLY XLU XLB TLT GLD EFA EEM _VIX _iGDAXI _GDAXI BIL SHY'.split():
    p=r+f'daily/{t}.parquet'
    if os.path.exists(p):
        d=pd.read_parquet(p); print(t,len(d),d.index.min() if d.index.name else '',list(d.columns)); 
        if t in('SPY','_VIX'): print(d.head(3),d.tail(2))
    else: print(t,'missing')
for f in glob.glob(r+'intraday/*/2018.parquet'):
    d=pd.read_parquet(f); print(f,d.shape); print(d.head(3)); print(d.index.dtype)
for f in glob.glob(r+'ext/calendars/**/*.*',recursive=True)[:20]:
    print(f)
    if f.endswith('parquet'):
        d=pd.read_parquet(f); print(d.shape); print(d.head(3))
    else: print(open(f).read()[:400])
