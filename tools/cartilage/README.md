# Cartilages that are parts of their own (tools/cartilage)

Thread "Add the missing cartilage", 2026-12-21. The person's choice (decision card, 2026-12-21,
"No button, nothing moves"): there is **no cartilage switch**. Cartilage shows where the books
teach it:

| cartilage | where it shows | how |
|---|---|---|
| nose (this folder) | with the skull's bones, also when the skull is opened by itself | member region `nose_cartilages`, registry layer `cartilage` (`js/mix.js` HARD: it loads with the bones, like the larynx), and named in the skull's registry key `with` |
| ear (this folder) | with the skull's bones, the same way | member region `ear_cartilages` (see "The ear" below) |
| larynx | with the skull's bones | `tools/head_neck` (already there) |
| rib cartilages | parts of the ribcage | `models/thorax` (already there) |
| discs, menisci, labra, joint discs | with the ligaments | `lig.*` parts of the `*_ligaments` members (already there) |
| joint surfaces (articular cartilage) | with the ligaments, inside each joint's group, before its capsule and ligaments | member regions `<region>_joint_cartilages`, registry layer `ligament` (see "Joint-surface cartilage" below) |

Nothing that existed moves. The trachea's and bronchi's cartilages belong to the chest organs.

## Where the textbook puts the nose's cartilages

VTT chapter 8 (Hệ hô hấp), 8.2.1 Mũi > 8.2.1.1 Mũi ngoài > 8.2.1.1.1 **Các sụn mũi** (book page 182)
and Hình 8.3 "Các sụn mũi" (page 183). The Parts panel follows it: heading "Mũi", one group
"Các sụn mũi". The names are VTT's own (sụn vách mũi, sụn mũi bên, sụn cánh mũi lớn). VTT's figure
labels whole cartilages only, so the two crura of the major alar cartilage are full-detail ("All")
landmarks, not Core.

## Rebuild order (nose)

Needs the Blender module and the Z-Anatomy file as for every soft layer (`tools/muscles/README.md`:
`/tmp/bvenv` with bpy, trimesh, numpy, scipy; `/tmp/za/Z-Anatomy/Startup.blend`), and the TA98
database for the Latin names (`tools/latin_names/README.md`).

```
REGION=nose LAYER=cartilage NO_PREVIEW=1 sh tools/muscles/run_all.sh    # models/nose_cartilages/cartilages_{full,medium,low}.glb + build_report.json
python3 tools/cartilage/build_content.py nose                           # manifest, cards, facts, tips, relations, tree, spread; shared files; the registry
/tmp/bvenv/bin/python tools/cartilage/landmarks.py nose                 # the crura, painted on both sides
python3 tools/soft_questions/build.py nose_cartilages                   # "tap it" for every part and landmark
python3 tools/cartilage/questions.py nose                               # "name it" (three parts only: the fourth choice is the nasal bone)
node tools/ethmoid_model/make_mo.mjs models/nose_cartilages/cartilages  # the packed twins (.mo.glb) at three levels; then build_content.py once more ("packed" in the registry)
python3 -I tools/latin_names/match.py /tmp/ta/db/ta98.sqlite .
python3 -I tools/latin_names/build.py /tmp/ta/db/ta98.sqlite
node tools/caps/check.mjs
python3 tools/layer_check.py
```

After any of it the Relations tab's three steps: `python3 tools/relations/painted.py`,
`python3 tools/relations/names.py`, `node tools/relations/across.mjs`, then
`node tools/relations/check.mjs` (it must end "RELATIONS: PASS").

The skull is the app's first page, so what stands in its `with` list has to be packed: a member
without a packed twin, or with a broken one, makes the page fetch every plain file as a second
download, without a word. `node tests/parts_trees.mjs` and a look at the page's requests show both.

Every step is idempotent. `build_content.py` stops when a fact has fewer than two sources, a source
id is unknown, a relation names a card that does not exist, or the model's parts and the data's
cards differ.

## Files

- `data_nose.py`: everything that is said about the nose's cartilages (names, also-called names,
  Latin, facts with their sources, relations, tips, landmarks, the tree). Change content here, never
  in `content/nose_cartilages/` by hand.
