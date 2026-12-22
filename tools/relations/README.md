# The rows of the Relations tab ("Liên quan")

A row of `content/<pack>/relations.json` says how two things are related (`a`, `type`, `b`, for a joint also `with`:
what faces `a` there). The page lists it on the card of both. Its arrow opens the other thing, wherever the app has
it; only a thing the app has nowhere says "Chưa có 3D".

```
node tools/relations/check.mjs             # every row of every pack; last line RELATIONS: PASS|FAIL
node tools/relations/check.mjs -v          # also lists what the app does not have in 3D yet
python3 tools/relations/painted.py         # after a tool that paints landmarks or writes content/index.json
python3 tools/relations/names.py           # after a tool that writes relations.json, entities.json or cards.json
```

`check.mjs` runs the two Python tools with `--check` too, so it says when one of them has something to write. The
iPad check `relations` runs `check.mjs` and taps one arrow of each kind.

## Where an arrow goes (js/feat_relations.js `reach`, `target`)

1. A place painted on the bones (a joint, a space: `models/<region>/landmarks.json`): its landmark card opens on the
   bone it is painted on, this card's own bone first.
2. A whole that the app shows as several parts: its group card opens and all its parts are lit.
3. A part of the model. When its layer is switched off the tap turns the layer on. A bone that is in the view for the
   movements alone (`aux`) does not count.
4. A thing the page has not loaded: found in the part search's list (js/find_index.js, `content/index.json` and
   `content/textbook_regions.json`) and opened the way a hit of the search is opened, with its layer or region.

## Wholes (`content/relation_types.json`, `wholes`)

A row may name something that the app shows as several parts (the quadriceps: four heads) or under another id. Each
entry has the `parts` in the app's order and, when the parts list has a group with exactly these parts, its `card`.
A group card, and a set with `members` in entities.json (the carpal bones, the upper molars), need no entry. No group
is made for a row: without a group in the parts list the row opens the first part.

## What a row must say

- A joint that more than two bones share needs `with` on each row, else the card names every bone of it ("rib V
  joins rib I"). `with: []` and `paired` on the joint's entity: it joins the bone with the one of the other side.
- An origin, an insertion, an attachment, a joint or a neighbour is said of one bone, not of a group card: what is
  said of a group stands on the card of every member.
- Both ends need a name in the pack itself. `names.py` adds what is missing: things of other packs as
  `"external": true` (their own pack counts when it is loaded), a place of a vertebra without a card by the app's name
  of the same place on another vertebra.
- Two packs may say the same of the same two things: one row with both sentences.
- The heading: "Chỗ bám" is where the card's muscle or ligament is attached (`origin`, `insertion`, `attaches_to`);
  every other row stands under the layer of its far end. A nerve's muscles are "Cơ được chi phối", an artery's "Cơ
  được cấp máu". A group that a kind of card can never have rows in is not shown.
