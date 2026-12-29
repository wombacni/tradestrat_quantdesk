"""Cause of the one gap (the cap form), found after the figures were written down. Same form, two
readings of when the cap is worked out: at the fill (the second person's own, as reported) and at
the decision h, as ``v2_engine`` does it through ``wr_engine.sized``: on the parts that will outlive
the fill, with all coins of the part, whether or not they then trade."""

import numpy as np
import pandas as pd
from ck_engine import FILL, Book, Data
from ck_read_common import READ, SCRATCH
from ck_read_run import FIRST, FORMS, LAST, data_and_times, orders_of


class AtDecision(Book):
    def __init__(self, *args):
        super().__init__(*args)
        self.decided = {}

    def step(self, t, run):
        super().step(t, run)
        if t in self.orders:
            top, low = self.orders[t]
            if len(top) and len(low):
                r, money = self.r, self.equity(t)
                at_h = np.nan_to_num(self.d.mark[t].astype(float))
                base = self.units[(self.exit >= 0) & (self.exit > t + FILL)].sum(axis=0) * at_h
                want_top = np.full(len(top), money / r.parts_a_side / len(top))
                want_low = np.full(len(low), money / r.parts_a_side / len(low))
                sold = np.minimum(want_low, np.maximum(r.cap * money + base[low], 0.0))
                want_top = np.maximum(want_top - (want_low - sold).sum() / len(top), 0.0)
                self.decided[t] = (want_top, sold)

    def new_part(self, t, op, traded):
        _, top, low, money, h = self.pending
        if h in self.decided:
            want_top, want_low = self.decided[h]
        else:  # the first decision: nothing is held yet, no cap binds
            want_top = np.full(len(top), money / self.r.parts_a_side / len(top))
            want_low = np.full(len(low), money / self.r.parts_a_side / len(low))
        ok_top = (top >= 0) & traded[np.maximum(top, 0)]
        ok_low = (low >= 0) & traded[np.maximum(low, 0)]
        cols = np.r_[top[ok_top], low[ok_low]]
        units = np.r_[want_top[ok_top] / op[top[ok_top]], -want_low[ok_low] / op[low[ok_low]]]
        self.intended.append((t, float(want_top[ok_top].sum() + want_low[ok_low].sum())))
        return (cols, units) if len(cols) else None


def main():
    j, cut, mark = data_and_times()
    r0, orders = orders_of("read_picks.npz")
    times = j.times[r0:]
    data = Data(
        *(np.ascontiguousarray(cut[k][r0:]) for k in ("open", "high", "low")),
        np.ascontiguousarray(mark[r0:]),
        np.nan_to_num(cut["trades"][r0:]) > 0,
        np.ascontiguousarray(cut["hs"][r0:]),
        np.nan_to_num(cut["funding"][r0:]),
    )
    read = pd.read_parquet(READ / "series" / "daily.parquet")
    read = read[(read["run"] == "main") & (read["form"] == "cap")]
    read = read.set_index(pd.DatetimeIndex(read["date"]))["net"]
    for name, kind in (("own, at the fill", Book), ("at the decision", AtDecision)):
        b = kind(data, orders, FORMS["cap"])
        days, _ = b.run(0, np.asarray(times.hour == 0))
        d = pd.Series(
            days[:, 2] / days[:, 1] - 1, times[days[:, 0].astype(int)] - pd.Timedelta(days=1)
        )
        x = d.loc[FIRST:LAST]
        gap = (x - read).abs()
        print(
            f"cap, {name}: return {x.mean() * 365:.9f} (read {read.mean() * 365:.9f}), "
            f"largest daily gap "
            f"{gap.max():.2e}, days apart by more than 1e-9: {int((gap > 1e-9).sum())}"
        )
        if kind is Book:
            x.to_frame("ret").to_parquet(SCRATCH / "read_cap_check.parquet")


if __name__ == "__main__":
    main()
