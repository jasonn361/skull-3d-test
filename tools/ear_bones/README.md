# The ear bones (malleus, incus, stapes)

Member region `ear_bones`: comes with the skull's bones (js/mix.js `membersOf`), no picker entry and no switch of its own.
Parts panel: Tai > Tai giữa > Chuỗi xương con, as VTT teaches them (6.2.2.2.3, book pages 144 to 147).

Source: OpenEar library, specimen ZETA, right ear (Sieber et al. 2019, doi:10.5281/zenodo.1473724, CC BY 4.0), the
surfaces `03_Malleus`, `04_Incus`, `05_Stapes`. Real sizes kept: 8.6, 6.0 and 4.1 mm. The left side is a mirror.

Order of a rebuild:

1. `fit.py FOLDER` (the PLY files): turns and moves the ear as one rigid piece to its place in the skull's temporal bone. Writes
   `data/ossicles.npz`. The place (TURN, MOVE) comes from `place.py FOLDER SCAN`: it lays the specimen's inner ear on that of a second
   real skull, which is bent onto the app's bones (`tools/skull_ct/ct.py`; 0.25 mm between the two inner ears, median). Until
   2026-12-23 the ear stood 4 to 5 mm too far in, low and forward; `fit.before()` leads back there (js/places.js moves saved notes).
2. `build_models.py`: three levels, both sides, `models/ear_bones/`.  Then `node tools/ethmoid_model/make_mo.mjs models/ear_bones/ossicles` (packed twins, .mo.glb).
3. `build_content.py`: cards, facts, tips, questions, registry, from `data.py`. (First time: before 4 and again after it.)
4. `landmarks.py [FOLDER]`: paints 14 landmarks and 3 joints on both sides; with a folder it draws a check picture.
5. `build_content.py` again, then `tools/latin_names/match.py` and `build.py`, `tools/relations/painted.py`, `names.py`,
   `across.mjs`, `check.mjs`.

Manifest `close`: the share of the free area an ear bone takes when it is picked (js/viewer.js `poseOf`).
Limits: the skull's temporal bone has no carved middle ear, so the bones sit inside solid bone; the eardrum and the
ligaments of the middle ear are not drawn (its two muscles are among the head's muscles: tools/ear_muscles). The thin tip of the malleus's anterior process is not in the scan: its base is marked.
