"""Team C follow-up, exploratory, NEW variants on data to 2021-12-31 only: decision-minute curve; next-open execution; paired differences (existing records, full period)."""
import io,contextlib
with contextlib.redirect_stdout(io.StringIO()): exec(open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'ibs_analysis.py')).read())
D='2021-12-31'
def pboot(x,y,n=2000,b=10,seed=1):
    rng=np.random.default_rng(seed);A=np.c_[x,y];N=len(A);o=[]
    for _ in range(n):
        st=rng.integers(0,N,N);new=rng.random(N)<1/b;new[0]=True;g=np.maximum.accumulate(np.where(new,np.arange(N),0));z=A[(st[g]+np.arange(N)-g)%N];s_=z.mean(0)/z.std(0)*252**.5;o.append(s_[0]-s_[1])
    return np.percentile(o,[2.5,97.5]).round(2)
B={k:book(cut16(p)) for k,p in(('lag0',Q0),('1540',Pi),('lag1',Q1))}
for a_,b__ in(('lag0','1540'),('1540','lag1'),('lag0','lag1')):
    x,y=B[a_]['2016-01-04':],B[b__]['2016-01-04':];print('paired',a_,'-',b__,round(sh(x)-sh(y),2),pboot(x,y))
rows=[];cur={}
for off in range(60,1,-2):
    K=iday(TWO,off); P=cut16(pos(K['px'],K['hi'],K['lo'],K['px'].notna())); b=book(P)['2016-01-04':D]; cur[off]=b; t=trades(P.loc[:D])
    rows.append(dict(minutes_before_close=off,sharpe_dev=round(sh(b),3),avg_trade_bp=round(t.net.mean()*1e4,1),n_trades=len(t)))
q=pd.DataFrame(rows);q.to_csv(T+'/chart_ibs_decision_minute.csv',index=False);print(q.to_string())
print('12 vs 22 paired',pboot(cur[12],cur[22]),' 20 vs 22 days differing',(cur[20]!=cur[22]).sum())
# next-open: official IBS at close t, trade at open t+1
OO=O.shift(-1)/O-1   # open t -> open t+1
def openbook(P,mult=1,r=None,cost=COST):
    # P row t known after close t; held from open t+1. return on day t+1 = open->close on new, etc.; do it in open-to-open, booked at open t+2 -> index t+1
    W=P*.25; h=W.shift(1).fillna(0); r=O.shift(-1)/O-1; to=(h-h.shift(1).fillna(0)).abs()
    return ((h*r[P.columns].fillna(0)).sum(axis=1)-h.sum(axis=1)*rf-(to*cost[P.columns]*mult).sum(axis=1))
Oc=O
d_=lambda x,a:x[a:'2021-12-30']
spy=ret['SPY']-rf
def alpha(x,a):
    x=d_(x,a); m=(O['SPY'].shift(-1)/O['SPY']-1-rf).reindex(x.index); X=np.c_[np.ones(len(x)),m]; be=np.linalg.lstsq(X,x,rcond=None)[0]; e=x-X@be; XX=np.linalg.inv(X.T@X); u=X*e.to_numpy()[:,None]; S=u.T@u
    for l in range(1,6): g=u[l:].T@u[:-l]; S+=(1-l/6)*(g+g.T)
    return be[0]*252,be[0]/np.sqrt((XX@S@XX)[0,0])
for cols in(ALL,TWO):
    P=P0[cols]
    for a in('2000-06-01','2008-01-01','2016-01-04'):
        x=openbook(P); print('NEXT-OPEN',len(cols),a,'sharpe',round(sh(d_(x,a)),2),boot(d_(x,a)),'2x',round(sh(d_(openbook(P,2),a)),2),'alpha,t',alpha(x,a),'| lag1 close',round(sh(book(P1[cols])[a:D]),2),'lag0',round(sh(book(P)[a:D]),2))
R4=['MDY','IJR','RSP','VTI']
e=store.read_daily(R4,start='2000-01-01',fields=('open','high','low','close')); 
if set(R4)<=set(e['close'].columns):
    x_=mi.ibs_positions(e['close'],e['high'],e['low'],e['high'].shift(1),.15,'ibs_gt_0.5',None,None); O2=e['open']; h=(x_*.25).shift(1).fillna(0); r=(O2.shift(-1)/O2-1).fillna(0); rr=rf.reindex(h.index).fillna(0)
    for m in(5,10):
        z=(h*r).sum(axis=1)-h.sum(axis=1)*rr-((h-h.shift(1).fillna(0)).abs()*m/1e4).sum(axis=1); print('NEXT-OPEN fresh four',m,'bp',round(sh(z['2003-06-01':'2021-12-30']),2),boot(z['2003-06-01':'2021-12-30']))
print('trade events: unique entry days lag0',t0.entry.nunique(),'trades',len(t0),'1540',trades(cut16(Pi)).entry.nunique())
# half days
hd=[x for x in valid[s16].index if (lambda z:len(z)>0 and (z.index.hour*60+z.index.minute).max()<13*60+5)(store.read_intraday_1min('SPY',start=str(x.date()),end=str(x.date())))] if False else None
b=store.read_intraday_1min('SPY',start='2016-01-01');mx=pd.Series(b.index.hour*60+b.index.minute,index=b.index).groupby(b.index.normalize()).max();hd=mx.index[mx<800];print('half days',len(hd),'1540-form (12:40) entries',int(e4.reindex(hd).stack().fillna(False).astype(bool).sum()),'missing 1540 days',int((~valid[s16].all(axis=1)).sum()))
adv=(d['close_raw']*store.read_daily(ALL,start='2000-01-01',fields=('volume',))['volume'])['2026-06-01':].median();print('ADV USD m',(adv/1e6).round())
print('price',d['close_raw'].iloc[-1].to_dict())
