# Retinacula and aponeuroses of the arm and the leg, the quadriceps tendon, and muscles put back to their bones

Ten tendon sheets that Z-Anatomy lacks, laid over the app's own bones, tendons, ligaments, nerves and vessels, and the
common tendon of the four quadriceps muscles, which it lacks too. They are parts of the muscle layer (with `_r` in the
models; the left side is mirrored by the app):

| part | layer, region, place | VTT page |
|---|---|---|
| `muscle.bicipital_aponeurosis` | arm, after the biceps | 86 |
| `muscle.palmar_aponeurosis` | hand, first | 92 |
| `muscle.flexor_retinaculum_hand` | hand, second | 93 |
| `muscle.extensor_retinaculum_hand` | hand, last | 95 |
| `muscle.superior_extensor_retinaculum`, `muscle.inferior_extensor_retinaculum` | leg, with the front muscles | 124 |
| `muscle.superior_fibular_retinaculum`, `muscle.inferior_fibular_retinaculum` | leg, with the outer muscles | 126 |
| `muscle.flexor_retinaculum_foot` | leg, with the back muscles | 128 |
| `muscle.plantar_aponeurosis` | foot, between the back of the foot and the sole | 129 |
| `muscle.quadriceps_tendon` | thigh, after the four parts of the quadriceps | 115 (figure), 116 |

## Files

| file | holds |
|---|---|
| `sheet_parts.py` | names, place in the parts tree, facts with their sources, relations, memory tips, landmarks (`MARKS`) |
| `arm.py`, `leg.py` | the course of every sheet, and what lies under it |
| `wrap.py`, `finish.py` | laying a sheet (rows pulled tight over what is under them) and giving it thickness, per level |
| `build.py` | puts the sheets into the models and moves what runs on them clear; writes `laid.json` (their ends and middles) |
| `content.py` | writes the packs, the shared files, the Latin names, what holds each sheet in the Plays (`HELD`) and the tendons that the spread moves in one piece with their muscle (`GOES_WITH` in `sheet_parts.py`) |
| `landmarks.py` | paints the landmarks and writes their cards |
| `check.py` | no nerve or vessel lies in a sheet, and each runs on the side the books give it |
| `palm_piece.npz` | the lower end of the palmaris longus, cut off by `build.py`: the middle of the palmar aponeurosis |
| `thigh.py` | the vastus medialis back to the linea aspera and the adductors behind it, with the deep femoral vessels between them |
| `forearm.py` | extensor and flexor carpi ulnaris out of the ulna and at its back border, the anconeus beside them |
| `reshape.py` | what both use to change a muscle's shape: bent by a map, wrinkles and folds taken out, thinned again |
| `quadriceps.py` | the quadriceps tendon and the new lower ends of the four muscles; its measures and their sources stand at the top |
| `quadriceps.npz` | the front of the rectus femoris and the outer face of the vastus intermedius as the whole muscles had them (the tendon lies there): kept by the first run of `build.py leg` for a second run on muscles that are cut |

## Order

Run it after any rebuild of the muscles, ligaments, nerves or vessels of the arm or the leg, and after
`tools/muscles/build_content.py`, `tools/muscles/build_motions.py` or `tools/arm_muscles/build_content.py`, which write
the packs from their own tables and drop these parts. The models go first, one limb at a time:

```
python3 -I tools/tendons/apply.py lower_limb_muscles --only semimembranosus,semitendinosus,gracilis,vastus_intermedius,extensor_digitorum_brevis      # their tendon marks (once)
python3 -I tools/sheets/build.py arm              # needs numpy, scipy, trimesh, embreex, shapely, manifold3d, mapbox_earcut
python3 -I tools/sheets/build.py leg
python3 -I tools/sheets/check.py                  # nerves and vessels against the sheets: must end SHEETS: PASS (two seconds)
python3 -I tools/tendons/even.py                  # the last step of all that write tendon marks: their borders run evenly (half a minute)
python3 tools/sheets/content.py
python3 -I tools/sheets/landmarks.py arm leg
python3 tools/relations/painted.py; python3 tools/relations/muscles.py; python3 tools/relations/names.py
node tools/relations/across.mjs
python3 tools/latin_names/match.py <ta98.sqlite> .; python3 tools/latin_names/build.py <ta98.sqlite>
python3 tools/soft_questions/build.py --keep upper_limb_muscles lower_limb_muscles      # the old questions keep their choices
python3 tools/motions/attached.py                 # the tendons that a muscle runs out into ("tendons" in motions.json)
python3 tools/muscle_colours/apply.py             # each part its own red in "Colour by bone" (numpy, scipy; a minute and a half)
```