- `tools/muscles/regions/nose_cartilage.py`: which Z-Anatomy objects make the five parts.
- `build_content.py`, `landmarks.py`, `questions.py`: general for any `data_<name>.py`.

## What the model does not have

- The minor alar, accessory and vomeronasal cartilages are in neither Z-Anatomy nor BodyParts3D.
  They are named on the group card ("Các sụn mũi") and not drawn.
- "Trụ ngoài" (crus laterale) is a pattern name beside Vinmec's "trụ trong", marked draft until a
  Vietnamese book names it.

## The ear

VTT teaches the auricle in the chapter on the sense organs (6.2.2.1.1 Loa tai, page 143): skin,
cartilage, ligaments and muscles, with its ridges and hollows by name. The Parts panel follows it:
heading "Tai", group "Tai ngoài", part "sụn loa tai" (also called "sụn vành tai").

No free source has the auricle's cartilage as a model: Z-Anatomy has its skin, in 21 pieces named
for the ridges and hollows. `ear.py` makes the cartilage from that skin: one plate 1.0 mm under the
front skin, 1.4 to 2.4 mm thick by place (the published means and their sources are in its header),
none in the lobule and none between the tragus and the crus of the helix, where the living one has
a gap too. So its folds are those of the model's own ear.

```
/tmp/bvenv/bin/python -I tools/cartilage/ear.py /tmp/cartilage_build/ear.npz /tmp/ear_cartilages_build   # both ears; raw.npz, skin.npz (how far each point is from the border of each named place)
REGION=ear LAYER=cartilage /tmp/bvenv/bin/python tools/muscles/decimate.py /tmp/ear_cartilages_build      # then bake.py, write_glb.mjs, check.py the same way
python3 tools/cartilage/build_content.py ear
/tmp/bvenv/bin/python tools/cartilage/landmarks.py ear                  # its 12 ridges and hollows, both sides, from skin.npz
python3 tools/cartilage/build_content.py ear                            # again: the cards of the places just painted
python3 tools/soft_questions/build.py ear_cartilages && python3 tools/cartilage/questions.py ear
node tools/ethmoid_model/make_mo.mjs models/ear_cartilages/cartilages   # the packed twins, as for the nose
```

and the Latin names, the Relations steps and the checks as for the nose. `data_ear.py` holds all that is said,
`tools/muscles/regions/ear_cartilage.py` the parts and triangle budgets.

Not drawn, because the source's skin does not show it: the spine and the tail of the helix with the
fissure beside it, and the cartilage of the ear canal's outer third. The bulges on the back of the
cartilage and the auricular tubercle have no Vietnamese name in the books read, so they are no
landmarks. VTT's "hố ghe" is named there beside "hố thuyền" without a place, so it is not used.

## Joint-surface cartilage

