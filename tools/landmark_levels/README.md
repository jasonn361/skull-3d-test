# Painted landmarks: where they lie, on all three models

A landmark's area is a number at each corner of the triangles of its bone, once for each level of detail (`models/<page>/landmark_regions.json`, the skull `landmark_regions_{full,medium,low}.json`); its border runs where the numbers pass nought. The tools here paint an area anew where it lay beside the thing it names or had another shape, and lay it on the lighter models as the detailed one has it.

They need Python with numpy, scipy, trimesh, embreex, shapely and networkx.

## Order

1. what makes the landmarks: `tools/joint_marks`, `tools/leg_pelvis_view`, `tools/leg_extras`, `tools/shaft_landmarks`, `tools/soft_landmarks` ...
2. `python3 tools/cartilage/repaint.py` the joint surfaces, from the cartilage that lies on them
3. `python3 tools/landmark_levels/shapes.py [--check] [page | module]` the rules (list below)
4. `python3 tools/landmark_levels/levels.py [--check] [page ...]` the medium and the light model after the detailed one
5. `python3 tools/landmark_levels/order.py [--check]` which of two landmarks on the same ground lies on top, and where the names point
6. `python3 tools/landmark_levels/choices.py [--check]` practice questions: no wrong choice may lie where the right one lies
7. `python3 tools/relations/painted.py`, `python3 tools/relations/names.py`, `node tools/relations/across.mjs`, then `node tools/relations/check.mjs` and `node tools/right_answers/check.mjs`

Each of them changes nothing when it is run again. When a bone's landmark has changed, `shapes.py soft` comes once more after it: the ends of the muscles follow the bones' landmarks. Do not run two `shapes.py` on the files of one page at the same time.

When two branches have both changed the landmarks of a page: take the files of the one that is live and run 2 to 7 again. They cannot be joined line by line.

## The rules

| file | what |
| --- | --- |
| `spine.py` | vertebrae |
| `limbs.py`, `arm.py`, `leg.py` | bones of arm and leg (the femur's surfaces too) |
| `shafts.py` | borders and surfaces of the long bones' shafts, along the model's real edges |
| `trunk.py` | hip bone, sacrum, coccyx |
| `cage.py` | ribs, their cartilages, breastbone |
| `skull.py` | skull and hyoid bone |
| `soft.py` | the ends of muscles and ligaments |

A rule is a function of the part (`solid.py`: points spread over the detailed model, cuts, rays, neighbours) and stands under the name of the landmark. The sources that say where the landmark is stand at the top of its file: at least two that agree. It gives back

- a mask over the points, and how soft its border is (m),
- lines and `None`: a band along them, as wide as `WIDTHS` says (a crest, a groove, a line on the bone),
- places and `'dots'`: a small opening or a point,
- places and `'usual'`: a place that lies elsewhere in every person. It is drawn as its usual area, and the landmark needs `"typical_area": true` and a note in both languages.

Both sides of a pair are painted by the same rule.

Left to others: the joint surfaces (`tools/cartilage/joint_areas.py`), the holes in the sacrum and the transverse processes (`tools/bone_tissue`; `THEIRS` in `levels.py`), and the ends of the muscles of back and chest wall and of the pectoralis major (`tools/soft_landmarks/build.py --only`).
