# The muscles of the ear

Five muscles of the head's muscle layer (`head_muscles`), both sides, as the VTT book groups them:

- superior, anterior and posterior auricular muscle (p. 30, "Các cơ tai"), group `hn_auricular`
- tensor tympani and stapedius (p. 147, 6.2.2.2.4 "Các cơ của chuỗi xương con"), group `hn_ossicular` under Tai giữa

Files: `shape.py` (the shapes, worked out on the app's own bones; `ends.json`: where each muscle starts and ends), `words.py` (all that
the cards say, with the sources), `content.py` (cards, facts, tips, names, places in the Parts tree), `plays.py` (the Plays).

Sources of the shapes: dissections for the three auricular muscles (named in `shape.py`); the colour slices of the OpenEar library,
specimen ZETA (Sieber et al. 2019, doi:10.5281/zenodo.1473724, CC BY 4.0) for the two in the middle ear, laid in the app's frame
with the ear bones (tools/ear_bones/place.py). When the ear bones move, `shape.py` and `plays.py` have to run again.

Order of a rebuild (a tool that writes a whole layer from nothing does not know these muscles, so theirs come after it):

1. `shape.py`: three levels of `models/head_muscles`. Then `tools/outward/turn.py --check`.
2. `content.py`, after `tools/head_neck/build_content.py` and `tools/head_neck/tips.py`.
3. `tools/relations/muscles.py`, then `WORK=/tmp/none tools/soft_landmarks/build.py head_muscles --only ID ...` with the ten part ids.
4. `tools/tendons/apply.py head_muscles --only auricularis_superior,auricularis_posterior,tensor_tympani,stapedius`: their pale tendons.
5. `tools/latin_names/match.py` and `build.py`.
6. `tools/relations`: `painted.py`, `muscles.py`, `names.py`, `across.mjs`, `check.mjs`. Then `tools/soft_questions/build.py --keep head_muscles`.
7. `plays.py`, after `tools/head_neck/build_motions.py`; then `tools/motions/attached.py`. `plays.py --check` must say PASS.
8. `tools/muscle_colours/apply.py`, `tools/tendons/even.py`, last `tools/layer_check.py`.

Things to know:

- `close` in the manifest: parts of a few millimetres. The camera comes near one that is picked (js/viewer.js `poseOf`), and while it
  plays all that lies before it turns to glass (js/play_view.js `inBone`), for the app's temporal bone has no carved middle ear.
- The Plays are drawn larger than life (`FACTOR`), and their labels say so. In life the ear bones move by a tenth of a millimetre and less.
- The three auricular muscles have no Play: in man they do nothing (VTT, p. 30). Their cards say so.
- The shapes of `content/drape/tensor_tympani.json` and `stapedius.json` are written in micrometres from a point in the ear (`unit`, `at`).
- Not drawn: the eardrum and the ligaments of the middle ear.
