# Refitted ligaments

The source (Z-Anatomy) draws every ligament on its own. Put together, many ran through each other, through their
capsule or meniscus, or through the bone, and two sheets in the same place flickered. Here every ligament and capsule
of the seven ligament layers is laid out once more **in the real order of the layers**, along its own path and between
its own attachments (2026-12-22, thread "Fix overlapping ligaments").

    bone < cartilage to come < menisci, discs, labrum < capsule < ligaments on the capsule < muscles and tendons

A part covers no bone that its own card does not name. The joint capsules are drawn in a darker tone than the ligaments on
them (`tools/ligaments/tones.py`).

`shapes/<region>.npz` holds the result for the app's three detail levels, and the model build uses it:

| file | what it does |
| --- | --- |
| `apply.py` | puts the shapes over the plainly reduced source parts (step 2b of `tools/muscles/run_all.sh`) |
| `after_build.sh` | after the models are written: splits the larynx off the spine (`split_larynx.py`), turns inside-out surfaces (`tools/outward/turn.py`), chooses the ink lines (`lines.py`) and bakes them, brings the sizes and centres in `manifest.json` in line (`manifest.py`) |
| `collect.py` | puts the fitted joints into `shapes/<region>.npz` |
| `keep_shade.py <file.glb> <rev>` | after a build: parts whose shape did not change get their old baked shading back, so that a comparison with the live models shows only what was meant |
| `fit/` | the fit itself; only needed when a joint is to be changed |

**Rebuild a layer** (shapes as they are): `LAYER=ligament REGION=<region> NO_PREVIEW=1 GT_MODULES=<dir>/ sh tools/muscles/run_all.sh [blend]`,
then the content, landmarks and questions of the layer (`tools/ligaments/build_content.py` for the leg, `build_region.py`
for the others, `tools/soft_landmarks`, `tools/soft_questions`, `tools/layer_check.py`). The registry entry of each ligament
layer in `index.html` carries `"baked_lines": true`.

## Fitting a joint

    cd tools/ligaments/refit/fit                 # python with numpy, scipy, bpy, libigl, embreex, manifold3d, trimesh, scikit-image, fast_simplification, pymeshfix
    python sources.py                            # once: closed copies of the source shapes (needs raw.npz of the ligament builds)
    sh run.sh knee                               # fit_knee.py, then the three levels side by side (lv.py); logs in REFIT_WORK
    python ../collect.py lower_limb knee hip ankle foot toes
    sh tuck_all.sh                               # muscles on: the ligaments give way under tendons (tuck.py), then the last tiny spots (specks.py)
    python tuck_apply.py lower_limb              # those points into shapes/lower_limb.npz (once after every collect.py)
    sh crumbs_all.sh lower_limb                  # crumbs of a ligament that came out of its bone again go back in (crumbs.py); when the movement below is worked out already, its points move along

The folders are set in `fit/paths.py`. The source of the ligaments is the raw build (`raw.npz`); the bones and the old ligaments the checks compare with come from a
checkout of a release from before the refit: `git worktree add /tmp/live_wt 9866a35` (9.27.0). Joints of each file (a later joint wins where two hold the same part):

| region | joints |
| --- | --- |
| lower_limb | knee hip ankle foot toes |
| upper_limb | wrist fingers elbow shoulder sc hand plates forearm |
| thorax | sternum ribs second_rib rib_spaces lumbocostal |
| vertebral_column | spine larynx neck larynx_joints (one build; the larynx becomes its own layer afterwards) |
| pelvis | pelvis symphysis |
| skull | jaw |

## How it works

1. **What lies under it.** Bones, and where joint cartilage is planned also those sheets, are joined to one closed solid (`room.py`, `mend.py`).
2. **Solids** (menisci, discs, labrum, cruciate ligaments, cords) are cut free from the bone on a fine grid (`fields.py`, `implicit.py`, `cords.py`);
   the disc of the pubic symphysis and the arch below it are lofts from bone to bone (`fit_symphysis.py`), made again on each level's bones.
3. **Capsules** are one skin: the source's outer face, pushed out smoothly until it clears bone, cartilage and menisci; its rims are carried 1.3 mm into
   the bone they end on, so no gap opens. When it is written out it gets an inner face 0.3 mm inside.
4. **Bands** are laid from deep to superficial: the source's outer face, lifted smoothly until it lies 0.45 to 0.5 mm over bone and cartilage and 0.35 mm over deeper
   parts; both ends run into the bone or end on a smooth line on it. A few bands whose source is broken are rebuilt from their own fibres (`ruled.py`),
   the yellow ligaments from the laminae they join (`flava.py`), the plates in the midline from the spinous processes (`midline.py`). Where the source draws a row of
   small ligaments as loose tiles over the joint line (the carpometacarpal ones), each becomes one strap from bone to bone (`STRAPS` in `fit_wrist.py`);
   the radial collateral ligament of the wrist, three sheets joined along one line in the source, is a strap to the trapezium over a slip to the scaphoid (`radial`). The bands from the forearm to the wrist bones follow courses of their own (`COURSES`, see "The wrist set right"). The wrist's capsule, in the
   source a bag over the whole carpus down to the metacarpal bones that hides every ligament there, ends at the first carpal row and at the ulna's head, 3 mm past the joint surfaces (`ends`). Pieces of one ligament
   that cross each other keep the source's order (`check_order.py`). The rim of the shoulder socket has one even inner edge (`even_rim` in `fit_shoulder.py`), and the capsule of the sternoclavicular joint
   ends along a smooth line inside the trunk's bones, which are not there when the arm is shown alone (`even_end` in `fit_sc.py`). A free edge that runs towards the bone gets no flap down to it (`side=True`: the membranes between the front ribs).
