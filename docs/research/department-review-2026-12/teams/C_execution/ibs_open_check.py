"""Team C, exploratory: checks of the next-open form (<=2021), 15:38 flags against official bar, share of positions."""
import io,contextlib,os
with contextlib.redirect_stdout(io.StringIO()): exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'ibs_analysis.py')).read())
f=(C/d['close_raw'])[TWO]
bars={t:store.read_intraday_1min(t,start='2016-01-01',end='2021-12-31') for t in TWO}
def px_at(m): return pd.DataFrame({t:(lambda b:b.groupby(b.index.normalize())['open'].first())(b[(b.index.hour*60+b.index.minute)>=m]) for t,b in bars.items()}).reindex(C.index)*f
def ob(P,X,mult=1):
    h=(P*.25).shift(1).fillna(0);r=(X.shift(-1)/X-1).fillna(0);to=(h-h.shift(1).fillna(0)).abs()
    return ((h*r).sum(axis=1)-h.sum(axis=1)*rf-(to*COST[TWO]*mult).sum(axis=1))['2016-01-04':'2021-12-30']
for nm,X in(('daily open',O[TWO]),('09:30 bar open',px_at(570)),('09:35',px_at(575)),('10:00',px_at(600))): print(nm,'sharpe',round(sh(ob(P0[TWO],X)),2))
x=(O[TWO]/px_at(570)-1)['2016-01-04':'2021-12-30'].stack().dropna()*1e4;print('daily open vs 09:30 bar bp abs mean',x.abs().mean())
b=ob(P0[TWO],O[TWO]);print('best10 removed sum',b.sum(),b.sum()-b.nlargest(10).sum(),'ex2020',sh(b[b.index.year!=2020]))
K=iday(TWO,22);xk=mi.ibs(K['px'],K['hi'],K['lo'])[s16];x0_=mi.ibs(C[TWO],H[TWO],L[TWO])[s16]
print('15:38 vs official: entry flag differs',((xk<.15)!=(x0_<.15)).stack().mean(),'exit flag differs',((xk>.5)!=(x0_>.5)).stack().mean(),'either, any of 2 symbols per day',(((xk<.15)!=(x0_<.15))|((xk>.5)!=(x0_>.5))).any(axis=1).mean(),'per symbol-day either',(((xk<.15)!=(x0_<.15))|((xk>.5)!=(x0_>.5))).stack().mean())
