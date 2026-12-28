#!/bin/sh
# tuck_all.sh [levels] : after collect.py of every region: the ligaments give way under the muscles (tuck.py), then the last tiny spots (specks.py), 4 joints at a time. Logs in REFIT_WORK
# (the ligaments of spine and ribs need no tuck.py, they show only in the midline, between the muscles of both sides; the capsules of the facet joints do)
cd "$(dirname "$0")"; export PY=${PY:-/tmp/bvenv/bin/python} REFIT_WORK=${REFIT_WORK:-/tmp/eng}; L=${1:-full medium low}
A="lower_limb:foot,toes upper_limb:wrist,fingers upper_limb:hand,plates lower_limb:knee lower_limb:hip,ankle upper_limb:elbow,shoulder,sc pelvis:pelvis,symphysis thorax:sternum,rib_spaces vertebral_column:neck vertebral_column:larynx_joints"
B="$A thorax:ribs,lumbocostal vertebral_column:spine vertebral_column:larynx skull:jaw"
for l in $L; do for j in $A; do echo "${j%%:*} $l ${j#*:}"; done; done | xargs -P 4 -L 1 sh -c '"$PY" tuck.py "$0" "$1" "$2" > "$REFIT_WORK/tuck_$0_$1_$2.log" 2>&1'
for l in $L; do for j in $B; do echo "${j%%:*} $l ${j#*:}"; done; done | xargs -P 4 -L 1 sh -c '"$PY" specks.py "$0" "$1" "$2" > "$REFIT_WORK/specks_$0_$1_$2.log" 2>&1'
