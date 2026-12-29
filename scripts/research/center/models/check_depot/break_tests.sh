# Break something on purpose in a copy of the reviewed code and see whether tests/test_coin_rank.py notices.
set -u
SRC=/Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/coin-rank-review
C=/private/tmp/claude-501/s/348917095205/scratchpad/broken
PY=/Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python
fresh() { rm -rf $C; mkdir -p $C; (cd $SRC && git archive HEAD quantdesk config scripts tests deploy pyproject.toml) | tar -x -C $C; }
t() { (cd $C && PYTHONDONTWRITEBYTECODE=1 $PY -m pytest -q -p no:cacheprovider tests/test_coin_rank.py 2>&1 | tail -3); }
swap() { $PY - "$C/$1" "$2" "$3" <<'P'
import sys
f, a, b = sys.argv[1:]
s = open(f).read(); assert s.count(a) == 1, (a, s.count(a)); open(f, "w").write(s.replace(a, b))
P
}
echo "== unbroken"; fresh; t
echo "== 1a fifths swapped in the orders"; fresh
swap quantdesk/coin_rank/book.py "out.append(we.Order(int(times.get_loc(t)), side[1], side[-1]))" "out.append(we.Order(int(times.get_loc(t)), side[-1], side[1]))"; t
echo "== 1b fifths swapped where they are chosen"; fresh
swap quantdesk/coin_rank/decide.py '"side": int(top[0, i]) - int(low[0, i]) if ok else ""' '"side": int(low[0, i]) - int(top[0, i]) if ok else ""'; t
echo "== 2 the half-spread of the whole day from its first hour"; fresh
swap quantdesk/coin_rank/day.py "at = np.r_[np.full(23, PAST - 1), PAST]" "at = np.full(24, PAST)"; t
echo "== 3 no neutralising step"; fresh
swap quantdesk/coin_rank/decide.py "    out[:, order] = got" "    out[:, order] = mix[:, order]"; t
