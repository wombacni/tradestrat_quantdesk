# ruff: noqa: E501
"""Look-ahead and cut checks: returns after a cut date are replaced by noise; every weight that is held up to
and including the day after the cut must stay the same. Run after any change: python check_lookahead.py"""

import calm
import combine
import lib
import numpy as np
import pandas as pd
import screen_risk as sr
import stagger
import yaml

rng = np.random.default_rng(0)
book, idx = lib.load("ndx5"), lib.fund("QQQ")
ind = lib.french("48_industry_portfolios_daily__vw_returns_daily").loc["2000":]


def noise(x, cut):
    y = x.astype(float).copy()
    y.loc[y.index > cut] = rng.normal(0, 0.03, y.loc[y.index > cut].shape)
    return y


for cut in map(pd.Timestamp, ("2008-10-31", "2011-08-15", "2020-03-31")):
    after = book.index[book.index.searchsorted(cut, side="right")]
    for name in sr.FORMS:
        a = sr.exposures(book, idx, ind, name).loc[:after]
        b = sr.exposures(noise(book, cut), noise(idx, cut), noise(ind, cut), name).loc[:after]
        assert np.allclose(a, b), (name, cut)
one = yaml.safe_load((lib.HERE / "books.yaml").read_text())["books"]["four_inv_vol"]
real = lib.load
w = combine.build(one, ["2006-01-03", "2012-12-31"])[1]
cut = pd.Timestamp("2010-06-30")
lib.load = lambda i, t=None: noise(real(i, t), cut) if t is None else real(i, t)
v = combine.build(one, ["2006-01-03", "2012-12-31"])[1]
assert np.allclose(w.loc[:cut - pd.Timedelta(days=1)], v.loc[:cut - pd.Timedelta(days=1)])
lib.load = real
for i, x in lib.records().items():
    if not i.startswith("_"):
        s = lib.load(i)
        hard = lib.HARD.get(x.get("family"), lib.HARD_DEFAULT)
        assert s.index[-1] <= min(pd.Timestamp(x["dev_end"]), hard), i
# pf_stagger and pf_calm: the quartered filter and the fund trend rules
for cut in map(pd.Timestamp, ("2008-10-31", "2011-08-15", "2020-03-31")):
    after = idx.index[idx.index.searchsorted(cut, side="right")]
    for v in ("S1", "S2", "S3"):
        assert np.allclose(stagger.exposure(idx, v).loc[:after], stagger.exposure(noise(idx, cut), v).loc[:after]), (v, cut)
    days = idx.loc["2008":].index
    a = calm.trend(calm.SLOTS, days)[1].loc[:after]
    fund = lib.fund
    lib.fund = lambda s, fund=fund, cut=cut: noise(fund(s), cut)
    b = calm.trend(calm.SLOTS, days)[1].loc[:after]
    lib.fund = fund
    assert np.allclose(a, b), ("trend5", cut)
print("no look-ahead in", len(sr.FORMS), "forms, the quartered filters, the fund trend and the book weights; every series ends in development")