`build.py` can run again on its own result: a sheet is laid afresh, and what was moved clear of it stays where it is. After
a change in `arm.py` or `leg.py` start from the models without the sheets, or the parts on them keep their old places.
On its own result the whole arm does not stand quite still: the flexor retinaculum bows out into the room that the palmaris
longus made for it, by up to 1.5 mm, and lifts the ulnar nerve further. To change one sheet, lay that one alone:
`build.py arm --only bicipital_aponeurosis`; every other part stays as it is, to the last bit. `landmarks.py` has the same
option, and needs it by now: the ends of the muscles that it paints beside the sheets have been painted again since, by
`tools/landmark_levels`.
Its ends have moved then: `content.py --held` writes only where each sheet is held in the Plays.

The vessels are laid by `tools/vessels/planes.py` clear of the sheets that are there (`STRAPS`), so nothing has to be moved
for them here. What runs beneath a sheet that has to give way (the brachial artery and its veins under the bicipital
aponeurosis) is let through it there (`THROUGH`), the sheet is laid over them here, and then the vessels once more, for the vein
that lies on it.
Two runs on the same models give the same files, byte for byte (2026-12-23: the parts are shaded in the order of their
names; in the order of a set the shading differed by up to 3 % from run to run).

Checks: `tools/sheets/check.py`, `tools/outward/turn.py REGION --check` (0 for the muscles, nerves and vessels of both limbs),
`tools/relations/check.mjs`, `tools/layer_check.py`, `tools/caps/check.mjs`, `tools/soft_landmarks/attach_names.py`, and
`tests/motion_attach.mjs`, `motion_clip.mjs`, `motion_visible.mjs`, `layers_move.mjs` for the Plays.

## Muscles that the source has in the wrong place at a bone

The cross-sections showed them (2026-12-23); the textbooks and the measures stand at the top of `thigh.py` and `forearm.py`.
`build.py` does these first, before the sheets are laid, and leaves a model alone that has them already:

- **Thigh**: the vastus medialis stopped half way round the inner side of the femur, and pectineus and the adductors ended
  on the bare bone in front of the linea aspera. They are turned round the shaft, near the bone only: the outer faces, those
  one sees, stay. What runs between them goes along, every cross-section of a vessel as a whole.
- **Forearm**: the ulnar head of extensor carpi ulnaris ran down inside the ulna. It lies behind the bone now, in the hollow
  that the humeral head leaves for it, and both go over into one tendon to metacarpal V. Flexor carpi ulnaris reaches the
  back border, and nothing lies over that border any more.

`landmarks.py` paints the ends of these muscles at the bone anew (`AT_FEMUR`, `AT_ULNA`). The back border of the ulna is a
table in `forearm.py` (the ridge of the bone itself): the area `ulna.posterior_border` of 10.4.2 lies beside it.
To change such a shape start from the models without the correction. Sharp folds show as ink lines in the app
(`js/inner-lines.js`: over 76 degrees and 25 mm long): `reshape.unfolded` takes them out.
Where flesh is drawn out over a bone (`thigh.Flap`), look at it close up, alone with the bone: slips and notches of the source's
edge become long folds, its tendon mark becomes patches, and its small triangles become slivers that lean to all sides. So the
edge is laid on its line height by height, the thin part gets the face of the string, the mark is worked out anew from the
distance to the line, and `reshape.flipped` joins the points to rounder triangles there. Never flip a belly's triangles: its
fibres are drawn by their edges.

## Rules

- A sheet lies on what the book says it covers and nothing cuts through it: `build.py` prints how far it had to be lifted.
  A lift of more than about 4 mm means that something under it lies in the wrong place; look there first.
- What runs over a strap (veins and skin nerves at the ankle, the ulnar nerve and the palmaris longus at the wrist, the
  muscles that arise from the flexor retinaculum) is moved clear of it, never the other way round (`LIES_ON`, `THEN`).
- The tendons of the abductor pollicis longus and the extensor pollicis brevis lay over the wrist extensors at the height
  of the strap. They cross them 4 to 6 cm above the wrist and run side by side in the first compartment, so `arm.COURSE`
  moves them (up to 1 cm). The table holds places, not shifts: a second run moves nothing.
- Told on the card but not drawn: the fibres that part the two fibular tendons at the trochlea, the septa between the
  compartments of the wrist and of the tarsal tunnel, the skin ligaments of palm and sole.
