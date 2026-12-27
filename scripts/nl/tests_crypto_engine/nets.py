"""The parent's engine with one more channel for the fine bars, its version that is blind to the
side of the trades, and the monthly update."""

from __future__ import annotations

import copy
from dataclasses import dataclass

import numpy as np
import torch
from tests_chart_patterns import models as m
from torch import nn

Rows, OUTPUTS = m.Rows, m.OUTPUTS


class Engine(m.Engine):
    def __init__(self, spec: dict):
        super().__init__(spec)
        self.hours = m.SeriesNet(8, spec["width"], spec["half_blocks"], spec["kernel"],
                                 spec["dropout"], stride=spec["stride"])
        self.hours.head = nn.Identity()


@dataclass(frozen=True)
class Reader(m.Reader):
    """``signed`` False: the taker channel, the three balances and their numbers are zero. The
    network has the same size and, seed by seed, the same start."""

    signed: bool = True

    def net(self, small: dict | None = None) -> nn.Module:
        spec = dict(m.M["engine"])
        if small:
            spec |= {"width": small["width"], "blocks": small["blocks"],
                     "half_blocks": small["blocks"], "embedding": small["width"]}
        return Engine(spec)

    def inputs(self, tape, t, i) -> tuple:
        return tape.engine(t, i, self.signed)


ENGINE = Reader("engine", "engine")
MINUS = Reader("engine_minus", "engine", signed=False)


def update(reader: Reader, net, tape, rows: Rows, scale: np.ndarray, rate: float, seed: int
           ) -> tuple[nn.Module, dict]:
    """One pass over ``rows`` (the new bars and the old ones drawn for them). ``scale``: entropy of
    the base rate of every forming pattern in the window of the January fit."""
    torch.manual_seed(seed)
    net = copy.deepcopy(net).to(tape.where)
    scale = torch.as_tensor(scale.astype(np.float32), device=tape.where)
    order = torch.as_tensor(np.random.default_rng(seed).permutation(len(rows.t)),
                            device=tape.where)
    tt, ii = (torch.as_tensor(x, device=tape.where) for x in (rows.t, rows.i))
    yy = torch.as_tensor(rows.y.astype(np.float32), device=tape.where)
    opt = torch.optim.AdamW(net.parameters(), lr=rate, weight_decay=m.FIT["weight_decay"])
    net.train()
    for a in range(0, len(order), m.FIT["batch"]):
        b = order[a: a + m.FIT["batch"]]
        if len(b) < 32:                                     # too few to normalise a batch
            continue
        opt.zero_grad(set_to_none=True)
        reader.losses(net(*reader.inputs(tape, tt[b], ii[b])), yy[b], scale).backward()
        opt.step()
    return net, {"rate": rate, "seed": seed, "rows": len(rows.t), "epochs": 1}


def entropy(p: np.ndarray) -> np.ndarray:
    return -p * np.log(p) - (1 - p) * np.log(1 - p)
