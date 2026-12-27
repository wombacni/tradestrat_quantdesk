# ruff: noqa: E501
"""After the fix: does having minute bars still pay among S&P 1500 members of the day from February 2017?"""
import numpy as np
from dlib import DISCOVER, Judge, log
from work import stage

p, folder, _ = stage("discover")
j = Judge(p, DISCOVER)
m = np.load(folder / "sg_bar_5.npy") != 255
s = j.stat(j.cohorts(m, 21)[0])
share = m[(p.li < 3) & (p.di > p.days.searchsorted(np.datetime64("2017-03-15")))].mean()
print("covered", round(float(share), 4), "mean", round(float(s["mean"]), 2), "t", round(float(s["t"]), 2))
log([dict(idea="COVER", variant="having minute bars, after the fix", period="2017-02 to 2018-12", kind="check", figure=f"covered {share:.1%} of S&P 1500 rows; {s['mean']:+.1f} bp (t {s['t']:.1f})")])