- They have no Play of their own ("static" in motions.json, like the iliotibial tract) and go along in the Plays of what
  they lie on. A strap across a joint is held by its ends (`HELD` in `sheet_parts.py`, `sheets` in motions.json,
  `_sheets` in `js/muscle_motion.js`): each end goes with its bone, the rest spans between, and where a tendon or
  a bone rises under it, it is lifted as far as that rises. The biceps sheet starts on the biceps tendon and goes with
  it: straight fibres run from there to its end on the forearm, so it stays taut when the elbow bends (`_heldBy`). The
  flexor retinaculum of the hand and the sheets of palm and sole follow the nearest bones, like every other soft part.
- They are pale all over: `build.py` writes the tendon mark, and `WHOLE` in `tools/tendons/manual.py` keeps it when
  `tools/tendons/apply.py` runs again. They have no single bone of origin, so `WITHOUT` in `tools/soft_questions/ends.py`
  leaves them out of the "which bone" questions.
- A landmark is a place the book names: what the sheet is fixed to, the six compartments of the wrist, the limbs of the Y
  at the ankle, the bands to the fingers and toes. `tools/soft_landmarks/build.py` leaves them alone (`attach_extra.json`).
- A row "passes beneath" (`passes_under`) stands on the card of what runs there and on the strap's, there in the order of
  the book.

## The quadriceps tendon

- In the source the lower ends of all four muscles run on behind the kneecap, between it and the femur, down to the
  tibia. `build.py leg` cuts each one off where the common tendon begins (`quadriceps.CUT`: the vasti between y 0.449
  and 0.484 m, the vastus intermedius at 0.4765, the rectus femoris along a tongue up to 0.534) and lays its end against
  the tendon. The tendon ends on the base and the borders of the kneecap; from the kneecap to the tibia runs the patellar
  ligament, a part of the ligament layer. With the Ligaments layer off nothing is drawn between kneecap and tibia.
- It has three layers (rectus femoris; vastus medialis and lateralis; vastus intermedius): they are landmarks of the
  tendon, not parts.
- The same run mends the front lower corner of the iliotibial tract (y 0.39 to 0.414 m), torn in the source.
- NEVER run `tools/baked_lines/bake.py` over the leg or arm muscles for these parts: it finds the lines of every muscle
  anew. The app draws no baked lines on muscles (`js/inner-lines.js` finds their sharp folds on the model itself), so
  the new parts need no entry in `baked_lines.json`; `build.py arm` only renews the entries of what it cuts or moves
  (`lines`), and the leg's file stays as it is.
- In a Play the tendon follows the kneecap. `sheets: { "muscle.quadriceps_tendon_r": { clear: "femur_r" } }` in
  motions.json (`CLEAR`) keeps it off the femur when the knee bends (`_above`, `_under`, `_lifts` in
  `js/muscle_motion.js`). The femur holds all of its points alike, as a bone 25 mm away would (`HOLD`): by the true
  distance its deep face stayed on the femur while the outer one left with the kneecap, and its edges tore.
- The four heads ride on it (`ENDS_ON`, `onto` in motions.json; `_rideOn`, `_rideAt`, `_rideBy`). A point goes as the
  tendon would at that very place: whole up to 3 mm from the tendon, less and less up to 40 mm (`RIDE`). What lies on the
  femur goes along only in the nearer half of that reach (`ON`; `tests/motion_attach.mjs` counts it the same way). A point
  that goes part of the way goes it round the axis of the knee (`_roundOf`): straight on, it would pass through the
  condyle. The heads are lifted off the femur like the tendon, and looked at a second time where the lifts took them.
- What that gives with the knee bent 80 degrees (2026-12-23): no edge of the tendon, of vastus lateralis and intermedius
  or of the rectus femoris grows to 3 times its length, of the vastus medialis about 80 of 9000 do, the longest 3.9 times;
  tendon, vastus lateralis and intermedius are not in the femur, the vastus medialis is 2.4 mm deep at most (2.0 at rest).
- The lighter models have fewer points than the first build gave them (`size` in `quadriceps.layers`, `BESIDE_TENDON` in
  `build.py`): every point of a part that moves costs time in every picture, and at medium detail the heads had twice as
  many as before. Compare two versions by turns in one browser; the machine's own pace changes from minute to minute.
- The insertion of a muscle that is cut off at a sheet (the four heads here, the palmaris longus at the palm) is painted
  where it touches the sheet, so most of that place looks at the sheet. `landmarks.py` sets its pin on a point with
  nothing at all in front of it, so that the name shows from the side the muscle is seen from. The vastus intermedius
  has no such point (it lies under the tendon) and keeps the middle of the place: its name shows when the tendon is out
  of the way.
- What the measures were held against: `tests/motion_clip.mjs` on the leg muscles (the sum must not grow: 1374 cm2 with
  the tendon, 1420 without, 2026-12-23), the Plays at the knee with the Bones layer off, the three levels of detail.
