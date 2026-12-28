#!/bin/sh
# crumbs_all.sh [region ...] : crumbs.py for every ligament region and level, 4 at a time, then its moves into the shapes. Once after tuck_apply.py (and after follow_collect.py: the points of the shares move along). Logs in REFIT_WORK
cd "$(dirname "$0")"; export PY=${PY:-/tmp/bvenv/bin/python} REFIT_WORK=${REFIT_WORK:-/tmp/eng}; R=${*:-thorax vertebral_column upper_limb lower_limb pelvis skull}
for r in $R; do for l in full medium low; do echo "$r $l"; done; done | xargs -P ${JOBS:-4} -L 1 sh -c '"$PY" crumbs.py "$0" "$1" > "$REFIT_WORK/crumbs_$0_$1.log" 2>&1 || echo "stopped: $0 $1"'
for r in $R; do "$PY" crumbs.py $r apply; done
