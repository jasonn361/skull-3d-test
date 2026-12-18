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
