# Detailed ethmoid (tools/ethmoid_model)

Source: "Ethmoid bone / Hueso Etmoides" by Ualde (Sketchfab c18973733e0640ffb66a567659345a8e), CC BY 4.0.
Credit is in models/manifest.json (licence) and credits.html.

Run order (from the repo root):
1. `fit/` (Fable fit, already run): data/ualde_raw.npz -> data/ethmoid_fitted.npz (affine + RBF warp into the skull). See fit/REPORT.md.
2. `python3 -I tools/ethmoid_model/contacts.py`: moves each uncinate process down to the inferior concha (0.1 mm gap) -> data/ethmoid_final.npz.
3. `python3 -I tools/ethmoid_model/make_levels.py`: full = final mesh, medium ~24k and low ~7k triangles (fast-simplification).
4. `python3 -I tools/ethmoid_model/bake_write.py /tmp/eb`: normals, _SNORMAL, _AUX (AO, cavity, contact distance; also redoes _AUX.z on neighbours), COLOR_0; writes models/skull_{low,medium,full}.glb.
5. `node tools/ethmoid_model/make_mo.mjs`: meshopt twins (.mo.glb), triangle order kept.
6. `python3 -I tools/ethmoid_model/manifest.py`
7. `python3 -I tools/ethmoid_model/landmarks.py`: repaints the ethmoid marks + joints; adds middle/superior concha, uncinate process, ethmoidal bulla (content in content_ethmoid.py).
8. Then the usual skull chain: skull_extras/build.py, audit_gaps/skull.py, teeth_occlusion/build.py, skull_questions/build.py, baked_lines/bake.py (has a SCANNED override for this part).

Known limits: perpendicular plate ~7 mm from the nasal bones (as the old block), posterior face 7-9 mm from the sphenoid low down,
crista galli tip ~4.5 mm low, uncinate/bulla regions are painted from position (the scan has no sculpted bulla bulge).
