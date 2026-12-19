# Stage 2 pilot: the app's own clean models (femur, hip bone, rectus femoris)

Brief 15 (PC handoff), run in the cloud on 2026-12-17 while the PC was offline. Nothing live changed.
Tools: Blender 5.3.1 (pip `bpy`) to read Z-Anatomy's FBX from github.com/LluisV/Z-Anatomy, PyMeshLab, trimesh.
Scripts: `tools/own_models/` in the repo (build, route3, tune, route5, route5rf, gates, makeglb, shot.mjs, panel).

## What the source really is
- The app's detailed femur and hip bone are exactly Z-Anatomy's meshes (every vertex matches, 0.00 mm).
- After merging duplicate vertices both are closed, with 0 non-manifold edges; femur Euler 2 (a sphere), hip bone 0 (the obturator foramen). The brief's "Euler 10 / 180, mostly open" was about unmerged Blender objects, not the shape.
- Today's medium and low levels are also closed and very close to the source (femur low: p95 0.25 mm). The "holes" complaint does not show up on these two bones today. Their only gate failure is thin triangles (4-7%, mark < 1%).
- Rectus femoris (muscle, from MuscularSystem100.fbx) is closed, Euler -2, with 24% thin triangles and a paper-thin tendon sheet.

## Fixed before measuring
Triangle targets L0..L3 (closest..farthest): femur 8000/4000/2000/1000, hip bone 10000/5000/2500/1200, rectus femoris 6000/3000/1500/700 (plan: femur L0 6-11k; iPad budget 120k on screen; live leg full level is 27k for 32 bones).
Outline offset measured at 2 device px per mm (the whole leg filling an iPad portrait screen). Views: front, back, right, left, top, below, home.
Thin triangle = longest edge over its height > 10.

## Final gate lines (round 4 settings, best of 5 rounds)
| Part | Level | Triangles | Dist p95/max mm | Landmarks worst mm | Overlap | Offset px | Thin % | Result |
|---|---|---|---|---|---|---|---|---|
| femur | L0 | 8412 | 0.07/0.33 | 0.10 | 0.998 | 0.6 | 0.19 | PASS |
| femur | L1 | 4234 | 0.13/0.60 | 0.19 | 0.997 | 0.8 | 0.57 | PASS |
| femur | L2 | 2102 | 0.39/1.24 | 0.42 | 0.993 | 1.5 (mark 1) | 0.95 | FAIL offset |
| femur | L3 | 1082 | 0.75/1.73 | 0.70 | 0.980 | 2.3 (mark 2) | 0.83 | FAIL offset |
| hip bone | L0 | 10234 | 0.03/0.47 | 0.05 | 0.998 | 0.6 | 0.28 | PASS |
| hip bone | L1 | 5148 | 0.04/0.46 | 0.07 | 0.999 | 0.4 | 0.84 | PASS |
| hip bone | L2 | 2616 | 0.10/0.72 | 0.11 | 0.999 | 0.8 | 2.06 | FAIL thin triangles |
| hip bone | L3 | 1264 | 0.72/2.33 | 0.86 | 0.984 | 2.6 (mark 2) | 0.63 | FAIL offset |
| rectus femoris | L0 | 6328 | 0.24/0.73 | - | 0.995 | 0.9 | 13.2 | FAIL thin triangles |
| rectus femoris | L1 | 3140 | 0.44/1.35 | - | 0.985 | 2.0 | 11.5 | FAIL |
| rectus femoris | L2 | 1850 | 0.95/2.29 | - | 0.968 | 3.5 | 13.4 | FAIL |
| rectus femoris | L3 | 5364 | 0.62/2.59 | - | 0.989 | 2.9 | 23.6 | FAIL (could not reach 700) |

Today's live levels with the same gates: femur medium 2400 tris p95 0.01 mm offset 0.4 px thin 4.4%; femur low 1328 tris p95 0.25 offset 1.3 px thin 5.1%; hip medium 2400 p95 0.00 offset 0.3 thin 6.8%; hip low 1326 p95 0.14 offset 1.0 thin 3.6%. All closed. Full lines: gates_final.txt, gates_live.txt.

## Rounds
1. Remesh L0, collapse the rest from L0 with smoothing: shape drifted (femur L3 max 5.9 mm).
2. Collapse each level from the source, then tangential relax: worse outlines, thin triangles back.
3. Each level its own remesh of the source with crease edges kept: femur passed everything but the outline offset.
4. Per level, best of a fixed 3x3 grid of remesh settings: table above.
5. Far levels by collapse + edge flips (worse, not kept); muscle by Poisson rebuild (worse, not kept).

## Pictures (real page, Vietnamese, light background, pilot copy only)
1-xuong-dui.png, 2-xuong-chau.png, 3-co-thang-dui.png. My look: L0 and L1 look the same as today, with no new lines. L2 has a few short stray lines; L3 has clearly more stray lines on both bones (the same thing the December sandbox saw). Rectus femoris: the source itself is covered in short lines; the new L2 is cleaner, but the gates fail.

## Route verdict
- Long bones and complex bones: the clean route works for close-up levels (L0, L1: all marks passed, even triangles) but loses to today's automatic route at far levels (stray lines, outline 1.5-2.6 px off). Today's models are already closed and accurate, so the gain up close is triangle evenness, not a visible change.
- Muscles: failed after 5 rounds. Thin tendon sheets defeat the remesher. Next tool would be Instant Meshes (needs your yes).
- Recommendation: keep today's bone models; use the clean route only where a source is broken or for close-up levels of new regions; decide the muscle route when soft tissue starts.