VTT's joint chapters open every joint with "Mặt khớp" (the surfaces, "có sụn khớp che phủ") and
then "Phương tiện nối khớp" (capsule, ligaments). The Parts panel follows that order: the cartilage
of a joint's surfaces is listed first in the joint's own group ("Khớp gối"), then the capsule and
the ligaments that were there. One part per sheet of cartilage on one bone at the big joints (hip,
knee, upper tibiofibular joint, ankle: VTT's own "Mặt khớp" items); one part per joint, or set of
like joints, in the foot, where VTT only names the joints.

How a member is made (the leg: `lower_limb_joint_cartilages`):

```
/tmp/bvenv/bin/python -I tools/cartilage/za_surfaces.py -- /tmp/za/Z-Anatomy/Startup.blend /tmp/cartilage_build/surfaces.npz
                                                              # the source's "Cartilage" material faces of every bone (its joint surfaces), once
/tmp/bvenv/bin/python -I tools/cartilage/articular.py lower_limb    # the shells at three levels; models/<member>/shells.json and extra_lines.json
REGION=lower_limb_joints LAYER=ligament /tmp/bvenv/bin/python tools/muscles/bake.py /tmp/lower_limb_joint_cartilages_build
/tmp/bvenv/bin/python -I tools/cartilage/sheet_shade.py /tmp/lower_limb_joint_cartilages_build   # shaded as the bone it lies on
REGION=lower_limb_joints LAYER=ligament node tools/muscles/write_glb.mjs /tmp/lower_limb_joint_cartilages_build
REGION=lower_limb_joints LAYER=ligament /tmp/bvenv/bin/python tools/muscles/check.py     # closed, no open edges
ONLY=lower_limb_joint_cartilages python3 -I tools/baked_lines/bake.py                    # the ink lines: each sheet's border and nothing else
python3 tools/cartilage/build_content.py joints_lower_limb          # manifest (with "on", "on_lines"), cards, facts, relations, tree, spread; shared files; the registry
python3 tools/soft_questions/build.py lower_limb_joint_cartilages
python3 -I tools/latin_names/match.py /tmp/ta/db/ta98.sqlite . && python3 -I tools/latin_names/build.py /tmp/ta/db/ta98.sqlite
/tmp/bvenv/bin/python tools/cartilage/check_facets.py lower_limb /tmp/cartilage_build/surfaces.npz   # are both surfaces of every joint there, and alike in size?
/tmp/bvenv/bin/python tools/cartilage/repaint.py                    # the bones' own joint-surface landmarks and the joints' cards, from the finished sheets (all pages)
python3 tools/relations/painted.py && python3 tools/relations/names.py && node tools/relations/across.mjs && node tools/relations/check.mjs
node tools/caps/check.mjs && node tests/parts_trees.mjs && python3 tools/layer_check.py
NODE_PATH=<where playwright is> node tests/cartilage_on.mjs "<site>/index.html?section=mix-lower_limb--bone-ligament"
```

Files: `joints_<name>.py` (which surfaces make which part, the thickness asked for and its sources,
what is left out and why), `data_joints_<name>.py` (all that is said: names, facts with sources,
the groups, the colour), `articular.py` + `surface_rules.py` (the builder), `sheet_shade.py`,
`za_surfaces.py` (reads the source), `check_facets.py` (compares the two surfaces of every joint),
`joint_areas.py` + `repaint.py` (the bones' landmarks).

Rules of the shape (all in `articular.py`'s header):

- The arm's wrist and hand stand elsewhere on the forearm than in the source (`tools/wrist`): `placed` in
  `joints_upper_limb.py` takes the marks along with their bones. The places written in that file are those of the app's bones.
- The shell is built on the app's own bone, on the area the source marks as joint surface. The
  source marks whole triangles, so its own border is a zigzag; the sheet ends along a smooth line
  through the middle of that zigzag which keeps the area of every piece. Where the sheets of two
  joints meet on one bone (the lunate, the scaphoid) they part along a smoothed line too.
- Its thickness is the published mean for that surface, never more than its share of the room to
  the facing bone, and it stays below the outer face of any capsule, ligament, meniscus, labrum or
  disc that lies over it (it may lie inside such a part, it never comes out through one; looked at on
  a close grid of points, the triangles cut finer under such a part). Where the model leaves it no
  room it is 0.05 mm thick, never a hole: there is no bare spot inside a sheet. Only where the outer
  face of a capsule lies on the bone itself it is a film of 0.005 mm, so that it shows there no more
  than the bone already does.
- That holds at rest. In a joint bent as far as it goes a capsule lies closer on the bones, and a few
  square millimetres of the sheets show through it. Holding the sheets under the capsules in those
  positions as well was tried on the arm: it leaves the scaphoid's upper surface a tenth of a millimetre
  thin. What helps is the ligament's own way in the movement (`tools/ligaments/refit/fit/follow.py`,
  which looks at the bones with the cartilage on them): run it again when sheets have grown.
- No steps: where something holds the sheet down its thickness changes gently (half a millimetre
  per millimetre at most), and at its border it rises from nothing along a rounded lip. The two
  faces meet in one line on the bone's surface, without a wall.
- The app inks the border of each sheet and nothing inside it. The builder lists those lines
  (`models/<member>/extra_lines.json`, `"only_listed"`), `tools/baked_lines/bake.py` turns the list
  into the member's `baked_lines.json`. Left to itself the app would ink every fold of more than
  42 degrees, the lip and every dent among them.
- `sheet_shade.py`: a sheet is shaded with the bone's own smooth normals, so its thin lip and the
  places where a meniscus or capsule of the model holds it down do not show as spikes and dents. And
  it keeps only the shadow of its own form: the bake's fine shadow, cast by everything round a point,
  would mark it with dark blotches in the tight space of the joint.

So a sheet is thinner than in life wherever the model's joint is tighter than life or a capsule or
meniscus of the model lies on the bone (the small joints of the foot, the tibia under the menisci,
the femoral condyles under the capsule), and one thickness per surface stands for cartilage that in
life varies across it. `shells.json` gives, part by part, the thickness reached and what held it
down. Left out on purpose: the tibiofibular syndesmosis (a fibrous joint: VTT 5.2.1.10.2), which the
source marks.

The source's marks are not taken on trust. `check_facets.py` lists, bone by bone, the ground that looks
at a neighbour's joint surface from close by and carries none, and the marked ground that looks at
nothing. What it points at is looked up, and where published studies or two books say more than the
marks, the joints file carries the correction with its numbers and sources beside it. The rules are
explained in `surface_rules.py`: `EDITS` for a surface marked too large or too small, `MORE` for a
facet left out beside a marked one, `MARKED` and `ADDED` for a bone or a surface with no mark at all.
Corrected so far:

- shoulder: the socket's cartilage ends under the middle of the labrum, which is fixed round it.
- elbow: the groove between the capitulum and the trochlea is covered (the rim of the radial head runs
  in it); a strip 4.5 mm wide across the middle of the ulna's trochlear notch is bare, and so is a third
  of the side of the radial head.
- wrist and hand: the rough sides of the scaphoid and the lunate are bare; added are the lunate's facet
  for the scaphoid, the trapezium's for the second metacarpal, and the facets of the second to fifth
  metacarpal bases for each other. On the scaphoid the source takes the tubercle, at the front of the lower
  end, for the facet of the trapezium: it is bare now, the whole lower surface (trapezium, trapezoid) is
  covered, and so is the narrow facet for the lunate. All eight wrist bones were held against three real
  wrists (`tools/wrist`; measured only, nothing of them is in the app) to see which neighbour each side of
  them faces; the marks of the other seven agree with them.
- knee: the lower quarter of the kneecap's back, behind the apex, is bare.
- ankle: the facets of the outer malleolus and of the talus for each other run down to their points.
- foot: the outer sides of the intermediate and lateral cuneiforms and of the fifth metatarsal's base carry
  the facets the books give them, not the whole side; added are the small facets between the medial
  cuneiform and the second metatarsal, between the medial and the intermediate cuneiform, and between the
  second, third and fourth metatarsals and the lateral cuneiform.
- pubic symphysis: a long oval on the inner face that runs down and back (30 to 35 mm by 10 to 12), where
  the source marks a shorter patch that turns round onto the front of the bone.
- skull base and spine: the occipital condyles and the upper facets of the sacrum and of the fifth lumbar
  vertebra end where the smaller surfaces they lie against do; six upper facets of the neck and the back,
  marked half as large as the lower ones that lie on them, are completed.

Known and left as the source has it, for want of a second measurement: the band on the side of the
ulna's head is 16 mm high, more than one would expect.

The bones' own landmarks and the joints' cards. A joint surface shows in three places: as the sheet, as
a landmark of its bone, and in the colours of the joint's own card. `joint_areas.py` lists every such
landmark and card of the six pages and the sheets that lie on it; `repaint.py` paints them from the
finished sheets, on both sides and at every level, so that the three show one surface. It is run whole
after the sheets are written, and again after any tool that paints those landmarks
(`tools/joint_marks/build.py`, `tools/joints/cards.py`), then `tools/landmark_levels/shapes.py` (it lays
the pubic arch, the subpubic angle and the pelvic outlet to the symphysial surface), then
`tools/relations/painted.py`. Two notes:

- Do not run `tools/pelvis/build_pelvis.py` whole any more: it would undo later work on that page's cards.
- When another branch has changed `landmarks.json` or `landmark_regions*.json`, take that branch's files
  and run `repaint.py` again; the two sets of painted values cannot be joined line by line.

Jaw, skull base, spine, ribcage and pelvis (`joints_skull.py`, `joints_vertebral_column.py`,
`joints_thorax.py`, `joints_pelvis.py`):

- A sheet belongs to the page of the bone it lies on. So a joint between two pages (the occipital bone
  and the first vertebra, a rib and its vertebrae, the clavicle and the manubrium) has each surface on
  its own bone's page, in the joint's own group, under the heading the group has there.
- Where the source marks nothing on a bone, or leaves out one of its surfaces, the surface is found on
  the app's own model (`MARKED`, `ADDED` in the joints file, each with its reason): inside the joint's
  capsule (the jaw's socket), straight across from the neighbour's facet (the seventh neck vertebra),
  where bone lies against bone or ligament (both sides of the dens), where the app paints the landmark (the
  clavicular notch), or as the mirror image of the other side (a few costal facets).
- Left out, because no sheet can be drawn there: the end faces of the vertebral bodies (the app's discs
  fill the whole space between the bones), the manubriosternal and xiphisternal joints (the model's bones
  touch), the first costal notch (its cartilage is joined to the bone, no joint space). The costochondral
  and interchondral joints are the costal cartilages themselves.

Colour: one soft green for every cartilage in both looks, so that it is told at a glance from cream
bone, white ligaments and grey capsules, and never looks like the blue highlight of a picked part (it was
light blue, as in VTT's figures, until the person saw the two side by side on 2026-12-28). It is set once, in `js/tissue.js` (`CARTILAGE_COLOUR`), for
the whole cartilage layer (nose, ear, larynx, ribs), for these sheets and for the menisci, labra and
discs that lie among the ligaments; the colours in the model lists are not used for them. The ligaments'
and capsules' own tones come from `tools/ligaments/tones.py`. The card's group line reads "Sụn khớp" /
"Joint cartilage" (class `joint_cartilage`).

The room a capsule or meniscus should leave: `articular.py <name> SURFACES.npz WORKDIR --bare` makes
the sheets as thick as the bones alone allow, as if nothing lay over them. Whoever shapes the
capsules, menisci, labra and discs can keep them outside those. After any change to those parts the
sheets are built again, or one may come through a new shape.

What the app's shared code does for these members:

- `js/joined.js`: a tree node with `"join": true` goes into the same layer's node, or the group with
  the same id, of an earlier member under the same heading, its entries first. That is how a second
  member of one layer lists its parts inside the first one's joint groups. A group the earlier member
  does not have (the lateral atlanto-axial joint) is put after the one it follows in its own list. The
  marked node may also come first: it then waits for the one it belongs to. Two members of one layer under
  one heading keep that heading (they used to make the whole list fall back to plain groups), and
  `js/tree.js` lets groups be three deep. `tests/parts_trees.mjs` puts together the list of every view the
  app can show and holds it to the app's own rules; the iPad check `regions` runs it.
- `js/sections.js`: the registry key `with` on a region's row names the members that come with it when it
  is opened by itself (the skull's nose and ears).
- `js/muscle_motion.js`: a part whose model-list entry has `"on"` goes with the bone (or, run by
  run, the bones) it lies on, and with nothing else; on a part that lies on several bones each
  listed ink line goes with the bone `"on_lines"` names for it. `tests/cartilage_on.mjs` holds
  every point and both ends of every line to 0.01 mm in every movement at every level.
- `js/riders.js` (`js/viewer.js` `_apartShow`, `js/spread.js` `around`): in the spread such a part goes with its
  bones too, run by run and line by line, and the planner opens the bones up as if they were bare. Only a sheet that
  is picked is planned for: it stays and its bones go away from it. The iPad check `cartspread` holds every point to
  0.01 mm of its own bone.
- `js/feat_landmarks.js`: the Landmarks tab says "this part", not "this bone", for anything that is
  not of the bone layer.
- `js/viewer.js` (`setBare`), `js/regions.js`, `js/twins.js`: while the painted landmarks of a bone are on
  show, the sheets that lie on it go see-through and let a tap through, because they would hide what is
  painted under them; they come back with the next choice. The iPad check `cartfade` holds it.
- `js/progress.js`, `js/questions.js`: a question about such a part asks for a cartilage.
- `content/relation_types.json`: `covers` ("covers the joint surface of"). For the Relations tab the
  sheets are filed with the bones, so that they stand under the joints and not among the ligaments.

A sheet of cartilage has no landmarks of its own: no textbook names a part of one, and the named
surfaces under it are the bones' landmarks, shown on the bones. Each part is entered in
`tools/soft_landmarks/attach_extra.json` with no attachments, which `tools/layer_check.py` reads
as "looked at, none".
