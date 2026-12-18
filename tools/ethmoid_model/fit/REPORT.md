# Ethmoid fit report (Ualde "Ethmoid bone / Hueso Etmoides", CC BY 4.0 → app skull)

Output: `ethmoid_fitted.npz` — `V` (51,806 × 3, metres, app coordinates), `F` (104,193 triangles, identical order/count to `ualde.npz`, no remeshing).
Nothing in the repo was touched; nothing committed.

## 1. What the fit is

**Step A – affine placement (no shear, no mirroring).** Raw model axes → app: x→x (centred: the model's mirror plane is at raw x = −0.190, tilt < 0.06°), raw z→+Y, raw −y→+Z, plus a 4° nose-down pitch, then scale.

| | mm per model unit |
|---|---|
| left–right (X) | **8.70** |
| vertical (Y) | **8.70** |
| antero-posterior (Z) | **10.80** |

So it is a similarity in the coronal plane plus a **24 % antero-posterior stretch** (ratio 1.24; the first plain ICP had 14.3 / 11.4 / 9.0, ratio 1.59). This is more than "mild" and is a judgment call:
- A pure similarity cannot satisfy the skull. Vertical and transverse distances (cribriform level → vomer edge ≈ 16 mm; frontal "columns" 26–27 mm apart; ethmoidal notch 9–10 mm wide) all ask for ≈ 8.7 mm/unit, while AP distances (sphenoid body → posterior lacrimal edge 21.8 mm; sphenoidal crest → frontal nasal spine ≈ 34 mm) ask for 10.5–12.5 mm/unit.
- The Ualde model is itself AP-short compared with a real ethmoid (its orbital plate is ~1.1 : 1 length : height; real bone is nearer 2 : 1), so the stretch moves it toward real proportions, not away.
- A least-squares test of a pure similarity against the same skull targets gave scale ≈ 10.1–10.4 mm/unit with residuals only slightly worse (wall RMS 3.2 vs 3.0 mm), but that solution makes the bone ~3 mm too wide at the frontal and ~4 mm too tall for the vomer/inferior concha. I rejected it; it is the alternative if strict isotropy matters more than internal contacts.

4×4 matrix raw → app (metres), also in `T_affine_raw_to_app.npy`:
```
[ 0.008700  0.000000  0.000000  0.001652]
[ 0.000000  0.000607  0.008679  1.582413]
[ 0.000000 -0.010774  0.000753  0.048116]
[ 0         0         0         1       ]
```

**Step B – smooth non-rigid correction** (3-D RBF, linear/biharmonic kernel, mirrored control points so the field is symmetric), driven by skull-derived targets: orbital plate → plane between the frontal edge and the maxilla/palatine edge; labyrinth roof → frontal underside; posterior face → sphenoid body (capped at 3 mm); perpendicular-plate edges → vomer upper border and sphenoidal crest (capped at 3 mm); conchae/cribriform anchored at zero.
**Step C – de-penetration**: iterative local pushes out of every neighbour (Gaussian falloff 1–2 mm), checked with winding numbers on vertices and on 300k surface samples.

Displacement of B + C relative to the affine placement:

| | mm |
|---|---|
| mean | 1.22 |
| median | 0.83 |
| 95th percentile | 4.04 |
| 99th percentile | 4.95 |
| **max** | **6.11** (posterior-inferior corner of the right orbital plate, x −14.5, y 1584.6, z 41.4) |
| vertices moved > 3 mm | 11.1 % |

This exceeds the "few mm" asked for. Nearly all of it is in the orbital plates (mean 3.6 mm, max 5.5–6.1): the skull's medial orbital wall leans ~17° (27 mm apart at the frontal, 34–35 mm at the maxilla) and its opening is 11 mm tall at the back / 17 mm at the front, while the model's plate is vertical and 18 mm / 13.5 mm. Conchae moved 0.3 mm mean (max 3.0), crista galli 0.07 (max 0.9), cribriform 0.8 (max 3.2), perpendicular plate 0.8 (max 3.5), uncinate 1.7–1.8 (max 3.5), bulla 1.3–1.4 (max 3.6).

**Symmetry.** Skull checked: paired bones and frontal/sphenoid/vomer mirror about x = 0 to sampling noise (0.075 mm mean; max 0.3–0.6 mm). Fitted ethmoid vs its own mirror image: mean 0.15 mm, p95 0.45 mm, max 1.84 mm — the residual is the source model's own asymmetry (largest at the uncinate tabs).

## 2. Penetration and contact (final mesh)

Inside tests use generalized winding numbers (robust to the non-watertight frontal/sphenoid). "Surface samples" = 400k random points on the ethmoid surface, so triangle interiors are covered, not only vertices. Last column is the reverse test (neighbour surface points lying inside the ethmoid; the ethmoid is not watertight, so treat as approximate).

| neighbour | min dist mm | ethmoid verts inside | max depth, verts mm | max depth, surface mm | area inside mm² | ethmoid area within 0.3 / 1.0 mm (mm²) | neighbour pts inside ethmoid |
|---|---|---|---|---|---|---|---|
| frontal | 0.02 | 0 | 0 | 0.11 | 0.21 | 235 / 653 | 0 of 2000 |
| sphenoid | 0.01 | 8 | 0.11 | 0.09 | 0.13 | 23 / 158 | 0.1 %, 0.09 mm |
| maxilla L | 0.03 | 0 | 0 | 0.06 | 0.02 | 13 / 62 | 0.1 %, 0.14 mm |
| maxilla R | 0.06 | 0 | 0 | 0 | 0 | 11 / 61 | 0 |
| lacrimal L | 0.04 | 0 | 0 | 0.25 | 0.02 | 8 / 92 | 0 |
| lacrimal R | 0.05 | 0 | 0 | 0 | 0 | 7 / 94 | 0 |
| palatine L | 0.04 | 0 | 0 | 0 | 0 | 1 / 27 | 0 |
| palatine R | 0.05 | 0 | 0 | 0 | 0 | 3 / 30 | 0.2 %, 0.08 mm |
| vomer | 0.05 | 0 | 0 | 0 | 0 | 4 / 40 | 0 |
| nasal L / R | 7.0 / 7.0 | 0 | – | – | – | 0 | – |
| inferior concha L / R | 5.3 / 4.7 | 0 | – | – | – | 0 | – |
| zygomatic L / R | > 20 | 0 | – | – | – | 0 | – |

Worst remaining interpenetration anywhere: **0.25 mm** (one spot, left lacrimal posterior edge).

Contacts and gaps at the expected articulations:

| contact | result |
|---|---|
| Orbital plate ↔ frontal / maxilla / lacrimal / palatine / sphenoid (min distance) | L: 0.21 / 0.04 / 0.61 / 0.39 / 0.05 mm; R: 0.19 / 0.08 / 0.14 / 0.10 / 0.08 mm |
| Left orbital opening seen from the orbit (329 mm²) | median offset from the rim plane −0.02 mm; nowhere proud by > 0.5 mm (max +0.21 mm); **42 mm² (13 %) recessed > 1 mm, 12.7 mm² > 2.5 mm** — see `orbit_flush_map.png` |
| Labyrinth roof ↔ frontal underside (fovea) | median 0.26 mm; 76 % of roof within 0.5 mm, 85 % within 1 mm, p90 2.05 mm |
| Cribriform plate in ethmoidal notch | plate at y ≈ 1594.0, half-width 5.0 mm (notch half-width 4.5–5); touches frontal (0.04 mm) |
| Crista galli | apex (0, 1604.0, 62.4); cranial floor beside the notch ≈ 1608.5, so the crest stands 10 mm above the cribriform plate but stays ~4.5 mm **below** the fossa floor (deep olfactory fossa in this skull; the old block's crest was at 1605.3 too). Highest non-crista point 1598.4 — nothing else enters the cranial cavity |
| Perpendicular plate ↔ vomer | touching (0.07 mm) continuously from z 42.5 to 63.0, no penetration |
| Perpendicular plate ↔ sphenoidal crest | touching (0.06 mm) over y 1589.6–1594.6 only |
| Perpendicular plate anterior tip | (−0.1, 1593.1, 75.2): **3.2 mm short of the frontal nasal spine, 7.0 mm from the nasal bones** |
| Labyrinth posterior face ↔ sphenoid body | median 1.8 mm, **only 36 % within 1 mm, p90 7.4 mm, max 9.3 mm** |
| Superior concha ↔ sphenoid | 0.43 / 0.45 mm (L/R) |
| Middle concha | lowest edge y = 1575.8 both sides; 7.1 mm above the inferior concha (its top is y 1574.6, further anterior); 2.2 mm from the vomer, 6.3–7.2 mm from the maxilla; no intersection |
| Uncinate process ↔ inferior concha | **gap 5.3 mm (L), 4.7 mm (R)** |
| Bulla ↔ maxilla | 1.5 / 2.2 mm |

## 3. Regions (`regions.json`, triangle indices into `F`; `_r` = −X = anatomical right)

| region | triangles | area mm² | centroid (x, y, z) mm |
|---|---|---|---|
| middle_nasal_concha_l | 5174 | 567.4 | 4.5, 1583.0, 52.6 |
| middle_nasal_concha_r | 4378 | 553.9 | −4.4, 1582.7, 52.3 |
| superior_nasal_concha_l | 1545 | 164.5 | 3.1, 1588.2, 46.1 |
| superior_nasal_concha_r | 1377 | 157.5 | −3.1, 1588.3, 46.2 |
| uncinate_process_l | 483 | 71.9 | 8.7, 1578.7, 56.2 |
| uncinate_process_r | 571 | 71.3 | −9.0, 1577.9, 55.4 |
| ethmoidal_bulla_l | 1141 | 103.8 | 8.6, 1581.9, 47.0 |
| ethmoidal_bulla_r | 1064 | 100.8 | −8.8, 1582.3, 46.9 |
| orbital_plate_l | 5112 | 394.0 | 14.8, 1586.8, 48.1 |
| orbital_plate_r | 5184 | 389.6 | −14.8, 1586.9, 48.4 |
| ethmoidal_labyrinth_l | 32845 | 2607.7 | 8.7, 1588.4, 52.1 |
| ethmoidal_labyrinth_r | 30830 | 2578.6 | −8.9, 1588.4, 52.0 |
| cribriform_plate | 34486 | 1274.6 | 0.3, 1594.2, 53.7 |
| crista_galli | 2649 | 278.8 | −0.1, 1596.5, 63.0 |
| perpendicular_plate | 3383 | 957.9 | −0.1, 1584.3, 54.0 |

`ethmoidal_labyrinth_*` = everything on that side except perpendicular plate, crista galli and cribriform plate, so it **contains** the conchae, uncinate, bulla and orbital plate of that side. The other sets do not overlap each other.

Mirror check (right set mirrored onto left; ~0.15 mm of this is sampling noise):

| pair | triangles L / R | area L / R mm² | chamfer mean / p95 mm | centroid mismatch mm |
|---|---|---|---|---|
| middle_nasal_concha | 5174 / 4378 | 567.4 / 553.9 | 0.18 / 0.33 | 0.06 |
| superior_nasal_concha | 1545 / 1377 | 164.5 / 157.5 | 0.12 / 0.22 | 0.21 |
| uncinate_process | 483 / 571 | 71.9 / 71.3 | 0.52 / 1.37 | 0.73 |
| ethmoidal_bulla | 1141 / 1064 | 103.8 / 100.8 | 0.27 / 0.95 | 0.27 |
| orbital_plate | 5112 / 5184 | 394.0 / 389.6 | 0.17 / 0.35 | 0.22 |
| ethmoidal_labyrinth | 32845 / 30830 | 2607.7 / 2578.6 | 0.35 / 0.70 | 0.08 |

Triangle counts differ because the source triangulation is not mirrored; areas agree within 1–4 %.

How the sets were made: rules in the model's own symmetric frame (`seg.py`) — position relative to the two air slots visible in every coronal section (superior meatus and middle meatus), surface normal for the orbital plate, then a majority filter over face adjacency. One render per region: `region_<name>.png`.

## 4. What is uncertain or still wrong — read this before using it

1. **Uncinate process and ethmoidal bulla are my best geometric guess, not clearly modelled structures.** The model has a small tab hanging below the labyrinth (z ≈ 53–57, y ≈ 1574–1578) and an oblique inferomedial border running up and forward from it; I labelled tab + border "uncinate". "Bulla" is the medial-inferior face of the lateral mass behind it, facing the middle meatus (it does contain a cell). There is **no separately sculpted bulla bulge and no real hiatus semilunaris** between the two. Position is anatomically right (uncinate antero-inferior, bulla behind/above it), boundaries are arbitrary. The left tab is shorter and more ragged than the right in the source mesh.
2. **Uncinate does not reach the inferior concha** (gap ≈ 5 mm). I did not stretch it: closing the gap needs a ~5 mm local pull on a thin process, and I am not certain which bump of the app's inferior concha is meant as its ethmoidal process (the candidate is at x ≈ ±8, y ≈ 1572.5, z ≈ 61).
3. **Superior concha is a judgment call.** In the model the groove I take as the superior meatus runs almost the full length of the medial surface (real bone: posterior half only). I labelled the lamella above the groove as superior concha only for the posterior part (behind z ≈ 54.6 mm); the anterior part of that lamella is included in the middle concha (as its anterior attachment to the cribriform edge). The cut is a straight vertical line and looks artificial in `region_superior_nasal_concha_*.png`; the upper border is ragged because the triangles there are large.
4. **Posterior face does not meet the sphenoid body below y ≈ 1590.** The app's sphenoid front face slopes backward going down (~22°); the model's back face is vertical. Contact is good at the top (and along the orbital plate's posterior edge), but lower down a gap opens to 7–9 mm. The old block had the same gap at mid-height (≈ 5 mm at y 1588). Seen from the orbit a small opening remains at the posterior-inferior corner between ethmoid, palatine orbital process and sphenoid (visible in `fit_orbit.png`, "from above-lateral").
5. **Orbital plate is flush but not featureless**: 13 % of the opening is recessed > 1 mm. That is (a) the model's own open half-cells along its lower border (real bone: closed by the maxilla), 2–3 mm deep pits just above the maxilla at z 46–56; (b) a 1–1.5 mm wide groove behind the lacrimal's posterior edge (z 61–63); (c) ~1 mm at the sphenoid edge. I only measured the left side and only for a straight lateral view; oblique views were checked by eye.
6. **Perpendicular plate tip stops 3.2 mm short of the frontal nasal spine** and 7 mm from the nasal bones. It meets the sphenoidal crest only over the upper 5 mm; below that the vomer takes over, with a small triangular gap between plate, crest and vomer around y 1582–1589, z 40–43.
7. **Crista galli does not rise above the anterior cranial fossa floor** in this skull (apex 1604.0 vs floor 1608.5). It does project into the fossa through the notch in the midline, as required, but an oblique view from above shows it sitting in a trench. Raising it would mean stretching the crest ~5 mm; I left it.
8. **Cribriform plate sits ~2.5 mm below the labyrinth roof** (as in the model) and its lateral 0.5 mm tucks under the frontal's notch edge. Cribriform foramina survive unchanged.
9. **Proportions**: the 24 % AP stretch and the up-to-6 mm warp of the orbital plates (see §1). The orbital plates now lean ~17° and their posterior height is compressed by ~5 mm; cells directly behind them are deformed accordingly.
10. **Source-model caveats that the fit cannot fix**: the labyrinth is sculpted as a thick solid with a few cavities rather than thin-walled air cells; three posterior cells are open backwards; the mesh has 2,373 tiny loose fragments (mostly inside the cribriform foramina) and is not watertight; handedness of the source cannot be verified because it is near-perfectly symmetric.
11. **Not checked**: appearance inside the three.js app itself (normals, shading, the existing landmark painting), and the right orbit flush map (the fit is symmetric, so it should match the left).

## 5. Files

Deliverables
- `ethmoid_fitted.npz`, `regions.json`, `REPORT.md`
- `T_affine_raw_to_app.npy`, `metrics.json`, `regions_table.md`

Check pictures
- `fit_coronal.png` (12 coronal slices z 38–72), `fit_sagittal.png` (x = −8, 0, +8, 2, 5, 11, 13, 15), `fit_axial.png` (8 levels y 1572–1598) — new ethmoid in red with all neighbours
- `fit_views.png` — 9 shaded views in place (anterior cut, posterior cut, orbit, medial nasal wall, cranial fossa, inferior, midsagittal, two obliques)
- `fit_orbit.png` — left medial orbital wall from 5 directions + the empty opening; `orbit_flush_map.png`
- `region_<name>.png` ×15, `seg_check.png` (all labels at once, model frame)
- Source-model and skull analysis: `raw_views.png`, `raw_cuts.png`, `raw_cor.png`, `raw_sag.png`, `raw_ax.png`, `raw_env.png`, `seg_cor.png`, `seg_ax.png`, `seg_medial.png`, `seg_other.png`, `sk_cor.png`, `sk_sag.png`, `sk_ax.png`, `skull_hole.png`, `wall.png`

Scripts, in run order: `raw1.py` (centre/orient → `pre.npz`), `wall.py`, `rims.py` (orbital opening), `warp2.py` (affine + RBF; uses `aff.py`, `ctrl.py`, `tools.py`), `depen.py` ×3 then `depen2.py` (de-penetration), `seg.py`, `final_regions.py`, `metrics.py`, `check.py`, `views6.py`. Intermediate meshes and early pictures are in `intermediate/`.
