"""Which perpetuals each decision buys and sells (steps 0 to 5, imported), 2022 to 2024. No return
here."""

import numpy as np
from ck_common import SCRATCH, wr_inputs, wr_settings

cfg = wr_settings.config()
um = wr_inputs.filled(cfg)
s = wr_inputs.steps(cfg, um)
score = s.score(s.mix("yearly"))
top, low = wr_inputs.fifths(score, s.step4, cfg)
rows, a, b, na, nb = [], [], [], [], []
for k in range(len(s.times)):
    x, y = s.pick[k, top[k]], s.pick[k, low[k]]
    assert (x >= 0).all() and (y >= 0).all() and len(np.unique(np.r_[x, y])) == len(x) + len(y)
    rows.append(s.rows[k])
    a.extend(x)
    b.extend(y)
    na.append(len(x))
    nb.append(len(y))
SCRATCH.mkdir(parents=True, exist_ok=True)
np.savez(
    SCRATCH / "orders.npz",
    rows=np.array(rows),
    top=np.array(a),
    low=np.array(b),
    n_top=np.array(na),
    n_low=np.array(nb),
    times=s.times.to_numpy(),
)
print(
    "decisions",
    len(rows),
    s.times[0],
    s.times[-1],
    "empty",
    int((np.array(na) == 0).sum()),
    "coins a side mean",
    round(float(np.mean(na)), 2),
    round(float(np.mean(nb)), 2),
)
