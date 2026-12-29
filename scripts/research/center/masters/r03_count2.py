# ruff: noqa: E501
"""Second count for masters-r03: insider clusters by holding time and by dollars traded a day. No mean return is printed; nothing after 2021."""
import io
from contextlib import redirect_stdout

import r03_count as r


def main():
    w = r.World()
    g = r.labels(w)
    kept = {}

    def catch(_, name, ev, *a):
        kept[name] = ev

    old, r.report = r.report, catch
    with redirect_stdout(io.StringIO()):
        r.insiders(w, g)
    r.report = old
    pair = kept["two or more within 30 days, under 5 million a day"]
    for tag, ev in (("under 1 million", [e for e in pair if e[2] == 0]), ("1 to 5 million", [e for e in pair if e[2] == 1]), ("under 5 million", pair)):
        for hold, gross in ((20, 0.0083), (60, 0.025), (120, 0.05)):
            old(w, f"two or more, {tag}, {hold} sessions, size 0.83% a month (scaled, see the note)", ev, hold, gross, 0.10)


if __name__ == "__main__":
    main()
