# ruff: noqa
"""momentum-r08: why step 0 missed the record. Run with the folder that holds `code/pressure` and `code/intraday_stocks` (copies of the old programs of
scripts/research/search with their scratch path replaced, run in the order reduce, lib, reduce, build). Counts only; no return."""
import sys
F = sys.argv[1]; sys.path.insert(0, F + "/code/pressure")
from lib import *
B=Base(); w=B.w; yc=sh(w["price"],1)
B.ok=(B.grp>0)&(yc>=5)&(B.dv>=5e6)&(B.sig>0)&np.isfinite(w["last"]); B.ok[:B.i0]=False
ok=B.ok&(w["act"]<=.001)&~sh(B.susp.astype("float32"),1).astype(bool)
g=(w["pre_last"]/yc-1)/B.sig; s=w["pre_dv"]/B.dv
m=(g<=-.75)&(s>.02)&(w["earn"]>0)&ok
fill=m&np.isfinite(w["F0931"])
print("old selection",m.sum(),"with a 9:31 price",fill.sum(),"days",int((fill.sum(1)>0).sum()),"years",(len(w.days)-B.i0)/252)
r,c=np.nonzero(fill)
pd.DataFrame({"date":w.days[r],"label":w.names[c]}).to_parquet(F + "/old_sel.parquet")
z=pd.read_parquet(STORE/"nl_results/center/mo_r08/look_frame.parquet"); z=z[(z.form=="old")&(z.g<=-.75)&(z.share>.02)&z.res]
o=pd.read_parquet(F + "/old_sel.parquet")
j=z.merge(o,on=["date","label"],how="outer",indicator=True); print(j._merge.value_counts().to_dict())
x=j[j._merge=="left_only"]; ri,ci=w.days.get_indexer(x.date),w.names.get_indexer(x.label)
print("share unknown to the old program",int((ci<0).sum()))
k=ci>=0; ri,ci=ri[k],ci[k]
T={"grp":B.grp>0,"yc":yc>=5,"dv":B.dv>=5e6,"sig":B.sig>0,"last":np.isfinite(w["last"]),"act":w["act"]<=.001,"susp":~sh(B.susp.astype("float32"),1).astype(bool),"g":g<=-.75,"share":s>.02,"earn":w["earn"]>0,"fill":np.isfinite(w["F0931"])}
print("which line of the old program drops the extra cases:",{n:int((~v[ri,ci]).sum()) for n,v in T.items()})
print("shares:",x.label.nunique(),"with a year in the label",int(x.label.str.contains("@").sum()),"by year",x.date.dt.year.value_counts().to_dict())

# ---- after the selection: what the old statistics function leaves out
np.seterr(all="ignore")
o=pd.read_parquet(F + "/old_sel.parquet")
r,c=w.days.get_indexer(o.date),w.names.get_indexer(o.label)
C=B.cost(5)+B.cost(370); bad=~np.isfinite(C[r,c])
print("cost unknown",bad.sum(),"of",len(o))
yc=sh(w["price"],1)
print("listed today (member of a size group and third)",{"third 0":int((B.third[r,c]==0).sum()),"price today under 5":int((w["price"][r,c]<5).sum()),"return today unknown":int((~np.isfinite(w["ret"][r,c])).sum())})
k=B.third[r,c]==0
print("of the third-0 cases: price today under 5",int((w["price"][r,c][k]<5).sum()),"; no third, so no like shares, so left out:",int(k.sum()),"; days left",o.date[~k].nunique(),"a year",round((~k).sum()/((len(w.days)-B.i0)/252),1))
f=pd.read_parquet(STORE/"nl_results/center/mo_r08/look_frame.parquet"); f=f[(f.form=="old")].merge(o,on=["date","label"])
print("of my 1806: price of the last close between 5 and 6 dollars",int((f.yc<6).sum()))
o.assign(out=k).to_parquet(F + "/old_sel.parquet")
