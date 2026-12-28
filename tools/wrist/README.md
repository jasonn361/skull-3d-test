# The wrist and the hand set right on the forearm

In the arm's first model the hand stood 5 to 9 mm too far toward the little finger: the lunate lay under the ulna instead of the
radius, and the scaphoid lay across the capitate and ran into it. Muscles, ligaments, nerves and vessels were built on these bones
and carried the same fault. Since 2026-12-23 every bone from the wrist down stands where it does in real wrists.

## The moves

Directions as seen from the forearm (radius upright), in mm. `moved.py` holds them and gives back where every place goes.

| bone | toward the thumb | away from the forearm | toward the palm | turn |
|---|---|---|---|---|
| far row (trapezium, trapezoid, capitate, hamate) and the whole hand | 5.1 | 3.0 | 2.3 | none |
| scaphoid | 6.3 | 2.0 | 4.5 | 48 degrees |
| lunate | 10.3 | 0 | 2.8 | 9 degrees |
| triquetrum | 8.5 | -1.2 | 1.4 | 26 degrees |
| pisiform | 8.3 | -1.6 | 2.1 | none |
| radius, ulna and everything above | 0 | 0 | 0 | none |

They are good to about 1 mm and 5 degrees: from other starting places and with other weights the search came back to these.

Every wrist bone was laid on the same bone of three real wrists (they fit to 0.4 to 0.9 mm). That shows which places of the bones
face each other in a joint. Then the bones were moved, stiff, until these places face each other over an even gap of about 1.5 mm
(cartilage on both sides), nothing runs into anything, and each bone is turned as on average in the real wrists. It is a fault of
place, not a pose: the third metacarpal stands within 3 degrees of the radius' axis, so the hand is straight, and a hand bent toward
the little finger brings the lunate further under the radius.

The real wrists were measured only, nothing of them is in the app:

1. Hamze N. et al. 2020, "A 3D geometric model for the human forearm", Zenodo, doi 10.5281/zenodo.3728255, CC BY 4.0 (a left arm).
2. Marques R. et al. 2021, "Proximal carpal row FEM model in FEBio", Zenodo 5607291, CC BY 4.0 (a right wrist).
3. The right hand of the MyoArm model, MyoSuite 2.9.0 (PyPI), Apache 2.0.

| measure | published | real wrists 1, 2, 3 | before | now |
|---|---|---|---|---|
| middle of the capitate's head to the ulna's axis, by the length of the third metacarpal (McMurtry) | 0.30 ± 0.03 (a) | 0.31, -, 0.26 | 0.23 | 0.30 |
| the same to the line through the radius' styloid process (Chamay) | 0.28 ± 0.03 (a) | 0.22, -, 0.29 | 0.33 | 0.26 |
| lunate not covered by the radius, share of its breadth | mean 40 % (b); more than 50 % is displaced (a) | 15, 35, 7 % | 78 % | 15 % |
| breadth of the scaphoid from the front, mm | | 18, 13, 16 | 24.5 | 16 |
| angle between the long axis of the scaphoid and the axis of the lunate, from the side | | 41, 56, 62 degrees | 22 degrees | 68 degrees |

(a) https://pmc.ncbi.nlm.nih.gov/articles/PMC8283113/
(b) Wollstein R. et al. 2009, J Hand Surg Eur, https://read.qxmd.com/read/19321529/the-radiographic-measurement-of-ulnar-translation

Gaps in the joints (median, mm), before and now: radius to scaphoid 1.8, 1.6; radius to lunate 5.2, 3.0; scaphoid to lunate 0.8, 1.5;
lunate to triquetrum 1.8, 1.7; scaphoid to capitate in each other, 1.3; lunate to capitate 1.6, 2.2; triquetrum to hamate 1.0, 1.7;
triquetrum to pisiform in each other, 1.4; scaphoid to trapezium 0.6, 1.1. A known limit: scaphoid and trapezoid stand 4.4 mm apart.

The tubercle of the scaphoid had been painted on the back of the bone's lower end. It is painted at the front, where the three real
wrists have it; the flexor retinaculum and the short abductor of the thumb begin there.

## Files

| file | does |
|---|---|
| `moved.py` | the moves: where a place, a direction or a soft part goes, for either arm; whether the bones of a model stand right already |
| `glb_edit.py` | changes numbers in a model's file where they stand |
| `bones.py` | the bones at every level, the packed twins, the other arm's outline, landmarks, painted areas, drawn lines, spread shapes (`solids.mjs`) |
| `muscles.py` | the muscles and tendons, their landmarks and lines, the lower piece of the palmaris longus, the palmaris brevis' own Play |
| `plays.py` | the Plays of the arm turn about the joints where `content/joints.json` has them now |
| `places.py` | writes the table of `js/places.js`: where notes made before find their bone |

`tools/sheets` then lays the straps of the wrist and the sheet of the palm on the result, `tools/ligaments` and `tools/cartilage`
are fitted to the bones (its `repaint.py` paints the joint surfaces from the sheets), `tools/nerves` and `tools/vessels` lead
their parts past the wrist (they use `moved.py` too).

## Order

Everything has been moved once and must not be moved again. Only after a rebuild of the arm from its source models:

```
python3 tools/wrist/bones.py              # does nothing on bones that stand right (numpy, scipy, trimesh, embreex, node with meshoptimizer)
python3 tools/joints/build.py             # the pivots and axes of the wrist and hand (it measures every joint: keep what else it changes only on purpose)
python3 -I tools/wrist/muscles.py         # refuses a second run (also shapely, manifold3d, mapbox_earcut)
python3 tools/wrist/plays.py              # as often as wanted; --check only looks
python3 -I tools/sheets/build.py arm      # and the rest of the order in tools/sheets/README.md
python3 tools/muscles/beside.py           # the subscapularis beside the serratus anterior
python3 tools/muscles/ends.py             # torn ends of tendons, the rim of the thumb muscles
python3 tools/tendons/even.py             # last: the borders between flesh and tendon
```

`places.py` belongs to the release of this correction: `WAS` names the model versions from before it. After it, run only `--check`
while the arm's models are the ones of that release; a model that changes later in another way is another model for the notes'
pictures, as ever, and the table stays as it is.

## Notes made before

A 3D picture on a note page holds the camera, a pinned note its spot, in the model's own metres. What is stored since this release
says `places: 1`; what lacks it is older, and `js/places.js` moves the camera and the spots along with their bone. A page whose
picture is missing (opened on another device) is drawn again with the bones where they stood, so that writing and labels fit; where a
part did more than move (`OTHER`), its small stored picture is shown instead, as with any change of a model.
