#!/bin/sh
# after_build.sh REGION : what a ligament layer needs after its models are written and checked (run_all.sh, LAYER=ligament):
# the larynx's parts apart from the spine's, no surface inside out, the ink lines, which bones each point goes with (and
# the check of that), the numbers in manifest.json. A region without refitted shapes: nothing.
set -e
HERE=$(cd "$(dirname "$0")" && pwd); ROOT=$(cd "$HERE/../../.." && pwd); PY=${PY:-/tmp/bvenv/bin/python}
[ -f "$HERE/shapes/$1.npz" ] || exit 0
cd "$ROOT"; LAYERS=$1
if [ "$1" = vertebral_column ]; then
  GT_NODE_MODULES=${GT_NODE_MODULES:-${GT_MODULES:-/tmp/gt/}node_modules} "$PY" -I "$HERE/split_larynx.py"; LAYERS="vertebral_column larynx"
fi
for r in $LAYERS; do
  "$PY" -I tools/outward/turn.py "${r}_ligaments"
  "$PY" "$HERE/lines.py" "$r"
  ONLY="${r}_ligaments" "$PY" -I tools/baked_lines/bake.py
  "$PY" "$HERE/put_shares.py" "$r"
  "$PY" -I "$HERE/manifest.py" "$r"
done
"$PY" "$HERE/check_shares.py" $LAYERS
