"""The depot's engine on exactly my prices and my picks, against my own ledger: where do they part?
Then both against the read's daily returns, with other starting days of my book."""
import sys
from pathlib import Path
import numpy as np, pandas as pd
here = Path(__file__).parent
argv = sys.argv[1:]
sys.argv = ["x", "/private/tmp/claude-501/s/348917095205/scratchpad/proof", "2026-10-01"]
exec(open(here / "my_proof.py").read().split('if __name__ == "__main__":')[0])
sys.path.insert(0, "/Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/coin-rank-review")
from quantdesk.coin_rank import engine, frozen
we, ve = frozen.we, frozen.ve
d = pd.read_parquet(READ / "daily_check_and_read.parquet")
read = d[(d["part"] == "read") & (d["form"] == "stakes")].set_index("date")["net"]
made = {}
def orders_from(first):
    out = {}
    for t in pd.date_range(first, "2026-11-30 20:00", freq="4h"):
        if t not in made: made[t] = decide(t)
        sd, long, short = made[t]
        if sd: out[int(T.get_loc(t))] = (long, short)
    return out
ends = [int(T.get_loc(x)) for x in pd.date_range("2026-11-01", "2026-12-01", freq="D")]
idx = pd.date_range("2026-11-01", "2026-11-30")
to = lambda eq: pd.Series(eq[ends[1:]] / eq[ends[:-1]] - 1, index=idx)
for first in ("2026-08-01", "2026-09-01", "2026-10-01", "2026-10-25"):
    o = orders_from(first); start = int(T.get_loc(pd.Timestamp(first)))
    eq, b, sc, neg = run(o, start, len(T))
    mine = to(eq)
    m = we.Market(T, unames, *(x.astype(np.float32) for x in (OPEN, HIGH, LOW)),
                  MARK.astype(np.float32), ON, HS.astype(np.float32), FUND.astype(np.float32))
    ol = [we.Order(k, np.array(l, int), np.array(s, int)) for k, (l, s) in o.items()]
    c = engine.run(m, ol, frozen.rules(), start, over=END)
    eq2 = np.ones(len(T)); eq2[start:] = c.equity
    theirs = to(eq2)
    r = read.reindex(idx)
    print(first, "mine-read max %.2e corr %.7f | their engine-read max %.2e | mine-their engine max %.2e | sum ret mine %.5f read %.5f" % (
        (mine-r).abs().max(), np.corrcoef(mine, r)[0,1], (theirs-r).abs().max(), (mine-theirs).abs().max(), mine.sum(), r.sum()))
r = read.reindex(idx)
for nm, x in (("mine(10-25)", mine), ("read", r)):
    eqc = (1+x).cumprod()
    print(nm, "month return %.4f%% maxdd %.4f%% sharpe %.3f" % (100*(eqc.iloc[-1]-1), 100*(1-eqc/np.maximum(eqc.cummax(),1)).max(), x.mean()/x.std()*np.sqrt(365)))
