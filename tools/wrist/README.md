# The wrist set right: numbers, checks, sources

State: worked out 2026-12-23 on the bones of version 11.0.0 (`models/upper_limb`). The main model is **not** changed yet.
`moved.py` holds the moves and gives back where every place goes.

## What is wrong

In `models/upper_limb` the lunate lies under the ulna instead of the radius, the scaphoid lies across the capitate and runs into it,
and the hand stands too far toward the little finger. Other layers were built on these bones, so they carry the same fault.

## The moves

Directions as seen from the forearm (radius upright): toward the thumb, away from the forearm, toward the palm. In mm.

| bone | toward the thumb | away from the forearm | toward the palm | turn |
|---|---|---|---|---|
| far row (trapezium, trapezoid, capitate, hamate) and the whole hand | 5.1 | 3.0 | 2.3 | none |
| scaphoid | 6.3 | 2.0 | 4.5 | 48 degrees |
| lunate | 10.3 | 0 | 2.8 | 9 degrees |
| triquetrum | 8.5 | -1.2 | 1.4 | 26 degrees |
| pisiform | 8.3 | -1.6 | 2.1 | none |
| radius, ulna and everything above | 0 | 0 | 0 | none |

Good to about 1 mm and 5 degrees: from different starting places and with different weights the search came back to these places.

## How they were found

Every wrist bone of the app was laid on the same bone of three real wrists (they fit to 0.4 to 0.9 mm). That shows which places on
the app's bones face each other in a real joint. Then the bones were moved, stiff, until these places face each other with an even
gap of about 1.5 mm (cartilage on both sides), nothing runs into anything, and each bone is turned as on average in the real wrists.

1. A left arm, scanned: Hamze N. et al. 2020, "A 3D geometric model for the human forearm", Zenodo, doi 10.5281/zenodo.3728255,
   CC BY 4.0. Hand 15 degrees back and 18 degrees toward the thumb.
2. A right wrist, scanned (radius, scaphoid, lunate, capitate): Marques R. et al. 2021, "Proximal carpal row FEM model in FEBio",
   Zenodo 5607291, CC BY 4.0. Hand 20 degrees forward and 11 degrees toward the little finger.
3. The right hand of the MyoArm model, MyoSuite 2.9.0 (PyPI), Apache 2.0. Hand straight. Its radius is coarse, so only its wrist
   and hand bones were used.

They were measured only. Nothing from them is in the app.

## Checks

| measure | published | real wrists 1, 2, 3 | app now | app set right |
|---|---|---|---|---|
| middle of the capitate's head to the ulna's axis, by the length of the third metacarpal (McMurtry) | 0.30 ± 0.03 (a) | 0.31, -, 0.26 | 0.23 | 0.30 |
| the same to the line through the radius' styloid process (Chamay) | 0.28 ± 0.03 (a) | 0.22, -, 0.29 | 0.33 | 0.26 |
| lunate not covered by the radius, share of its breadth | mean 40 % (b); more than 50 % = displaced (a) | 15, 35, 7 % | 78 % | 15 % |
| breadth of the scaphoid from the front, mm | | 18, 13, 16 | 24.5 | 16 |
| angle between the scaphoid's long axis and the lunate's axis, from the side | | 41, 56, 62 degrees | 22 degrees | 68 degrees |

(a) https://pmc.ncbi.nlm.nih.gov/articles/PMC8283113/ (b) Wollstein R. et al. 2009, J Hand Surg Eur,
https://read.qxmd.com/read/19321529/the-radiographic-measurement-of-ulnar-translation (40 % in the straight hand, 49 % bent toward
the thumb, 20 % toward the little finger). The published measures come from X-rays, the others from the bones themselves.

Gaps in the joints, median in mm, now -> set right: radius-scaphoid 1.8 -> 1.6, radius-lunate 5.2 -> 3.0, scaphoid-lunate
0.8 -> 1.5, lunate-triquetrum 1.8 -> 1.7, scaphoid-capitate 0.3 (0.8 into each other) -> 1.3, lunate-capitate 1.6 -> 2.2,
triquetrum-hamate 1.0 -> 1.7, triquetrum-pisiform -0.3 (into each other) -> 1.4, scaphoid-trapezium 0.6 -> 1.1.

## Three questions

1. **Place or pose?** Place. The third metacarpal stands within 3 degrees of the radius' axis, so the hand is straight. Turning the
   forearm does not change how the wrist bones lie under the radius, and a hand bent toward the little finger brings the lunate
   further under the radius (b), not out from under it.
2. **One block?** Not for all bones. One shift for the whole hand leaves the lunate 53 % uncovered and 5 mm away from the radius. One
   shift and a turn of 18 degrees fills the joint at the radius, but then the hand stands 17 degrees toward the little finger and 18
   toward the palm, and the scaphoid still lies across the capitate and in it: that is a fault between the wrist bones themselves. So: the far row and the
   whole hand are one block with a shift and no turn, and only the four bones of the near row have moves of their own.
3. **Levels and sides?** The bones of the wrist stand in the same places in low, medium and full. The other arm
   (`upper_limb_ghost.glb`, one merged surface) is the mirror image to 0.3 mm. So the same moves count everywhere; the ghost has to be
   made again from the moved bones.

## What moves along

* Bones: scaphoid, lunate, triquetrum, pisiform with their own moves; far row, metacarpals and phalanges with the hand.
* 15 muscles from the forearm: flexor carpi radialis, palmaris longus, flexor carpi ulnaris, both flexores digitorum, flexor pollicis
  longus, both extensores carpi radiales, extensor digitorum, digiti minimi, carpi ulnaris, indicis, both extensores pollicis,
  abductor pollicis longus. Pronator quadratus and brachioradialis end on the radius: they stay.
* 10 muscles of the hand: thenar, hypothenar, adductor pollicis, lumbricals, interossei.
* 26 parts of the ligament layer, from the disc of the lower radioulnar joint to the last finger joints. Those at the near row have
  to be fitted anew, a shift is not enough. The same for the cartilage of these joints.
* Median, ulnar and radial nerve; the arm's vessels once they are live.
* Data with places at the wrist or in the hand: `baked_lines.json`, `landmarks.json`, `landmark_regions.json` and
  `typical_area_patches.json` of upper_limb, upper_limb_muscles, upper_limb_ligaments, upper_limb_nerves; `extra_lines.json` of the
  ligaments; the boxes in the manifests; `content/joints.json` (axes and centers); `content/upper_limb_muscles/motions.json`;
  `content/upper_limb_spread.json`. Not looked at yet: notes that people put on these bones; the release has to show that they stay.

`moved()` tried on the muscles and nerves as they are now (points deeper than 0.3 mm in a bone): nothing new but the flexor pollicis
longus 2.5 mm in the scaphoid's tubercle (17 points; it has to pass beside the tubercle, toward the middle of the wrist), the ulnar nerve 3 mm in the pisiform
(it has to pass on its thumb side) and the abductor pollicis brevis 0.7 mm at its origin on the scaphoid. Two old overlaps go away:
flexor carpi ulnaris in the hamate and extensor carpi ulnaris in the triquetrum.

## Left as it is

* The scaphoid and the trapezoid stand 4.9 mm apart (now 2.3; real 0.5 and 2.5): the app's trapezium reaches 2 mm higher beside the
  trapezoid than in the real wrists. Closing it would pull the trapezium into the thumb's metacarpal.
* The wrist is low against the length of the hand (0.45 of the third metacarpal, real wrist 3: 0.52). That is the size of the bones.
