#!/bin/sh
# run.sh JOINT [levels] : fit a joint and make its three detail levels side by side; with "levels" only the levels again. Logs in REFIT_WORK
cd "$(dirname "$0")"; PY=${PY:-/tmp/bvenv/bin/python}; W=${REFIT_WORK:-/tmp/eng}; export REFIT_WORK=$W; mkdir -p "$W"; n=$1
[ "$2" = levels ] || "$PY" "fit_$n.py" > "$W/fit_$n.log" 2>&1 || { tail -n 3 "$W/fit_$n.log"; exit 1; }
for l in full medium low; do "$PY" lv.py "$n" $l > "$W/lv_${n}_$l.log" 2>&1 & done; wait
tail -qn 1 "$W/lv_${n}_full.log" "$W/lv_${n}_medium.log" "$W/lv_${n}_low.log"
