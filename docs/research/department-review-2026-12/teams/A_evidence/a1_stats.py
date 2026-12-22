from common import *
rows=[];roll=[];chk=[]
for i in IDS:
    d=load(i); s=json.load(open(S+f'local-2026-12-22/{i}/summary.json'))
    r={'id':i,'start':d.index[0].date(),'end':d.index[-1].date(),'n':len(d),'years':len(d)/ANN}
    pre,post=d[:'2021'],d['2022':]
    for k,x in [('full',d),('pre',pre),('post',post)]:
        b=boot(x.ex); r[f'sr_{k}']=sr(x.ex); r[f'lo_{k}'],r[f'hi_{k}']=np.percentile(b,[2.5,97.5]); r[f'se_{k}']=b.std()
        r[f'bsr_{k}']=sr(x.b)
        be,t,rv,r2=nw(x.ex,x[['b']].values)
        e=x.ex-be[1]*x.b
        r[f'alpha_{k}']=be[0]*ANN; r[f'at_{k}']=t[0]; r[f'beta_{k}']=be[1]; r[f'ar_{k}']=be[0]*ANN/rv
        ba=boot(e); r[f'ar_se_{k}']=ba.std()
        r[f'ir_{k}']=sr(x.act); r[f'ir_se_{k}']=boot(x.act).std()
        r[f'vol_{k}']=x.ex.std()*np.sqrt(ANN)
    w=(1+d.tot).cumprod(); dd=w/w.cummax()-1; r['maxdd']=dd.min(); r['dd_date']=dd.idxmin().date()
    r['skew']=d.ex.skew(); r['exkurt']=d.ex.kurt()
    top=d.ex.nlargest(10); r['best10_share']=top.sum()/d.ex.sum(); r['sr_ex_best10']=sr(d.ex.drop(top.index)); r['worst10_share']=d.ex.nsmallest(10).sum()/d.ex.sum()
    e=d.ex-r['beta_full']*d.b; r['best10_alpha_share']=e.nlargest(10).sum()/e.sum()
    rows.append(r)
    m=d.ex.rolling(756).mean()/d.ex.rolling(756).std()*np.sqrt(ANN); m=m.dropna().resample('ME').last()
    roll+= [(x.date(),i,round(v,4)) for x,v in m.items()]
    for lab,(a,z),blk in [('headline',s['period'],s),('holdout',s['holdout']['period'],s['holdout'])]:
        x=d[a:z]; rec=blk['excess_sharpe']; mine=sr(x.ex)
        o={'id':i,'window':lab,'rec_excess_sr':rec,'mine':mine,'diff':mine-rec,'rec_alpha':blk['alpha_ann'],'mine_alpha':nw(x.ex,x[['b']].values)[0][1-1]*ANN}
        if s['metric']=='information_ratio': o.update(rec_ir=blk['point'],mine_ir=sr(x.act))
        chk.append(o)
r=pd.DataFrame(rows); r.to_csv(OUT+'stats.csv',index=False)
pd.DataFrame(chk).round(4).to_csv(OUT+'check_vs_records.csv',index=False)
pd.DataFrame(roll,columns=['date','id','rolling_3y_sharpe']).to_csv(OUT+'chart_rolling.csv',index=False)
pd.set_option('display.width',250,'display.max_columns',99,'display.max_rows',200)
print(r.set_index('id').T.to_string()); print(pd.DataFrame(chk).round(3).to_string())
