#!/bin/sh
# one thread, no bytecode; usage: sh run.sh s1_equal.py
export OMP_NUM_THREADS=1 OPENBLAS_NUM_THREADS=1 VECLIB_MAXIMUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 QUANTDESK_STORE=/Users/wombacni/Documents/tradestrat_quantdesk/data/store
cd "$(dirname "$0")" && exec /Users/wombacni/Documents/tradestrat_quantdesk/.venv/bin/python "$@"
