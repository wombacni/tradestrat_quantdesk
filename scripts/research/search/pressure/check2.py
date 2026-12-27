# ruff: noqa
"""Look-ahead test: everything after a day is replaced by noise; the events up to that day must not change. s01: rules decided after the close of day K. s02: rules
decided before the open of day K, so the session, the auction and the evening of day K are noise too."""
import sys, lib, numpy as np
from lib import *
K = 800
PRE = {"pre_dv", "pre_last", "pre_tr", "pre_n", "o930", "act", "prevc", "rawprev", "atr", "dv20", "R_0935", "susp"}
orig_get, orig_write = lib.W.__getitem__, lib.write
def run(script, noise, args):
    cap = {}
    def study(B, idea, var, ev, *a, **k): cap[idea + var + str(k.get("side", 1))] = ev.copy(); return {}
    def get(s, n):
        new = n not in s.cache; x = orig_get(s, n)
        if noise and new:
            i = K + 1 if (script.startswith("s01") or n in PRE) else K
            rng = np.random.default_rng(abs(hash(n)) % 1000); y = x[i:]
            s.cache[n][i:] = np.where(np.isfinite(y), y * rng.uniform(.5, 1.5, y.shape), y)
        return s.cache[n]
    lib.W.__getitem__ = get; lib.study = study; lib.write = lambda *a, **k: None
    sys.argv = [script, *args]
    exec(compile(open(script).read(), script, "exec"), {"__name__": "x", "__file__": script})
    lib.W.__getitem__ = orig_get
    return cap
for sc, ar in (("s01_days.py", []), ("s02_offhours.py", ["P05", "P06", "P07"])):
    a, b = run(sc, False, ar), run(sc, True, ar)
    for k in a: print(sc, k, "events to day K", int(a[k][:K + 1].sum()), "on day K", int(a[k][K].sum()), "changed", int((a[k][:K + 1] != b[k][:K + 1]).sum()), "| after K changed", int((a[k][K + 1:] != b[k][K + 1:]).sum()))
