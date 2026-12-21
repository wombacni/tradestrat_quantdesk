"""One module per source. Adapters never see canonical ids except through ``Spec``.

Interface (duck-typed): ``name``, ``requires_env``, ``available``, ``cost(op, n)``,
``quotes(specs)``, ``daily(spec, ...)``. A missing key sets ``available`` False and no request is
made. Official feeds return ``pandas.Series`` (date -> value, % for yields and rates).
"""

from __future__ import annotations

import os


class AdapterBase:
    name = ""
    requires_env: tuple[str, ...] = ()

    def __init__(self, env=None):
        self.env = os.environ if env is None else env
        self.key_rejected = False
        self.not_on_plan: set[str] = set()

    @property
    def available(self) -> bool:
        return all(self.env.get(k) for k in self.requires_env) and not self.key_rejected

    def cost(self, op: str, n: int = 1) -> int:
        return 0
