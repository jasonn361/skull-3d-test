# Movable joints (content/joints.json)

`python3 tools/joints/build.py` (numpy, scipy, trimesh) writes `content/joints.json`: every joint of the skeleton with
its kind, bones, centre, axes and movements. `js/muscle_motion.js` plays it; `js/joint_motion.js` puts a
"Movements" block on the joints' cards. `ranges.py` holds the normal ranges with their sources.

`places.json` holds the landmarks that centres and axes are measured from, as they were when the movements were made, so that
painting a landmark again moves no joint. After a bone itself has changed: `build.py --places` (its docstring).

## Format

- `joints[id]`: `card` / `cards` (landmark cards that show it), `kind` (+ `kind_name` vi/en), `mobility`
  (`free`, `slight`, `fixed`), `bones`, `pivot`, `axis` (its main, side-to-side axis), `along` (towards the moving
  side), `band`, `order` (smaller = further out; played first), `moving` (every part past the joint, all regions:
  only those in the view move), `motions` (ids). A joint that glides only a little or is fixed has no `motions`.
- `motions[id]`: `joint`, `axis`, `from` -> `to` in degrees (rest length -> fully shortened; what is PLAYED, not the
  range), `kind`, `name` vi/en, `opposite`, `frame`, and where needed `pivot` (its own), `slide` (a shift; from/to
  are shares of it), `with` (what always goes along with it: a held position, or a movement of kind `follow`, which has no
  button of its own: the kneecap gliding on the femur as the knee bends, `kneecap.py`), `range` (`values` by source;
  `agreed` only where two sources agree: only that may be shown as a number).
- `sets[id]`: `motions` played together (a whole part of the spine, all the toes), with a name and, for the spine's
  parts, the range.

## Ids

Right side and midline: `<joint without _r>_<movement>`; a left joint: `..._l`. Examples: `hip_flexion`,
`knee_lateral_rotation`, `subtalar_inversion`, `mtp_2_flexion`, `pip_3_extension`, `glenohumeral_abduction`,
`acromioclavicular_upward_rotation`, `sternoclavicular_elevation`, `elbow_flexion`, `radioulnar_pronation`,
`radiocarpal_flexion`, `cmc_1_abduction`, `mcp_3_abduction_ulnar`, `pip_hand_2_flexion`,
`intervertebral_l4_l5_flexion`, `atlanto_axial_rotation_right`, `costovertebral_5_elevation` (`..._l` left),
`temporomandibular_depression`. List them: `node -e "console.log(Object.keys(require('./content/joints.json').motions).join('\n'))"`.

## For a muscle's action

A muscle lists motion ids (or a set's motions); all of them play together. Do not copy joints or motions into
another file: read them from here. Missing a movement? Add it in `build.py` (one `move`/`pair` line), rebuild.

## Rules kept

- A movement's sign is tested when built: a point past the joint must go the way the name says.
- The spine: a segment plays its share (White and Panjabi's segment values) of its part's sourced range.
- Bones that meet in a joint neither drift apart nor run into each other while it moves: the kneecap (`kneecap.py`, last
  line `KNEECAP: PASS`), the head of the radius (its axis goes through the middle of the head's round rim).
- After a change here the muscle layers' copies are brought up to date by `tools/motions/patella.py`, then `groups.py`.
- Check: `node tests/ipad/run.mjs --site . --only joints`.
