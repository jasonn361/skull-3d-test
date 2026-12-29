# Painted landmarks: where they lie, on all three models

A landmark's area is a number at each corner of the triangles of its bone, once for each level of detail (`models/<page>/landmark_regions.json`, the skull `landmark_regions_{full,medium,low}.json`); its border runs where the numbers pass nought: straight through each triangle, or as a curve where the area has six numbers there (`curves.py`: `b`, `q`, `r` beside `t`, `g`; the top of that file says how they are stored). The tools here paint an area anew where it lay beside the thing it names or had another shape, and lay it on the lighter models as the detailed one has it.

They need Python with numpy, scipy, trimesh, embreex, shapely and networkx.

## Order

1. what makes the landmarks: `tools/joint_marks`, `tools/leg_pelvis_view`, `tools/leg_extras`, `tools/shaft_landmarks`, `tools/soft_landmarks` ...
2. `python3 tools/cartilage/repaint.py` the joint surfaces, from the cartilage that lies on them
3. `python3 tools/landmark_levels/one_card.py` one place, one card: a landmark whose card went (`content/renames.json`) is taken out of every file
4. `python3 tools/landmark_levels/shapes.py [--check] [--afresh] ["page landmark"]` the rules (list below); `--afresh` with one landmark's name after its rule was changed a little
5. `python3 tools/landmark_levels/head_borders.py [--check]` the heads of a muscle meet along one clean line; then `python3 tools/landmark_levels/tidy.py [--check] [page ...]`: no loose specks of paint, no pinholes, on soft parts no border like a saw, and no narrow band that dips into the bone (teeth too)
6. `python3 tools/landmark_levels/levels.py [--check] [page ...]` the medium and the light model after the detailed one, then `python3 tools/landmark_levels/pins.py [--check] [page ...]`: a pin or a name that lies beside its own area (where a part was moved and its landmarks were carried along) goes back on it, and the left one of a pair has its pin where the right one has it
7. where the names stand, so that they can be read from as many sides as can be: `python3 tools/landmark_levels/labels.py [--check] [page ...]` for muscles, ligaments and cartilages, `python3 tools/landmark_levels/order.py [--check]` for the bones, which also says which of two landmarks on the same ground lies on top; then `python3 tools/landmark_levels/colours.py [--check] [page ...]`: two landmarks that lie side by side get colours that the eye tells apart (what one sees counts, also where a wash lies over another landmark), one landmark the same on both sides of the body. The colours themselves are set there too (`PALETTE`): none is a blue like the highlight's, none on cartilage is green or teal, none on a muscle red; of the colours that do equally well a card takes the one that differs most in hue from its neighbours
8. `python3 tools/landmark_levels/choices.py [--check]` practice questions: no wrong choice may lie where the right one lies, or belong to a card that went; and a landmark that may not be asked in writing (all but the main parts of `js/main_parts.js`) gets choices where its question has none, after it `node tools/written_answers/check.mjs`; then `one_card.py --check`
9. `python3 tools/landmark_levels/curves.py [--check] [page ...]` last of all that paint: every border runs as a curve through the triangles instead of from edge to edge, but for the stretches where the straight one is the cleaner (the thirds of a tooth and the ends of a finger bone are cut by planes). Whoever paints an area anew writes `t` and `g` only, and its border is straight until this step comes again
10. `python3 tools/relations/painted.py`, `python3 tools/relations/names.py`, `node tools/relations/across.mjs`, then `node tools/relations/check.mjs` and `node tools/right_answers/check.mjs`

Each of them changes nothing when it is run again. When a bone's landmark has changed, `shapes.py` comes once more after it for the pages of the soft parts (`shapes.py "_muscles "`, then `"_ligaments "`): the ends of the muscles follow the bones' landmarks. And when a muscle, a ligament or a nerve was built anew, the bones' pages too, before those of the soft parts: some rules measure on it (the linea aspera, the grooves of nerves and tendons, the carpal tunnel). A page is named with a blank behind it: "upper_limb " is the arm's bones, "upper_limb" also its muscles, ligaments and nerves. Do not run two `shapes.py` on the files of one page at the same time.

When two branches have both changed the landmarks of a page: take the files of the one that is live and run 2 to 10 again. They cannot be joined line by line.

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

Left to others: the joint surfaces (`tools/cartilage/joint_areas.py`), the holes in the transverse processes (`tools/bone_tissue`; `THEIRS` in `levels.py`), and the ends of the muscles of back and chest wall and of the pectoralis major (`tools/soft_landmarks/build.py --only`).

## Two cards for one place

VTT gives a place one name; another name belongs on its card as "còn gọi" (`content/alt_names.json`), so that the search finds it. When two cards turn out to be one place, the id of the one that goes is sent to the other in `content/renames.json`; what it said and the other did not is moved by hand, with its sources; `one_card.py` does the rest. What people made under the old id stays stored as it is and is read as the other card's (`nowId` in `js/content.js`; iPad check `onecard`).
