# Nerve layer (tools/nerves)

Peripheral nerves as soft-tissue member regions (`<region>_nerves`, layer `nerve`), on the shared tools
(tools/muscles config LAYER=nerve, tools/soft_questions, tools/layer_check.py).

Source: Z-Anatomy Startup.blend, collection "7: Nervous system & Sense organs" (bevelled Bezier curves, centre
lines + radius). Main trunks get their thickness from ultrasound cross-section areas where two studies agree
(build_paths.py PROFILE); nerves Z-Anatomy lacks are built on its muscles/bones (build_paths.py, BUILT).

Rebuild (leg):

    /tmp/bvenv/bin/python -I tools/nerves/dump_za.py                      # Z-Anatomy curves -> /tmp/nerves_za_lines.json (bpy)
    LAYER=nerve REGION=lower_limb /tmp/bvenv/bin/python -I tools/nerves/build_paths.py
    LAYER=nerve REGION=lower_limb NO_PREVIEW=1 sh tools/muscles/run_all.sh
    python3 tools/nerves/build_content.py                                  # cards, facts, relations, tree, registry, packs, sources, alt names
    python3 -I tools/latin_names/build.py <ta98.sqlite>
    /tmp/bvenv/bin/python -I tools/nerves/landmarks.py lower_limb_nerves   # after build_content (it rewrites cards.json)
    python3 tools/soft_questions/build.py lower_limb_nerves
    python3 tools/layer_check.py

Data: data_leg.py (names, còn gọi, Latin, origins, what each supplies, muscle-nerve pairs, places on bones, sources).
leg.py: which Z-Anatomy objects make each part.

Arm and trunk: the same steps with REGION=upper_limb / thorax, `build_content.py arm|trunk`, `landmarks.py
upper_limb_nerves|thorax_nerves`, `soft_questions/build.py upper_limb_nerves|thorax_nerves`.
- arm: data_arm.py, arm.py, arm_build.py (cords, median roots, musculocutaneous, axillary, ulnar in its groove).
- trunk: data_trunk.py, trunk.py, trunk_build.py (intercostal I-XI matched to their ribs, subcostal built under
  rib XII). Both sides are real parts (`_r`/`_l`, one card; left landmarks `<card>@<part>`). Nerve -> rib rows
  (RELATIONS, "runs_on"); TAILS = the stretch in the abdominal wall (beyond 12 mm from the ribs).

Head and neck (cranial nerves): REGION=head, `build_content.py head`, `landmarks.py head_nerves`
(data_head.py, head.py, head_build.py). Member region head_nerves, layer of the skull. The trigeminal is its root + the
ophthalmic, maxillary and mandibular nerves as parts; the facial nerve's five terminal branches are named by where they
end; the vagus stops at the root of the neck (its thorax/abdomen course comes with the organs). Landmark regions are also
written per level (landmark_regions_<level>.json), as the skull's mix views read them. Names follow the skull's
checked nerve entities (content/skull/entities.json) where they exist. The three cranial nerve tips (hidden on the
skull) are read from git 0af9e2d and live on the "các thần kinh sọ" group card.
