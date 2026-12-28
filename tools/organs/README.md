# Organs of the chest (tools/organs)

The organs of the chest as soft-tissue member regions on the shared tools (tools/muscles with LAYER=organ,
tools/soft_questions, tools/layer_check.py). Each body system is a layer of the page (content/layers.json) with a member
region of its own in every region it has organs in:

| member | region | layer (body system) | organs |
|---|---|---|---|
| `thorax_heart` | thorax | `vessel`, cardiovascular (with the vessels' own members) | four chambers, four valves, pericardium |
| `thorax_lymphatic` | thorax | `lymphatic` | thymus |
| `thorax_respiratory` | thorax | `respiratory` | chest part of the trachea, bronchi, five lobes, pleura |
| `thorax_digestive` | thorax | `digestive` | chest part of the oesophagus |
| `neck_respiratory` | head and neck | `respiratory` | neck part of the trachea |
| `neck_digestive` | head and neck | `digestive` | neck part of the oesophagus |

The systems follow the Võ Trường Toản lecture's chapters (7 heart and vessels, 8 respiratory, 9 digestive); it has no section
for the thymus, which the Y Hà Nội book teaches with the lymphatic system (Terminologia Anatomica: lymphoid organs). The two
tubes are split at the superior thoracic aperture and join when both regions are shown.

The organs of one place (thorax, neck) are fitted, collapsed, baked and painted together, because they press on each other;
only the last step writes them apart. pieces.py lists every piece: its id, its member, where its geometry comes from, its
triangle count. data.py says which system a member belongs to.

A later organ (stomach, liver, kidney ...): its member region (`abdomen_digestive` ...) with its layer in data.py; a new body
system also needs its id in js/mix.js (LAYERS, LAYER_NAMES), js/tree.js (LAYER_ORDER), js/viewer.js (SOFT_LAYERS), js/main.js
(LAYER_DOT, SKIP_NAMES) and tools/layer_check.py (SOFT), and its names in content/layers.json, together with its first part.

## Sources

- Z-Anatomy Startup.blend (CC BY-SA 4.0): heart wall, aortic and pulmonary valve, lung lobes with their segment
  areas, oesophagus, thymus, the vessel curves the fits are made against.
- BodyParts3D (© The Database Center for Life Science, CC BY-SA 2.1 Japan), the same body: trachea and
  bronchial tree, leaflets of the tricuspid and mitral valve with their cords, one papillary muscle. sources.py
  holds the fit that moves a BodyParts3D piece into the app's coordinates.
- Built here, because no source has them: the pericardium; the pleura; the anterior leaflet of the tricuspid and of
  the mitral valve with its cords (leaflets.py); the left medial basal segmental bronchus (the source's branch of
  that name runs into the posterior basal segment: sources.LEFT_B7); the cartilage rings of the two main bronchi
  (the source has them on the trachea only: airway.py).

## Why the pieces are fitted

The source organs do not fit the body they sit in. The oesophagus and the aorta run through the left atrium,
the lungs dip into the ribs, the diaphragm, the heart and the great vessels, the thymus lies in the pulmonary
trunk. The rule: what cannot give way in the body stays (bones, chest muscles, diaphragm, airway, aorta and the
other great vessels); the heart gives way to those; the pericardium wraps the fitted heart; the lungs fill the room
the chest wall, the diaphragm and the mediastinum leave them; the thymus takes the room between the pericardium, the
lungs and the breastbone; the pleura lines the lungs' room. The oesophagus stays too, but for its lower part, which
goes through the opening the diaphragm has for it and past the aorta (gullet.py).

## Steps

All steps read and write a work folder (default /tmp/organs_build). Each file's top explains what it does and
why; most write a report (`*_report.json`) with what they measured.

    P=/tmp/bvenv/bin/python
    $P -I tools/organs/extract.py [BLEND]     # 1  Z-Anatomy objects and curves -> WORK/src (needs bpy)
    $P -I tools/organs/heart.py               # 2  four closed chambers, four valves
    $P -I tools/organs/room.py                # 3  the heart moved off oesophagus, aorta, airway and diaphragm
    $P -I tools/organs/leaflets.py            #    the two anterior leaflets with their cords, on the fitted heart
    $P -I tools/organs/airway.py              # 4  trachea and bronchial tree, hollow, cut into the named pieces
    $P -I tools/organs/pericardium.py         # 5  the sac round the fitted heart and its vessel roots
    $P -I tools/organs/heart_vessels.py       #    the heart's own vessels, and the room the heart makes for them (about 5 minutes)
    $P -I tools/organs/cavity.py              # 6  the lungs' room as three smooth walls (about 5 minutes)
    $P -I tools/organs/lungs.py               # 7  the five lobes fitted into that room (about 9 minutes)
    $P -I tools/organs/airway.py --ends       #    the lobar bronchi again: twigs that would reach out of their lobe end inside it
    $P -I tools/organs/thymus.py              # 8  the thymus fitted between pericardium, lungs and breastbone
    $P -I tools/organs/pleura.py              # 9  one closed pleural sac per side, with its recesses
    $P -I tools/organs/build_raw.py           # 10 every piece at its triangle count -> one raw.npz for the chest, one for the neck
    LAYER=organ REGION=thorax NO_PREVIEW=1 sh tools/muscles/run_all.sh "" /tmp/thorax_organs_build
    LAYER=organ REGION=neck NO_PREVIEW=1 sh tools/muscles/run_all.sh "" /tmp/neck_organs_build
    $P tools/organs/finer.py thorax           # 11 more points beside the painted borders, the airway's cartilage rings marked (then: neck)
    $P -I tools/organs/check.py               # the built models against each other, at every level
    python3 tools/organs/build_content.py     # manifest, cards, facts, tips, relations, registry of all six members
    $P tools/organs/landmarks.py thorax       # the landmarks on the models and their cards (then: neck)
    python3 tools/soft_questions/build.py thorax_heart thorax_lymphatic thorax_respiratory thorax_digestive neck_respiratory neck_digestive
    python3 tools/organs/asks.py              # what the organs do, their levels and neighbours, from the cards' facts (heart_vessels too, after its own run of tools/soft_questions)
    then the Latin names (tools/latin_names/README.md), python3 tools/relations/names.py, node tools/relations/across.mjs
    and the checks: python3 tools/layer_check.py, node tools/relations/check.mjs, tools/outward/turn.py thorax --check

The heart's vessels are the vessel layer's member `heart_vessels` (tools/vessels/README.md, "Rebuild (heart)").

- The pieces of a step do not depend on each other and are built side by side, each in a process of its own
  (Blender's collapse has to run alone in its process). `airway.py --only left_inferior,right_main` builds those pieces
  again and keeps the others.
- build_content.py writes cards.json without the landmarks' texts, so landmarks.py runs after it every time.
- A changed landmark rule (landmarks.py, landmark_data.py) means finer.py again before landmarks.py: it puts the fine points
  where that rule's border runs. It starts from the untouched model (WORK/bake_plain.*), so it can run any number of times.
- The rings of cartilage of the trachea and the main bronchi are marked in the points (alpha of COLOR_0, as tendons are; manifest
  "marked": "cartilage") and drawn in the app's one colour for cartilage (js/tissue.js). finer.py finds them with the landmark
  rule `rings` on the detailed level and hands them to the lighter levels, which get a few points of their own beside them.
- A new shape of the diaphragm (last: 11.5.0) means steps 6 and 9 again, then build_raw.py for the two pleural sacs and the chest
  part of the oesophagus, which gullet.py leads through the muscle's own opening (`--piece organ.pleura_r` builds one piece).
  Lungs, heart and pericardium stay as long as check.py finds nothing.
- After every build of these members tools/outward/turn.py (`--check` must find 0): it turns surfaces that are wound
  the wrong way round.
- The app draws organs without fine lines inside a part (js/inner-lines.js, SMOOTH): there is nothing to bake for them with
  tools/baked_lines. Their normals keep the source's smooth surface (tools/muscles/config.py, FINE_NORMALS).
- `landmarks.py thorax --only <text> --dump out.npz` is a trial: it writes the painted fields for a picture and
  nothing else.
- Run the long steps (6, 7, 9, 11 and heart_vessels.py) with their output sent to a log file: a foreground command is cut off
  after ten minutes in the cloud.

Shared helpers: sdf.py (distance fields on a grid: solids from open or overlapping surfaces, smooth unions and
cuts), meshops.py (Blender: plane cut with the cut closed, collapse decimate; long edges halved), tidy.py (loose
strands, pits and pinholes of the source's open heart patches), outlets.py (the thin wall between the heart's two outlets,
shared between the two ventricles: the source leaves a 4 mm gap in each), mouths.py (the mouths of the four pulmonary veins in
the left atrium, as wide as they are measured and cut off flat: the source's are a fifth to a half narrower), neighbours.py (the firm neighbours of the lungs as one
thing to ask distances of), borders.py (where the neck parts end, read from the app's own models), sources.py (object
names, BodyParts3D ids, paths).

## Landmarks and texts

landmark_data.py lists the landmarks (every place the Võ Trường Toản lecture names on these organs or labels in its
figures) with the rule that finds each one, landmark_facts.py what each one is (two agreeing sources for every line),
landmarks.py holds the rules. What needs explaining:

- the lungs' surfaces come from the neighbour each point really lies on (chest wall, mediastinum, diaphragm, spine,
  other lobe), and the posterior border runs over the transverse processes, as both Vietnamese books project it. The
  part beside the spine belongs to the medial surface (Võ Trường Toản; the Y Hà Nội book counts it to the costal one).
- a field is stored in units of the mesh's own triangle size (`scaled`): the stored value is cut off at ±1 mm, which on
  coarse triangles pulls a border to the middle of the edges; the page's shader only uses the ratio of two values.
- borders found by a nearest neighbour come out jagged: `evened` smooths every field along the surface over EVEN (WIDER for the
  large areas of the lungs), and leaves alone what follows a real edge of the model (AS_THEY_ARE).
- grooves are bands beside a line, not "where the gap is narrow": the coronary sulcus runs along the junction of the atria's
  outer wall with the ventricles, the sulcus between the atria where their outer walls meet. A point counts as outer wall
  only where the pericardium's side is free (Round.outside); the veins' mouths would else count as wall (far_from_mouths).
- the fork of the trachea is painted from one cartilage ring to the next, never through a ring (RINGS_END); the trachea's lowest
  ring, which the source has notched, is painted as one band (LOW_RING).
- several parts of the same organ stand in each other's way once a part is picked. The app keeps together what a landmark lies
  on (js/feat_landmarks.js, organOf: the whole organ if the place stays in sight, else its group in the parts list, else
  the part alone). The heart shares its layer with its own vessels: the ones a groove runs under turn see-through while the
  groove is picked, and so does the heart over the vessels inside its wall (throughFor). tests/ipad check `organplace` opens
  every landmark of these layers and measures what is in sight.

## What the later work needs from here

- room.py's `Fit.warp` and `Fit.warp_line` move anything that belongs to the heart with it, and heart_vessels.py's `Room.warp`
  (WORK/heart_room.npz) presses its wall in where a coronary vessel needs room under the pericardium. The great vessels'
  roots and the pulmonary veins of the vessel layer need both moves, in that order, to meet the heart as it is built.
- lungs_report.json lists the vessels the lungs give way to (`vessels_counted`) and the thin wall vessels they
  do not (`thin_wall_vessels_left_out`): those lie in the chest wall outside the pleura in the body, while
  Z-Anatomy's curves for them float inside its lungs, so the vessel layer has to lay them on the wall.
- airway_names.npz keeps the Z-Anatomy name of every face of the bronchial tree (segmental bronchi), and each
  lobe's triangles carry the material slot of their bronchopulmonary segment: both are for the landmarks.