5. **Levels** (`World.level` in `world.py`). The app shows one detail level for the whole view, so the order must hold inside each level: every outer face is reduced and then laid again
   on that level's own bones and deeper parts, evened out (`rough.py`, `polish.py`, `unfold.py`), the best of several tries is kept, then it gets its thickness back.
6. **Muscles on** (`tuck.py`). Where a small patch of a ligament would show through a tendon that lies on it, the ligament and everything under it is pressed a little nearer to the bone,
   in proportion. Never more than 1.5 mm (2.2 on the light level), never into the bone or a deeper part. The spine and ribs need none: there the ligaments show in the midline,
   between the muscles of both sides. Parts that lie on each other must take their moves from one and the same run: when a new part is added to a joint, its capsule gives way under it as well,
   and with the capsule's old moves the capsule stood out of the new part in spots (the palmar plates of the fingers).
   The joint cartilage counts as a deeper part too: a face that lies over a sheet of `REFIT_CARTILAGES` is not pressed into it. At the thumb's base joint 19 mm² of cartilage had come through the
   capsule that way. So `REFIT_CARTILAGES` must be the checkout whose sheets are live, for this step, for the movement and for the checks.
7. **Tiny spots** (`specks.py`). Where a hair of a bone or of a deeper ligament still shows inside the surface of another one, the upper face is raised there, at most 0.5 mm.
   The external intercostal membranes are raised over the internal intercostal muscles behind them in the same way (`COVER`, at most 1.6 mm).
8. **Undersides** (`under.py`, called by `tuck_apply.py`). A ligament that lies on a capsule has its underside inside the capsule's 0.3 mm, never beyond its inner face, where it would
   show with the bones hidden.
9. **Long thin bands** (`SPLIT` in `tuck_apply.py`): the supraspinous and the deep transverse metatarsal ligament get more points beside the bones they hold. Their shape stays,
   but the attachment marks need triangles there that are not longer than the mark.

10. **Crumbs** (`crumbs.py`). A ligament ends inside the bone it holds. Where the bone's face is uneven, a crumb of it, up to 2 mm2, came out again beyond its border, ringed in ink.
   The points round it go a little further in, at most 1.2 mm.
11. **The front long ligament's upper end** (`cord.py`, after `collect.py` of the spine). Above the axis it is a narrow cord in the midline (Gray, Kenhub), the source's is 15 mm wide up there. The points of its last
   20 mm go inwards and lie in front of the membrane between atlas and axis; everything below the axis keeps the source's width (32 mm in the lower back). Shape and shares go along together.
   Its moves belong to the shapes they were worked out for: after any change of the shapes work them out again before `apply`, which puts them in once.

## Ligaments the source atlas lacks

The textbooks name ligaments that Z-Anatomy has not drawn (the list with its sources: thread "Fix overlapping ligaments", 2026-12-23). They are made here alone:

- In `tools/muscles/regions/<region>_ligament.py` such a part is listed as "... (refit)" (`SHAPED` in `tools/muscles/parts.py`): the build takes no object for it and `apply.py` puts its shape in.
  A part whose raw shape is taken out of another one's object changes the triangles of every plain part of that layer (they share one budget by area), so those parts belong in `shapes/` too.
- A module that lays its parts into the finished world of another joint names that joint in `BASE` and has a function `given(k, record)`: the finished levels of the others, only there for the new ones to lie on.
  `NEW` = the parts it makes, `OUT` = what it writes (new ones and those it changes), `CUT` = parts of the other joint that lose a wrong piece, `JOIN` = a body laid on its own that belongs to
  another part, `SPLIT` = a body of a finished part that becomes a part of its own. Run the joint named in `BASE` first.
- `fit_forearm.py`, `fit_second_rib.py`, `fit_lumbocostal.py` and `fit_rib_spaces.py` write their three levels themselves (no `lv.py`), the last one from the finished levels of sternum and ribs.

