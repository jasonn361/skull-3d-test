#!/bin/sh
# Rebuild everything. Usage: tools/muscles/run_all.sh [BLEND] [WORKDIR] [PREVIEW_DIR]
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
PY=${PY:-/tmp/bvenv/bin/python}
BLEND=${1:-/tmp/za/Z-Anatomy/Startup.blend}
DEF=$(python3 -c "import sys; sys.path.insert(0, '$HERE'); import config; print(config.WORK)")
WORK=${2:-$DEF}
PREV=${3:-/mnt/project-files/muscles/previews/}
[ -f "$WORK/raw.npz" ] && [ -z "$FORCE_EXTRACT" ] || "$PY" -I "$HERE/extract.py" "$BLEND" "$WORK"
"$PY" -I "$HERE/decimate.py" "$WORK"
# ligaments: the shapes that were laid out in their real order take the place of the plainly reduced ones (tools/ligaments/refit)
[ "$LAYER" != ligament ] || "$PY" -I "$HERE/../ligaments/refit/apply.py" "$WORK" "${REGION:-lower_limb}"
"$PY" -I "$HERE/bake.py" "$WORK"
node "$HERE/write_glb.mjs" "$WORK"
"$PY" -I "$HERE/check.py"
[ "$LAYER" != ligament ] || PY="$PY" sh "$HERE/../ligaments/refit/after_build.sh" "${REGION:-lower_limb}"
[ -n "$NO_PREVIEW" ] || "$PY" -I "$HERE/preview.py" "$PREV"
