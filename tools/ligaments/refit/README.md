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

The folders are set in `fit/paths.py`. The source of the ligaments is the raw build (`raw.npz`); the bones and the old ligaments the checks compare with come from a
checkout of a release from before the refit: `git worktree add /tmp/live_wt 9866a35` (9.27.0). Joints of each file (a later joint wins where two hold the same part):

| region | joints |
| --- | --- |
| lower_limb | knee hip ankle foot toes |
| upper_limb | wrist shoulder sc elbow fingers |
| thorax | sternum ribs |
| vertebral_column | spine larynx (one build; the larynx becomes its own layer afterwards) |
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
   the radial collateral ligament of the wrist, three sheets joined along one line in the source, is a strap to the trapezium over a slip to the scaphoid (`radial`). The wrist's capsule, in the
   source a bag over the whole carpus down to the metacarpal bones that hides every ligament there, ends at the first carpal row and at the ulna's head, 3 mm past the joint surfaces (`ends`). Pieces of one ligament
   that cross each other keep the source's order (`check_order.py`). The rim of the shoulder socket has one even inner edge (`even_rim` in `fit_shoulder.py`), and the capsule of the sternoclavicular joint
   ends along a smooth line inside the trunk's bones, which are not there when the arm is shown alone (`even_end` in `fit_sc.py`). A free edge that runs towards the bone gets no flap down to it (`side=True`: the membranes between the front ribs).
5. **Levels** (`World.level` in `world.py`). The app shows one detail level for the whole view, so the order must hold inside each level: every outer face is reduced and then laid again
   on that level's own bones and deeper parts, evened out (`rough.py`, `polish.py`, `unfold.py`), the best of several tries is kept, then it gets its thickness back.
6. **Muscles on** (`tuck.py`). Where a small patch of a ligament would show through a tendon that lies on it, the ligament and everything under it is pressed a little nearer to the bone,
   in proportion. Never more than 1.5 mm (2.2 on the light level), never into the bone or a deeper part. The spine and ribs need none: there the ligaments show in the midline,
   between the muscles of both sides.
7. **Tiny spots** (`specks.py`). Where a hair of a bone or of a deeper ligament still shows inside the surface of another one, the upper face is raised there, at most 0.5 mm.
   The external intercostal membranes are raised over the internal intercostal muscles behind them in the same way (`COVER`, at most 1.6 mm).
8. **Undersides** (`under.py`, called by `tuck_apply.py`). A ligament that lies on a capsule has its underside inside the capsule's 0.3 mm, never beyond its inner face, where it would
   show with the bones hidden.
9. **Long thin bands** (`SPLIT` in `tuck_apply.py`): the supraspinous and the deep transverse metatarsal ligament get more points beside the bones they hold. Their shape stays,
   but the attachment marks need triangles there that are not longer than the mark.

## Checks (`fit/check_*.py`)

| script | finds |
| --- | --- |
| `check_pairs.py <joint> [level]` | ligaments that run into each other or into a bone |
| `check_through.py <region> <level> <joints>` | bone showing through a ligament, on the old models, before and after `tuck.py` |
| `check_muscles.py <region> <level> <joints>` | ligaments showing through a muscle, with the place |
| `check_nerves.py <region> <level> <joints>` | nerves hidden by a ligament more than before |
| `check_closed.py` | parts that are not closed or face inwards, in the written models |
| `check_order.py [region ...]` | pieces of one ligament that lie the other way round than in the source |
| `check_inside.py <region> <level>` | undersides that come through the inner face of a capsule, seen with the bones hidden |
| `check_outline.py <region> [level] [checkout]` | thin spikes and notches in a ligament's visible outline, seen from 26 sides |

## Good to know

- Z-Anatomy's object "Lateral temporomandibular ligament.r" lies on the left; `tools/muscles/regions/skull_ligament.py` swaps the two.
- The source's interpubic disc lies about 10 mm too far forward, partly on the front of the pubic bones, and the two pubic ligaments sit on it. The joint surface is the
  long oval on the inner face of each bone, 30 to 35 by 10 to 12 mm, that runs down and back (Becker et al. 2010, J Anat 217:475). Its outline comes from the cartilage sheets
  of that surface (`pelvis_cartilage_wanted_<level>.glb` = `models/pelvis_joint_cartilages/cartilages_<level>.glb`).
- A refitted sheet gets no ink lines of its own (the outline draws its border); a solid keeps the folds that can be seen; cords and thin plates get none (`lines.py`).
- Landmark areas depend on the points of the models: after a change of shapes run `tools/soft_landmarks/build.py` for the layer again. A ligament holds a bone of its list
  when it comes within 3.1 mm of it (`HELD` there).
- The disc of the pubic symphysis is shaped on the cartilage sheets of its joint surfaces. When those change, `fit_symphysis.py` has to run again.
- The levels share no points, so a landmark area is worked out for each level.
