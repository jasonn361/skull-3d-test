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
- `write_glb.mjs`: one node per part (name and `extras.part_id` = part id), no transforms, material `muscle`,
  `VertexLayout.SEPARATE`, no compression.
