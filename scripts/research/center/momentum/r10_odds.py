# ruff: noqa: E501, UP031
"""momentum-r10: what the read can show. Cases of 2017 to 2021 (rehearsal, mean taken out) are drawn day by day onto the real numbers of cases a day of 2022 to 2026,
stretched by the shares' own swing before the day; a true net effect is planted. Nothing after an opening of 2022 and later is used."""

import numpy as np
import pandas as pd
import r10_build as B
import r10_read as R
from r08_look import groups

DRAWS = 2000


def main():
    x = R.table(pd.read_parquet(B.OUT / "prices_old_standin.parquet"))
    f = pd.read_parquet(B.OUT / "frame_later.parquet")
    c = f[groups(f)["case"]]
    days = pd.DatetimeIndex(np.sort(f.date.unique()))
    n = c.groupby("date").size()
    rf, _ = R.market(days)
    grow = (c.sig ** 2).mean() ** .5 / (x.sig ** 2).mean() ** .5
    print(f"{len(c)} cases on {len(n)} days; swing before the day x{grow:.2f}")
    old = [np.c_[(v.net - x.net.mean()), (v.raw - x.raw.mean())] * grow for _, v in x.groupby("date")]
    g = np.random.default_rng(10)
    date = np.repeat(np.arange(len(n)), n.to_numpy())
    size = np.repeat(n.to_numpy(), n.to_numpy())
    err, first = [], []
    for _ in range(DRAWS):
        parts, k = [], 0
        while k < len(date):
            parts.append(old[g.integers(len(old))])
            k += len(parts[-1])
        e = np.concatenate(parts)[: len(date)]
        m = np.bincount(date, e[:, 0]) / n.to_numpy()
        s = np.bincount(date, e[:, 0] - e[:, 0].mean())
        first.append((e[:, 0].mean(), (s ** 2).sum() ** .5 / len(e), m.mean(), m.std(ddof=1) / len(m) ** .5))
        a = np.zeros(len(days))
        a[days.get_indexer(n.index)] = np.bincount(date, e[:, 1] / np.maximum(size, 10)) / 1e4
        err.append(a)
    w = np.zeros(len(days))
    w[days.get_indexer(n.index)] = (n / n.clip(lower=10)).to_numpy() / 1e4
    first, a = np.array(first), np.array(err)
    print("error of the mean: cases equal %.1f, days equal %.1f; by the page of round 8 11.5 and 15.4" % (first[:, 1].mean(), first[:, 3].mean()))
    k = 15.4 / first[:, 3].mean()
    print("true net effect, bp | chance in 100: CONFIRMED, NOT SHOWN, AGAINST | ratio at least 0.75 | middle account: a year, largest loss (errors as they come / days' error brought to 15.4)")
    for mu, md in ((0, 0), (10, 10), (14, 11), (15, 15), (21, 21), (28, 21), (28, 28), (38, 38)):
        t = []
        for h in (1., max(k, 1.)):
            c1, d1 = mu + h * first[:, 0] > R.Z * h * first[:, 1], md + h * first[:, 2] > R.Z * h * first[:, 3]
            acc = h * a + mu * w
            end = np.prod(1 + acc, 1)
            against = ((mu + h * first[:, 0] <= 0) & (md + h * first[:, 2] <= 0)) | (end <= 1)
            yes = c1 & d1 & ~against
            ratio = (acc - rf.to_numpy()).mean(1) / acc.std(1) * 252 ** .5
            eq = np.cumprod(1 + acc, 1)
            loss = (eq / np.maximum(np.maximum.accumulate(eq, 1), 1) - 1).min(1)
            t.append("%3.0f %3.0f %3.0f | %3.0f | %5.1f%% %5.1f%%" % (100 * yes.mean(), 100 * (~yes & ~against).mean(), 100 * against.mean(), 100 * (ratio >= .75).mean(), 100 * (np.median(end) ** (252 / len(days)) - 1), 100 * np.median(loss)))
        print(f"{mu:4d} by cases, {md:2d} by days | " + "   ||   ".join(t))


if __name__ == "__main__":
    main()