| module | laid into | makes |
| --- | --- | --- |
| `fit_neck.py` | spine | capsules of the facet joints (C2 to S1), of the lateral atlantoaxial and of the atlanto-occipital joints; lateral atlanto-occipital ligament, membranes between atlas and axis in front and behind, upright bands of the cruciform ligament. (The upper end of the anterior longitudinal ligament: `cord.py`.) Again: the yellow and interspinous ligaments without a piece between atlas and axis |
| `fit_hand.py` | wrist | saddle joint of the thumb: capsule, anterior oblique, posterior oblique, dorsoradial and first intermetacarpal ligament; interosseous carpometacarpal, radiate carpal and dorsal ulnocarpal ligament. Again: the radiocarpal and palmar ulnocarpal bands and the ulnar collateral ligament of the wrist; the tiles of the thumb leave the ligaments of the fingers II to V |
| `fit_plates.py` | fingers | palmar ligaments of the metacarpophalangeal joints, the deep transverse metacarpal ligament again on their edges |
| `fit_forearm.py` | (none) | the oblique cord again, on both bones |
| `fit_second_rib.py` | (none) | the ligament inside the second sternocostal joint |
| `fit_rib_spaces.py` | sternum, ribs | both intercostal membranes of the first space. Again: the internal ones of the spaces 2 to 11 and the external one of the third, up to the edge of the intercostal muscles (drawn anew in 11.0.0) that take over from them; towards the spine the internal ones join the outer border of the superior costotransverse ligament, behind the intercostal nerve |
| `fit_lumbocostal.py` | (none) | the lumbocostal ligament again, from the lower border of rib 12 to the end of the transverse process of L1, behind the diaphragm (it stood in it) |
| `fit_larynx_joints.py` | larynx | the ceratocricoid ligaments; the capsules of the cricothyroid and cricoarytenoid joints again, round the joints |

A new part of the larynx goes into `models/larynx_ligaments/manifest.json` (its id is enough) before the spine is built: `split_larynx.py` gives every other new part to the spine. Parts that are already there keep their colour (`build_region.py`).

## The wrist set right

The source atlas has the hand 5 to 9 mm too far toward the little finger; the app's bones, tendons and nerves were set right afterwards (`tools/wrist`). The ligaments followed:

- **The tools know which wrist they have** (`place.right()`): on a checkout with the corrected bones `geo.region()` gives its own arm bones instead of those of `REFIT_SOURCE`, and `raws.py` takes the source's
  ligaments along, each point by what the bones round it do (`place.carried`; the three that hold only radius and ulna stay). The joint cartilage that needs room has to be moved too, once:
  `python place.py OUT`, then `REFIT_ROOM=OUT`.
- **Bands from the forearm to the carpus** bent with the wrong places in the source. They are laid anew like tape (`tape.py`: `over` for a straight band, `fan` for a sheet with several slips along their own lines) over a taut
  skin that bridges the hollows between the bones: `COURSES` in `fit_wrist.py` holds for every slip the points its middle runs through and its width there. `GROUND` names the deeper ligament that skin is stretched over too;
  without it a band folds where it crosses the end of that ligament.
- **The capsule** is made anew as well (`bag`): one even skin 0.5 mm over radius, ulna, disc, the first carpal row and their cartilage, pressed under the ligaments that lie on it, with an even border (`ends`, `PAST`).
  Its pouch between radius and ulna ends in front of the interosseous membrane's lower tip. `REFIT_ROOM` has to hold the cartilage that is live beside the wanted sheets: where the live one is thicker it came through the capsule.
