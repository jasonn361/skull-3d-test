# Nerve layer (tools/nerves)

Peripheral nerves as soft-tissue member regions (`<region>_nerves`, layer `nerve`), on the shared tools
(tools/muscles config LAYER=nerve, tools/soft_questions, tools/layer_check.py).

Source: Z-Anatomy Startup.blend, collection "7: Nervous system & Sense organs" (bevelled Bezier curves, centre
lines + radius). Main trunks get their thickness from ultrasound cross-section areas where two studies agree
(build_paths.py PROFILE).

Courses (leg): routes_leg.py brings every stretch that Z-Anatomy has in another layer than the textbooks onto its
textbook course (ROUTES) and draws the nerves it lacks (DRAWN: inferior gluteal, to obturator internus and superior
gemellus, lateral sural cutaneous, the intermediate cutaneous nerve of the thigh, the sciatic nerve's L4 and S3
roots). The tool is tools/vessels/planes.py with LAYER=nerve; its check must end NERVE LAYERS: PASS. The vessels are
built round the nerves, so after any change here the vessels' whole list runs too (tools/vessels/README.md). When only
a ligament or a joint capsule changes after the layer was built, tools/vessels/off_ligaments.py brings the finished
lines out of it. The arm has its own routes_arm.py. Way points read off cross sections are good to a millimetre or
two: STIFF there draws the smoothest line that passes near them. Traps in the source: it takes the femoral, obturator
and lateral femoral cutaneous nerves from L1 to L3 (the books: L2 to L4); "Medial crural cutaneous branches of
saphenous nerve" is in truth a branch of the femoral nerve to the upper inner thigh, the true ones are "Saphenous
nerve.r#2" and "#3"; the infrapatellar branch runs below the tibial tuberosity; the sural nerve runs on the inner side
of the calcaneal tendon; the saphenous nerve ends above the ankle.

Rebuild (leg):

    /tmp/bvenv/bin/python -I tools/nerves/dump_za.py                      # Z-Anatomy curves -> /tmp/nerves_za_lines.json (bpy)
    LAYER=nerve REGION=lower_limb /tmp/bvenv/bin/python tools/nerves/build_paths.py
    LAYER=nerve REGION=lower_limb /tmp/bvenv/bin/python tools/vessels/planes.py /tmp/lower_limb_nerves_build
                                                                          # the check: must end NERVE LAYERS: PASS
    LAYER=nerve REGION=lower_limb NO_PREVIEW=1 sh tools/muscles/run_all.sh
    python3 tools/nerves/build_content.py                                  # cards, facts, relations, tree, registry, packs, sources, alt names
    python3 -I tools/latin_names/build.py <ta98.sqlite>
    /tmp/bvenv/bin/python -I tools/nerves/landmarks.py lower_limb_nerves   # after build_content (it rewrites cards.json)
    python3 tools/soft_questions/build.py lower_limb_nerves
    python3 tools/layer_check.py

Then, always, tools/follow (its README has the commands): it writes the middle lines, by which the nerves go with the bones
when a joint moves, into the new models (tools/follow/check.py must end FOLLOW: PASS).

When only the courses change (same parts, names and cards), `build_content.py leg --manifest` instead of the full
build_content.py writes the manifest alone: the cards have been edited by other tools since they were first written.

Data: data_leg.py (names, còn gọi, Latin, origins, what each supplies, muscle-nerve pairs, places on bones, sources).
leg.py: which Z-Anatomy objects make each part ("Obj", "Obj#0,1" = its lines 0 and 1, "a+b" = two objects as one piece).

Arm and trunk: the same steps with REGION=upper_limb / thorax, `build_content.py arm|trunk`, `landmarks.py
upper_limb_nerves|thorax_nerves`, `soft_questions/build.py upper_limb_nerves|thorax_nerves`.
- arm: data_arm.py, arm.py, routes_arm.py (the courses, neck to finger tips, and what Z-Anatomy lacks: lateral and medial
  cord, the median nerve's two roots, the long thoracic nerve's root from C7). The source's hand stands too far toward the
  little finger: tools/vessels/wrist.py takes its lines along to where tools/wrist has set our bones and tendons; the way
  points are places of our own model. Traps in the source: the roots run behind
  scalenus medius; the posterior division of the inferior trunk goes to the lateral cord; the median and the ulnar nerve run
  inside coracobrachialis and biceps; the radial nerve gives its triceps branches at the elbow and the posterior cutaneous
  nerve of the forearm starts there, too; the anterior interosseous nerve starts above pronator teres; the ulnar nerve runs
  outside flexor carpi ulnaris; the branch between median and ulnar nerve crosses the flexor retinaculum at the wrist (the
  books: the upper forearm); the thoracodorsal nerve passes behind teres major.
- trunk: data_trunk.py, trunk.py, routes_trunk.py (the course: each intercostal nerve in the groove under its rib, between the
  internal and the innermost intercostals, the lower ones on between internal oblique and transversus abdominis, the subcostal
  one along rib XII; all measured on this model's ribs and muscles by tools/vessels/wall.py), trunk_build.py (the left side,
  mirrored). `LAYER=nerve REGION=thorax planes.py <WORK>` checks them, also on which side of each muscle of the wall they run.
  Rebuild them when the ribs or the muscles of the wall change. Both sides are real parts (`_r`/`_l`, one card; left landmarks `<card>@<part>`). Nerve -> rib rows
  (RELATIONS, "runs_on"); TAILS = the stretch in the abdominal wall (beyond 12 mm from the ribs).

Head and neck (cranial nerves): REGION=head, `build_content.py head`, `landmarks.py head_nerves`
(data_head.py, head.py, head_build.py). Member region head_nerves, layer of the skull. The trigeminal is its root + the
ophthalmic, maxillary and mandibular nerves as parts; the facial nerve's five terminal branches are named by where they
end; the vagus stops at the root of the neck (its thorax/abdomen course comes with the organs). Landmark regions are also
written per level (landmark_regions_<level>.json), as the skull's mix views read them. Names follow the skull's
checked nerve entities (content/skull/entities.json) where they exist. The three cranial nerve tips (hidden on the
skull) are read from git 0af9e2d and live on the "các thần kinh sọ" group card.
