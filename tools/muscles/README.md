# Right lower-limb muscle models

Builds `models/lower_limb_muscles/muscles_{low,medium,full}.glb` and `manifest.json` (53 parts, geometry only)
in the same coordinates and vertex layout as the leg bones (`models/lower_limb/lower_limb_*.glb`).

Source: Z-Anatomy `Startup.blend` (CC BY-SA 4.0), collection `4: Muscular system`, objects ending in `.r`.
Default path `/tmp/za/Z-Anatomy/Startup.blend`. App coordinates = (bx, bz, -by) of Blender world coordinates
(metres, +Y up, +Z anterior, anatomical right = -X).

## Needs
- Python with `bpy` (Blender as a module, tested 5.3.1), `numpy`, `scipy`, `trimesh`, `embreex` (default `/tmp/bvenv/bin/python`, override with `PY=`)
- Node with `@gltf-transform/core` (found from the repo, else from `GT_MODULES`, default `/tmp/gt/`)

## Run
    tools/muscles/run_all.sh [BLEND] [WORKDIR] [PREVIEW_DIR]
    # FORCE_EXTRACT=1 re-reads the .blend (about 1 min; otherwise WORKDIR/raw.npz is reused), NO_PREVIEW=1 skips the pictures

or step by step (WORKDIR defaults to `/tmp/muscles_build`, intermediates only):

    /tmp/bvenv/bin/python -I tools/muscles/extract.py [BLEND] [WORKDIR]   # 1 .blend -> raw.npz (world coords, triangulated, modifiers applied)
    /tmp/bvenv/bin/python -I tools/muscles/decimate.py [WORKDIR]          # 2 three levels (Blender Decimate, collapse)
    /tmp/bvenv/bin/python -I tools/muscles/bake.py [WORKDIR]              # 3 normals, shape normals, AO
    node tools/muscles/write_glb.mjs [WORKDIR]                            # 4 GLBs + manifest.json
    /tmp/bvenv/bin/python -I tools/muscles/check.py                       # 5 checks (exit 1 on failure)
    /tmp/bvenv/bin/python -I tools/muscles/preview.py [PREVIEW_DIR]       # 6 pictures (Cycles, CPU)

## Files
- `parts.py`: part id <- Blender object name(s); the list order is the node order in every file.
- `decimate.py`: budgets (`BUDGET`, `MIN`). A level's triangles are shared between parts by surface area^0.6,
  never fewer than `MIN` (x1.35 per extra separate body) and never more than the source has.
- `bake.py`: `NORMAL` smooth; `_SNORMAL` Gaussian average over 10 mm on the same part; `_AUX` = (fine AO against
  all muscles + the bones of the same level, 1, 1, fine AO of the part alone), reach 10 mm, 64 rays;
  `COLOR_0` vec4 uint16 normalized grey = 0.2 + 0.8 x AO of the part alone (reach 40 mm).
- `beside.py`: two muscles that ran through each other at rest lie beside each other (on the finished models, any region).
- `ends.py`: frayed ends of tendons and stepped rims are even (on the finished models; then `tools/tendons/even.py`).
- `apart.py`: 38 pairs of neighbours in leg and arm that stood in one another lie side by side (on the finished models, after
  `tools/sheets`; its state is kept in `APART.json`). See "Neighbours side by side" below.
- `piriformis.py`: the piriformis lies in front of the sacrospinous ligament and leaves the pelvis over its upper border (on the
  finished models, after `apart.py`; then the curved borders of its painted ends, `tools/landmark_levels/curves.py`).
- `fibular_tendons.py`: both fibularis tendons at the ankle: behind the malleolus instead of in it, over the calcaneofibular ligament, the
  short one above and the long one below the fibular trochlea (on the finished models, before `apart.py`; what comes after it stands in
  the file: the two straps over the tendons, the nerves and vessels beside them).
- `torn.py`: two ends that were torn deep (extensor carpi radialis longus, superior gemellus) end in an even band of their own
  triangles (on the finished models, before `tools/tendons/even.py`).
- `write_glb.mjs`: one node per part (name and `extras.part_id` = part id), no transforms, material `muscle`,
  `VertexLayout.SEPARATE`, no compression.

## Neighbours side by side (`apart.py`)
The source's muscles were shaped one by one; 38 pairs of neighbours in leg and arm stood 1.5 to 8.6 mm in one another. After any
rebuild of leg or arm muscles, on the finished models (needs numpy, scipy, trimesh, embreex; six minutes on four cores):

    tools/sheets (its README has the order)                          # the straps and aponeuroses, laid on the muscles
    python tools/muscles/apart.py                                    # what stood in one another lies side by side, full and medium level
    python -I tools/tendons/even.py upper_limb_muscles lower_limb_muscles    # the borders between flesh and tendon
    python tools/muscles/apart.py --check                            # no pair deeper than when it was laid apart; then every other
                                                                     # --check in this folder, in tools/tendons and in tools/trunk_muscles
Then look at what goes by these muscles: the lines of nerves and vessels between them (`tools/nerves`, `tools/vessels`, `tools/follow`),
`tools/motions/lifts.py --check` and `stand_ins.py --check`, `tools/motions/peaks.py` for the worked-out shapes at the shoulder, and the
cut views of the limbs. A run on models that were done already changes nothing.
