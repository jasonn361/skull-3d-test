#!/bin/sh
# Head and neck muscle layers: content rebuild in the order the steps need (each step rewrites files the next reads).
# Models first if the parts changed: REGION=head NO_PREVIEW=1 sh tools/muscles/run_all.sh (and REGION=neck; the larynx
# cartilages: REGION=larynx LAYER=cartilage).
# Needs the Blender venv python (trimesh, scipy) as PY, and the TA98 database (github.com/mhalle/ta98-sqlite) as TA.
set -e
PY=${PY:-/tmp/bvenv/bin/python}; TA=${TA:-/tmp/ta/db/ta98.sqlite}
python3 tools/head_neck/build_content.py                       # cards, facts, relations, tree, registry (wipes landmark cards)
python3 tools/head_neck/prose_renames.py                          # VTT names in skull/spine prose
python3 tools/head_neck/tips.py                                  # memory tips (after build_content: reads facts)
python3 tools/ear_muscles/content.py                             # the five muscles of the ear (the two above do not know them)
$PY tools/head_neck/build_motions.py ${JOINTS:-content/joints.json}   # motions.json (JOINTS=path while the joints PR is unmerged)
$PY -I tools/ear_muscles/plays.py                                # the Plays of tensor tympani and stapedius
WORK=/tmp/head_muscles_build $PY tools/soft_landmarks/build.py head_muscles
WORK=/tmp/neck_muscles_build $PY tools/soft_landmarks/build.py neck_muscles
$PY tools/head_neck/cartilage_landmarks.py                      # after the soft tool (it drops records it did not make)
python3 tools/soft_questions/build.py head_muscles
python3 tools/soft_questions/build.py neck_muscles
python3 tools/soft_questions/build.py larynx_cartilages
python3 -I tools/latin_names/match.py $TA . && python3 -I tools/latin_names/build.py $TA
python3 tools/layer_check.py
