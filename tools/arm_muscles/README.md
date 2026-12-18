# Arm muscles (right upper limb, 44 muscles)

Member region `upper_limb_muscles` (layer_of `upper_limb`) and the view `arm_muscles_view` ("Chi trên + cơ").
Data with sources: `data.py` (names, còn gọi, textbook groups, attachments, actions, heads) and `supply.py` (nerve,
blood supply, memory tips: SITS, PAD-DAB, LOAF; the other muscles list the sources searched).

Rebuild, in this order (each step is idempotent):

    REGION=upper_limb sh tools/muscles/run_all.sh                       # models (tools/muscles/regions/upper_limb_muscle.py)
    JOINTS=content/joints.json python3 tools/arm_muscles/build_content.py   # cards, facts, relations, tree, motions, registry
    python3 -I tools/latin_names/match.py /tmp/ta98/db/ta98.sqlite . && python3 -I tools/latin_names/build.py /tmp/ta98/db/ta98.sqlite
    WORK=/tmp/upper_limb_muscles_build python3 tools/soft_landmarks/build.py upper_limb_muscles   # origin/insertion/head landmarks
    python3 tools/arm_muscles/fill_cards.py                                # text for ends on a tendon or fascia
    python3 tools/soft_questions/build.py upper_limb_muscles
    python3 -I tools/baked_lines/bake.py
    python3 tools/layer_check.py                                       # must list nothing for upper_limb_muscles

build_content.py rewrites cards.json, so the landmark step must run after it.
