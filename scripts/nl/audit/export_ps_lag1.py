# ruff: noqa: E501
"""Write the lag-1 path of qm_parabolic_short (worker C's engine) to audit/lag1_parabolic_returns.csv."""
import rederive_stock as s

pre = s.grid_prep(s.ps_prepare(dict(s.PS_CODE, move_small=2.0, up_days=3, move_large=0.5)), 3.0, 3, 0.5)
pre["cands"] = [c for lst in pre["by_day"].values() for c in lst]
p = s.ps_sim(s.lag1_prep(pre, "red_high"), s.PS_CODE)["path"].ret.loc["2004":]
p.rename("ret").rename_axis("date").to_csv(s.Path(s.__file__).resolve().parents[3] /
                                           "docs/research/next-level/audit/lag1_parabolic_returns.csv",
                                           float_format="%.8g")
print(len(p), s.sharpe(p.loc[:"2023"]), s.sharpe(p.loc["2024":]))