- **`settle.py`** brought both into the finished arm without fitting it all again: the 19 ligaments between bones of the hand went along by the one shift of the hand, points and stored shares; the 16 that run over the wrist came
  anew; all of them then gave way under the tendons as they lie now. Every place may be moved once only, the file carries a mark (`mark/wrist`).
  `LINE` there gives single points of a band back to its straight side on the light levels, where one point out of line makes a hook (the radial collateral ligament's slip to the scaphoid).
  `shares shoulder` takes over the shares of another group too: when the movements of its joints in `content/joints.json` changed, its ligaments were worked out again as well.

The bundle in one go: `fit_wrist.py`, `fit_hand.py`, `lv.py wrist|hand LEVEL`, `settle.py place`, `settle.py tuck LEVEL`, `settle.py apply`, the models, `follow_region.py upper_limb LEVEL wrist`, `settle.py shares`, the crumbs, the models.
Whoever fits the whole arm again (`collect.py` with all joints) needs `fit_fingers.py`, `fit_plates.py` and the others run on the corrected checkout too.

## When a joint bends (`js/follow_shares.js`)

In a movement every point of a ligament goes with the bones it belongs to, not with whatever bone is nearest: its ends stay on the bones it is attached to, in between it gives way evenly like a strap,
and where a bone or a deeper ligament would come through it in one of the app's movements (`content/joints.json`) the place is held to that one. This is worked out beforehand:

- `fit/follow.py` works out the shares of the bones for each point: held at the attachments (`tools/soft_landmarks/attach_extra.json`) and, where something would come through, held to that more and
  more; then, for all poses of the joint at once, the least change of single points that keeps every bone and every deeper part under the ligament. These corrections of single points make a band
  uneven, so they are kept only where they pay: where they take away a third or more of what holding alone leaves (a capsule over the head of its bone; not the coracohumeral ligament, which came
  out in zigzags for a ninth less coming through).
- `fit/follow_region.py <region> <level> <group>` does it for the joints of a group and the poses listed there (a minute for a hip, half an hour for the spine).
  `redo=a,b` works out only these ligaments and what lies on them and keeps the rest of the file that is there; `joints=<file>` takes other movements than `content/joints.json`;
  `tag=<text>` writes into a file of its own (`fw_<region>_<group><text>_<level>.pkl`), for a trial; `redo=glued` works out again the ligaments that are part of the wall they lie on;
  `how=<level>` takes for each ligament the way that served best on that level (from its log); `way=<ligament>:<slide>:<on>,...` sets the way of single ligaments by hand, for a trial.
  `jobs=<n>` works out that many ligaments side by side, with the same result. What lies on a changed ligament, and every ligament whose shape is another than in the file, is worked out again too.
  It reads the shapes from the models in `models/`: **build the models first** (step `run_all.sh`), then the shares, then the models again.
- `fit/follow_collect.py <region>` brings it into the form the app reads, three bones a point: `shapes/follow_<region>.npz`. Points that a last clean-up moved by a hair since then go along.
- `put_shares.py <region>` writes it into the models (attributes `_FOLLOW_I`, `_FOLLOW_W`, and the list of bones in the primitive's extras); `after_build.sh` calls it.
- `fit/check_hold.py <region> <level>` lists attachments that lose hold of their bone in a movement (more than 1.5 mm from their place on it). `check_shares.py` looks at the written models:
  every part has its shares on all three levels, every bone in them is one the app has, and every end that has its attachment place on the model (`models/<region>_ligaments/landmarks.json`)
  is led by its bone; `after_build.sh` runs it.

What holds a ligament (`holders` in `follow.py`):

- A ligament in one piece is held by every bone of its table entry that it reaches. One in several pieces (the capsules of the toes, the straps between the ribs) is held piece by piece, each by the
  table's bones it touches, not by those of the toe next to it. Where the table names no bone, or only one, for a piece, the bone it touches holds it too (the strap at rib 11, the one between thumb and
  index finger). `PAIR` names the two bones of each strap where nearness alone would choose wrongly (the superior costotransverse ligament joins rib n to vertebra T n-1).
- Over a joint surface a capsule or strap is not attached, it slides: there only bare bone holds it (the cartilage sheets of `REFIT_CARTILAGES` say where). Discs, menisci and labra (`INNER`) are led by
  what they lie on. Every other ligament is worked out both ways, and with a loose and a firm hold on the ligament below, and the way that lets least through is kept (the log names it: `slide,on`).
  `how=<level>` takes for each ligament the way that served best on that level, which makes the two lighter levels three times as quick.
- A ligament that lies on a capsule, or on another ligament, with half of its points or more is part of that wall (`glued`): it takes the shares of what is under it, so it moves exactly as
  the capsule does and folds along with it. Worked out on their own, the bands on the shoulder capsule came off it and bunched up when the arm was raised. One exception: a band at the rim
  of a capsule that another joint moves (the radioulnar ligaments at the rim of the wrist capsule, in pronation) would be taken into a bone by the wall; where holding it by its own ends,
  with no point moved on its own, lets less than half of that through, it goes by its own ends.
  `OWN` in `follow_region.py` names bands that go by their own ends although they lie on a wall: the dorsal radioulnar ligament (it twisted into points when the forearm turned) and
  the palmar radiocarpal one (the capsule's sharp fold tore it when the hand was bent to the palm). `way=` does the same for a trial. Look at a trial in pictures too: the dorsal radiocarpal and the
  palmar ulnocarpal band let less bone through that way, but the capsule under them came through in more places, so they stay part of the wall.
- The lists at the top hold the exceptions: `ONLY` and `LOOSE` (the ring round the head of the radius stays on the ulna while the radius turns in it, and leads only where it would come through),
  `NOT`, `SEAT` (a ligament that ends on another ligament), `SOFT`.
- `FIRM` in `follow.py`: near these bones a ligament lies still and goes with them alone. The new capsule of the wrist was drawn along with the hand over the edge of the radius, so the lower end of the
  radius came through it when the hand was bent up or down (1,137 mm3 over all poses, 659 in the capsule before); with the firm hold the fold lies beyond that edge (221 mm3). Tried at the shoulder and
  the elbow too: no better there. The dorsal radioulnar ligament's end bridges a hollow of the radius: its middle, 2 mm off the bone, went with the ulna when the forearm turned.
  The palmar radiocarpal one stays with the radius for its first 3.6 mm, so it turns where the hand turns and not at the bone's edge.
- `FOLD` in `follow.py`: a wall that a hinge folds together. The front of the elbow's capsule is pressed into a strip a few millimetres high when the arm is bent; worked out place by place its pieces overtook
  each other and stood in spikes in the crook. Between its line on the humerus and its line on the forearm the share of the forearm now grows in step with the angle round the hinge (`fold()`), so it lies in
  even folds: at 84 degrees the sharp folds that show went from 938 to 464 mm of edge on the full level, from 725 to 303 on the medium one. No more bone comes through it than before on the full level (319 mm3
  over all poses, 455 before), more at the very end on the light ones, inside the crook. Looked at: the knee and the fingers have no such spikes.
- `HOME` in `follow_region.py`: a ligament that is in no joint's fit is worked out with the movements that bend it (the interosseous membrane of the forearm with the elbow).

- `fit/lift.py <region> <part>[,<part> ..] [level ..]` comes last, after `follow_collect.py`: at the end of a movement bone or cartilage can stand out of its capsule although no shares would do better. Between
  the first two neck vertebrae it did with the head turned (11 mm2, 0.6 mm), behind the outer condyle of the thigh bone with the lower leg turned inwards (478 mm2 in one view, 1.9 mm). The tool looks at the
  capsule from 26 sides in every pose that bends it and raises its points at rest by what is missing there, 2 mm at most; shapes and shares get the moved points, then the models are built again. Its rules:
  - Its border stays where it is, all round and round every window in it. It never comes out of a muscle or tendon that lies on it (`headroom()`).
  - A raise has no steps: from point to point it changes by `STEEP` at most, and neighbours rise side by side (`even()`). Otherwise the light models get dents (the back of the shoulder did).
  - Once found it is drawn out to the sides (`sweep()`: it falls by `GENTLE` for each mm, smoothed over `BROAD`), if that lets no more through. Only the points that need it go up at first, and at the back of the
    hip, 1.2 mm high, that left a bump at each of them: creases between neighbouring triangles of 8.4 degrees in the middle instead of 4.3. Drawn out they are 4.8.
  - What lies on the capsule goes up with it (`along()`), except where it is attached to a bone: there the capsule under it stays. What lies inside the joint (`INNER` in `follow.py`: discs, menisci, cruciates) stays.
  - Then every ligament that went along is looked at in all poses (`over()`): where the capsule stands over it by more than it did in the same pose before the raise, it goes a little further, 0.8 mm at most.
    Where that is not enough at rest, or the capsule comes out of a muscle, the capsule goes back there (`lower()`), and all starts again from the shapes before the raise.
  - Whether a place comes out of a muscle is looked for along the way it goes, not straight above it. Looked for above it (as it was until December 2026), a place beside the edge of a muscle that goes a little
    sideways "came out" although it had passed through nothing. At the hip 37, 24 and 34 points (full, medium, low) went back for that, and 173, 477 and 680 mm2 of 2648, 2715 and 2045 (all poses together)
    stayed open whatever the raise.
  - Bone seen beside the capsule's border, through its open end (the toes) or between the capsule and a ligament on it is no finding; cartilage always is.
  - `OPEN`: a bone that lies in an opening of the capsule (the kneecap). `EDGE`: beside what shows in a gap of the capsule (the menisci) it stays, or the gap loses its even border.
  - Used on the facet joints and the neck, the toes, the knee, the fingers, the shoulder, the elbow (light models), the outer end of the collarbone (lightest model) and the hip. Not at the
    wrist and the thumb's saddle joint: short ligaments lie side by side there, and what a raise closes on the capsule it opens on them. Nothing to do at the jaw and between shin bone and fibula.
  - `MOST=<mm>` is the highest raise, 2 if it is not given. With `MOST=0.45` no place of a part ends further than half a millimetre from its old surface, so notes pinned on it need no step in `js/places.js`
    (`tools/places/step.py` calls a part drawn anew from 0.5 mm on). At the hip that was not enough. Its back wall let the head's cartilage through when the thigh bends, 185 mm2 in one view on the full model,
    223 on the medium and 181 on the low one; with 0.45 mm 103, 59 and 121 were left, with 1.2 to 1.5 mm nothing is (0.1 to 0.2 mm2). So the hip has its step.
  - The undersides of the ligaments that went along still end inside the capsule (`under.py`): with the bones hidden they would show through its inner face. They too go no further than `MOST` from where
    they were.
  - `ROUND=<x,y,z,width>`: only what shows round this place (mm, at rest) counts, and only there points rise. For a spot that is left when the rest is done: a raise of the whole part is given up when it brings little in all.
  - `DRY=1` only says what it would do. `RAISED=<file.npz>` keeps what the slow first step found, to try the rest again. Put the shapes back from git before a second run on the same part: each run raises what
    the last one left.
  - The figures it prints, "shows through X mm2 (the largest Y, pose) > X2 (Y2 ..)": X is the sum over all poses and sides as the part is now, Y the largest patch in one view. X2 and Y2 are taken right after
    the raise, before points go back under muscles and held ligaments, so they are too good: for the state after a run take `check_poses.py`. It lists X and Y pose by pose as well:
    compare a change that way, the sum can hide one pose that got worse (a first rule for the knee's back wall took two thirds off the sum and made the patch at two thirds of the bend four times as large).
  - Look at the result with the muscles on as well: beside a tendon the capsule must end at the tendon, not in front of it.
  - A ligament that lies on a capsule can be the part as well. Then the capsule counts as what lies below it, like bone and cartilage: it may not come through the ligament either. No check had looked for that
    before December 2026. The two sheets beside the kneecap (retinacula) let the knee's capsule through in the bent knee: the largest patch in one view was 78 mm2 on the full model, 34 on the medium and
    229 on the low one. The whole wall of the capsule counts, its inner face too: a spot of 4 mm2 that only the inner face made was seen on the pictures and by no tool.
- `fit/relight.py <region> <part> <medium|low> <triangles a body>` draws a light version of a part of many plates again, body by body, with its shares. One simplification over the whole part shares the triangles
  out badly: on the lightest level one interspinous plate kept four of them and stood 10 mm short of its edge. Its painted ends have to be laid again afterwards (`tools/landmark_levels/levels.py`).
- `fit/turn.py` has two last touches to the shares, both used at the elbow. `turn.py level <bone> <ligament> <part> ..` gives the light models of a part the full model's share in the turning of one bone and
  leaves how far they bend: every level works out its shares by itself, and with few points a wall can go along with a turning bone far more than on the full model (on the medium and low level the front of
  the elbow's capsule sank into the joint when the forearm turned). `turn.py firm <bone> <part> <place> <share> <width>` lets a wall go along more with a bone round one place, on every level (the tip of the
  coronoid process came through the same wall when the elbow bent and the forearm turned at once). So look at EVERY level, and at movements put together, not at single ones on the full model alone. Start
  from the shares before them (git), then in this order: `level radius_r annular_radius_r elbow_capsule_r radial_collateral_elbow_r`, `firm ulna_r elbow_capsule_r -219.3,1096,-19 0.3 8`.
- `fit/turn.py lend <region> <part> <home> <from> <to> [<rider> ..]` is for a wall between two bones that slides over HOME's joint surface because it goes with FROM by a share, and FROM turns as well as bends.
  The back wall of the knee's capsule went with the shin bone: with the shin turned outwards or inwards the cartilage of the thigh bone's condyles came through it (286 mm2 in one view on the full model, 119
  on the medium one). Where the wall lies on HOME's side, FROM's share goes to TO, a bone that bends with the joint and does not turn with it (the kneecap's frame), together with as much of HOME's share as it
  takes for the point to bend as far as before. How much that is, is looked for point by point (`FIT`; about one share for one at the knee, a fixed 1/0.75 from the two bones' angles overshot by 1.6 mm in the middle).
  - The change is even along the wall (`EVEN`), or the wall tears beside the notch. It ends where the wall comes near TO itself (`AWAY`) and where FROM is as near as HOME (`SIDE`): wall that lies on the
    shin bone must not fall behind it.
  - The few points that the change would bring down onto HOME in some pose stay as they are (`DOWN`), with their neighbours. That is looked at once. Looked at again and again it takes the gain away.
  - The ligaments named last lie on the wall: each of their points takes the wall's own change at the nearest place of its outer face (`ON`), or their edges stand out of the wall in the bend.
  - Lending only where a point "needs" it (where it comes down with the shin turned) leaves large patches in the turn: tried by height and by depth, with the highest and with the mean of the neighbours.
  - `turn.py lend lower_limb knee_capsule_r femur_r tibia_r+fibula_r patella_r oblique_popliteal_r arcuate_popliteal_r`: over all poses 4304 > 1265 mm2 on the full model and 2569 > 553 on the medium one,
    with the shin turned 2764 > 25 and 1674 > 7. The bend itself stays as it was (the largest patch at the full bend 52.5 > 53.0 mm2); for the front wall of the low model (464 mm2) see `denser.py`.
- `fit/denser.py <region> <part> <level> <finer level> <movement>[@how far] ..` gives a light version of a capsule a few more points where a movement draws its wall out over a joint surface, at the places of the
  finer level and with its shares. A raise cannot do that: it moves the points there are. The front wall of the knee is folded above the kneecap at rest; at the full bend its flat triangles on the low model cut
  through the cartilage of the thigh bone's groove. `denser.py lower_limb knee_capsule_r low medium knee_flexion@1 knee_flexion@0.85` (after `turn.py lend`): 17 points, 464 > 46 mm2 in one view, all poses
  5125 > 865; at rest nothing changes. The painted ends of the part on that level go along, then the landmark tools as always. With more points in one part every other part gets another grain in its baked
  shading: run `keep_shade.py` after the models.
  - A ligament on a capsule gets its points the same way, with finer measures (`SHEET` in the tool), because it lies only tenths of a millimetre over the capsule. Under the vastus medialis there is no room for a
    raise, so on the two light levels points were the only way: 16 and 10 more in the two sheets beside the kneecap on the medium model, 25 and 6 on the low one, 2 in the low ischiofemoral ligament.
  - A new point sits on an edge, and where that edge lies in a fold at rest the point would look another way than its neighbours: it caught other light and stood there as a dark diamond. So the tool keeps the two
    ends of that edge (`<part>__e` in the shapes) and the build gives the point the mean of theirs, in its direction and its shading (`tools/muscles/bake.py`). The rest of the part keeps its shading.
  - The finer level has to be good first: its places and shares are what the new points take. So the full sheets come first (`turn.py even`, then `lift.py`), then medium from full, then low.
- `fit/turn.py even <region> <level> <place> <smooth> <width> <part> ..` evens the shares of a sheet, and of the wall under it, round one place, not where they lie on bone. Beside the outer edge of the kneecap
  they went up and down from point to point, and in the bent knee wall and sheet were pushed into small folds, each into the other. A raise alone, even of 2 mm, left 21 mm2 there; with even shares 0.8 mm is enough.
  - Above the kneecap the wall is drawn out to four times its length at the full bend, and two rows of triangles took nearly all of it: they cut through the cartilage of the groove (52, 44 and 31 mm2 side by side on the
    full model, plain to see from the front). Evened twice the stretch lies on more rows (19 mm2), then `ROUND` with 1.2 mm closes it but for 6 mm2. Raised without evening there is no room for it under the tendon
    of the quadriceps. The light models have no such rows: evened they let more through beside the kneecap, so they stay as they are.
  - Only the capsule is evened there, not the sheets on its edge: with them 11 mm2 of the wall came through the outer sheet, without them 3.
- `fit/turn.py both <region> <level> <part> ..`: the inner face of a wall takes the shares of the outer one, point for point (the two are the same net, 0.3 mm apart). Each point had worked out its shares by itself, and
  where they change fast along the wall the two faces came out up to half a share apart on the light models: in the bent knee the inner face stood out of the outer one, 4543 mm2 of it over all sides on the medium
  model and 3496 on the low one (1041 and 1349 afterwards: what one sees over the wall's edge), and at the kneecap's inner edge out of the sheet as well. On the full model the faces differ by 0.08 at most: nothing
  to gain, it is left out. Many other walls have the same (list by `both` in a trial, December 2026: the radiate ligaments of the ribs, the long ligaments of the spine, the wrist's capsule); look at them in their
  movements before anything is changed.
- `fit/sink.py <region> <part> <over>`: where PART runs under OVER (the tip of one band under the band that crosses it) less than 0.45 mm under OVER's outer face, its points go deeper. Otherwise its edge
  shows as a ringed mark on OVER as soon as the joint moves (the arcuate popliteal ligament under the oblique one). `DRY=1` only says what it would do.
- The leg's capsules and the sheets beside the kneecap were done in this order, from the shapes and shares of 11.9.3 (`BENT` stands for `knee_flexion@1 knee_flexion@0.85 knee_flexion@0.65 knee_flexion@0.45
  knee_lateral_rotation@1`). No step may run twice on the same shapes: each goes on from what it finds.
  1. `turn.py lend ..` as above, `lift.py lower_limb hip_capsule_r`, `sink.py lower_limb arcuate_popliteal_r oblique_popliteal_r`.
  2. `denser.py lower_limb knee_capsule_r low medium knee_flexion@1 knee_flexion@0.85`.
  3. `turn.py even lower_limb full -106,440,-6 9 15 lateral_patellar_retinaculum_r knee_capsule_r`, then twice `turn.py even lower_limb full -93,468,10 9 25 knee_capsule_r`, then
     `ROUND=-93,466,10,20 MOST=1.2 lift.py lower_limb knee_capsule_r full`.
  4. `turn.py both lower_limb medium knee_capsule_r`, the same for `low`, then `ROUND=-84,469,8,15 MOST=0.45 lift.py lower_limb knee_capsule_r medium`.
  5. `MOST=0.8 lift.py lower_limb medial_patellar_retinaculum_r,lateral_patellar_retinaculum_r full`.
  6. `denser.py lower_limb medial_patellar_retinaculum_r medium full BENT`, the same for `lateral_patellar_retinaculum_r`, then `denser.py lower_limb medial_patellar_retinaculum_r low full BENT` and
     `denser.py lower_limb lateral_patellar_retinaculum_r low medium BENT`; `MOST=0.45 lift.py lower_limb lateral_patellar_retinaculum_r medium low`.
  7. `denser.py lower_limb ischiofemoral_r low medium hip_flexion@1 hip_flexion@0.75 hip_medial_rotation@1`.
  8. The models, `tools/ligaments/tones.py`, `keep_shade.py` for each level, the attachment areas (`tools/landmark_levels`, `curves.py` last), the notes step (`tools/places/step.py`).
  Checks afterwards, each on the three levels: `check_poses.py` for the parts and for `sheets`, `check_levels.py`, `check_hold.py`, `check_inside.py`. And pictures of the app in the bent knee, all three levels: the
  shading of the added points and the inner face were found there.
- What is left there at the full bend, the largest patch in one view on the full, medium and low model: 22, 10 and 47 mm2 below the inner condyle, where the collateral ligament holds the wall, 4, 22 and 30 below the
  outer one, and 13, 39 and 29 mm2 of the shin bone's cartilage in the fold behind the knee.
- Vessels and nerves that lie on a raised ligament stand in it then. `tools/vessels/planes.py` of their build says which (`artery.` and `vein.medial_circumflex_femoral_r` at the hip): lay these, and only these, on top
  again with `tools/vessels/off_ligaments.py .. --again` and `relay.py`, then work out how they move (`tools/follow`: stations, `record.mjs`, `shares.py --only`). A step in `js/places.js` for both layers
  (`tools/places/step.py`), and the attachment areas of the raised ligaments painted again (`tools/landmark_levels`, `curves.py` last).

**After a change of a ligament's shape** its shares have to be worked out again: `put_shares.py` stops when a model's points are not the ones they were made for.
For a single part: `follow_region.py ... tag=_x redo=<part with its side>`, then `TAG=_x ONLY=<part> follow_collect.py <region>`: it takes the place of the part's old rows and leaves all others alone,
which matters where the working folder is older than the released file.
A new movement in `content/joints.json` needs none of this unless it bends a joint further, or another way, than the poses in `follow_region.py`.
What is left after that is real: where a joint closes fully, a capsule would fold outwards in life, which fixed shares cannot do (the back of the knee, the palm side of the wrist bent all the way).
The two lighter levels have few points at an end, so there `fit/check_hold.py` lists some ends that give way by 2 to 4 mm at the end of one movement. As of 10.2.x: none of 1,067 on the full
level; on medium the thyroepiglottic ligament on the epiglottis (raised larynx) and the plantar plate of the third toe on its metatarsal (toes bent up, 4 mm2); on low the ischiofemoral ligament
on the femur (hip bent), the discs of the jaw on the mandible (jaw to one side) and the disc of the sternoclavicular joint on the clavicle (shoulder drawn back), all three inside their capsules,
the anterior longitudinal and the nuchal ligament on the atlas (neck turned), the dorsal radiocarpal ligament on the scaphoid and the arcuate popliteal ligament on the tibia (knee fully bent; 4 mm2 each). A new item in that list on the full level is a fault.

## Checks (`fit/check_*.py`)

| script | finds |
| --- | --- |
| `check_pairs.py <joint> [level]` | ligaments that run into each other or into a bone (`MOST=<n>` lists more of them; run it over all joints of a region at once, too: a new part may cross one of another joint) |
| `check_through.py <region> <level> <joints>` | bone showing through a ligament, on the old models, before and after `tuck.py` |
| `check_muscles.py <region> <level> <joints>` | ligaments showing through a muscle, with the place |
| `check_nerves.py <region> <level> <joints>` | nerves hidden by a ligament more than before |
| `check_closed.py` | parts that are not closed or face inwards, in the written models |
| `check_order.py [region ...]` | pieces of one ligament that lie the other way round than in the source |
| `check_poses.py <region> <part>[,<part> ..] [level ..]` | what comes through a capsule (or through a ligament on one) in movement, pose by pose: the figures to compare before and after a change |
| `check_poses.py <region> sheets [level ..]` | all ligaments of the region through which the capsule under them comes in some pose |
| `check_inside.py <region> <level>` | undersides that come through the inner face of a capsule, seen with the bones hidden |
| `check_outline.py <region> [level] [checkout]` | thin spikes and notches in a ligament's visible outline, seen from 26 sides |
| `check_levels.py [region ...]` | a light version that does not lie where the full one lies, or lacks a piece of it (a band of the wrist once stood 90 cm away on the light level, closed and with its shares, so no other check saw it) |

## Good to know

- Two parts of the source have a piece too many, the lowest on each side: an intra-articular ligament at rib 10 and a costotransverse one at rib 11. Gray (1918) says the first is wanting in the joints of
  the first, tenth, eleventh and twelfth ribs, and the cards of both parts say the same; `TOO_LOW` in `apply.py` takes them out.
- The plantar calcaneonavicular (spring) ligament was a narrow strap below the head of the talus in the source, with a gap up to the deltoid ligament through which the cartilage showed. It is one sheet now
  (`to_deltoid()` in `fit/fit_foot.py`): below as the source has it, its inner border along the lower edge of the deltoid ligament's front part, with which it blends (the superomedial band). 282 mm2;
  measured in people 199 to 417, on average 280 (PMC11348484).
- Z-Anatomy's object "Lateral temporomandibular ligament.r" lies on the left; `tools/muscles/regions/skull_ligament.py` swaps the two.
- The source's interpubic disc lies about 10 mm too far forward, partly on the front of the pubic bones, and the two pubic ligaments sit on it. The joint surface is the
  long oval on the inner face of each bone, 30 to 35 by 10 to 12 mm, that runs down and back (Becker et al. 2010, J Anat 217:475). Its outline comes from the cartilage sheets
  of that surface (`pelvis_cartilage_wanted_<level>.glb` = `models/pelvis_joint_cartilages/cartilages_<level>.glb`).
- A refitted sheet gets no ink lines of its own (the outline draws its border); a solid keeps the folds that can be seen; cords and thin plates get none (`lines.py`).
- Landmark areas depend on the points of the models: after a change of shapes run `tools/soft_landmarks/build.py` for the layer again. A ligament holds a bone of its list
  when it comes within 3.1 mm of it (`HELD` there).
- The disc of the pubic symphysis is shaped on the cartilage sheets of its joint surfaces. When those change, `fit_symphysis.py` has to run again.
- The levels share no points, so a landmark area is worked out for each level.
- The cords between the transverse processes (intertransverse) end at L5: their cards name only vertebrae, so the source's tail down to the sacrum is left out.
