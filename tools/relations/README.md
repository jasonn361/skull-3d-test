# The rows of the Relations tab ("Liên quan")

A row of `content/<pack>/relations.json` says how two things are related (`a`, `type`, `b`, for a joint also `with`:
what faces `a` there). The page lists it on the card of both. Its arrow opens the other thing, wherever the app has
it; only a thing the app has nowhere says "Chưa có 3D".

```
node tools/relations/check.mjs             # every row of every pack; last line RELATIONS: PASS|FAIL
node tools/relations/check.mjs -v          # also lists what the app does not have in 3D yet
python3 tools/relations/painted.py         # after a tool that paints landmarks or writes content/index.json
python3 tools/relations/muscles.py         # after a tool that writes a muscle pack, or a change of muscle_ends.py
python3 tools/relations/names.py           # after a tool that writes relations.json, entities.json or cards.json
node tools/relations/across.mjs            # last: after any tool that writes a pack (relations, names, facts, tips, cards)
python3 tools/soft_questions/build.py ID   # for a muscle pack whose origins or insertions changed (needs numpy)
```

`check.mjs` runs the others with `--check` too, so it says when one of them has something to write. The iPad
check `relations` runs `check.mjs` and taps one arrow of each kind. `app.mjs` reads the whole app's packs as one
region, for the tools here.

## The same rows in every view

A card lists the same rows whatever the view has loaded: the gluteus maximus has its nerve and its origin on the
sacrum also in a view of the leg's muscles alone. The rows are read apart from the models (js/content.js
`loadRelations`):

1. the packs of the view, and the other layers' packs of its regions (`near`: their rows, names, facts and tips);
2. `content/relations_across.json`: what a card of these regions has in the packs of another region (the leg's muscles
   on the sacrum, the neck's on the manubrium). `across.mjs` writes it from the packs, so that no page has to read
   another region's packs. It is a copy: change the pack, then run the tool.

`check.mjs` loads 32 views the way the page does and compares every card with the whole app's.

## Core and All

A row's `depth` in relations.json (`core` or `extra`) is what the bone's card goes by. On the card of the muscle or the
ligament itself its own attachments are always Core, for that is the first thing the textbook teaches about it
(js/content.js `relationsFor`, `view.depth`). `check.mjs` fails when such a card leaves one to "Đầy đủ".

## Where an arrow goes (js/feat_relations.js `reach`, `target`)

1. A place painted on the bones (a joint, a space: `models/<region>/landmarks.json`): its landmark card opens on the
   bone it is painted on, this card's own bone first.
2. A whole that the app shows as several parts: its group card opens and all its parts are lit.
3. A part of the model. When its layer is switched off the tap turns the layer on. A bone that is in the view for the
   movements alone (`aux`) does not count.
4. A thing the page has not loaded: found in the part search's list (js/find_index.js, `content/index.json` and
   `content/textbook_regions.json`) and opened the way a hit of the search is opened, with its layer or region.

A part of the left side leads to the left side (`inModel`; `side=l` in the address of another view), and the bones
that "Show on model" tints are those that really join the selected one (`joining`): of its own side, of both sides for
a bone in the middle (a vertebra and its ribs), and the one of the other side at a joint between the two (the two
parietal bones).

## The muscles' origins, insertions and nerves (`muscle_ends.py`, `muscles.py`)

Every muscle has a row for each place its checked facts name, and for its nerve. Most stand in the pack of the bone or
the nerve; `muscle_ends.py` lists the others, always as the complete list of a muscle's origins (or insertions), and
`muscles.py` writes them into the muscle's own pack. The builders of the muscle packs write rows on one stand-in
vertebra (T8 for "the thoracic spinous processes"); the tool puts the right ones in their place, so run it after them.

- The textbook (VTT) goes first; an end that the muscle's own checked fact does not name needs two sources that were
  read (`by=`), and the row then has a sentence of its own.
- A place that is nothing in the app (the skin, the eyeball) stands under `NO_ROW` with the reason. `--check` fails for
  a muscle with a checked fact and neither a row nor a reason.
- The practice questions "Which bone does ... arise from?" are made of these rows: a list that lacks an end makes a
  wrong choice that is right. `check.mjs` compares every such question with the rows.

## One row for a run of neighbours (sets)

"The spinous processes of T2 to T5" is one row. Its end is a set, an entity with `members`
(`set.spinous_process.t2_t5`): the row stands on the card of each member, and there it names the whole run. A row of a
single member that says the same thing is folded into it (js/content.js `membersOf`, `within`).

- `each` on a row of a whole (the quadriceps, the intercostal nerves): it is true of each part and stands on their
  cards too. Without it the row stays on the whole.
- `detail` ({vi, en}): the head, the belly or the branch that the row is about, in brackets after the name.

## Wholes (`content/relation_types.json`, `wholes`)

A row may name something that the app shows as several parts (the quadriceps: four heads) or under another id. Each
entry has the `parts` in the app's order and, when the parts list has a group with exactly these parts, its `card`.
A group may hold one more part, of which the row is not true: it stands under `without` (the psoas minor is listed with
the iliopsoas, but does not reach the lesser trochanter), and the check asks that nothing else is missing.
A group card, and a set with `members` in entities.json (the carpal bones, the upper molars), need no entry. No group
is made for a row: without a group in the parts list the row opens the first part.

## What a row must say

- A joint that more than two bones share needs `with` on each row, else the card names every bone of it ("rib V
  joins rib I"). `with: []` and `paired` on the joint's entity: it joins the bone with the one of the other side.
- A joint that the app paints (`tools/joint_marks`, `tools/joints/cards.py`) is on the card of every bone it is painted
  on, by the name of its landmark card. `check.mjs` lists the few that a bone's card names in another way (the first
  metacarpal: the thumb's own joint).
- An origin, an insertion, an attachment, a joint or a neighbour is said of one bone, not of a group card: what is
  said of a group stands on the card of every member.
- Both ends need a name in the pack itself. `names.py` adds what is missing: things of other packs as
  `"external": true` (their own pack counts when it is loaded), a place of a vertebra without a card by the app's name
  of the same place on another vertebra.
- Two packs may say the same of the same two things: one row with both sentences.
- The heading: "Chỗ bám" is where the card's muscle or ligament is attached (`origin`, `insertion`, `attaches_to`);
  every other row stands under the layer of its far end. A nerve's muscles are "Cơ được chi phối", an artery's "Cơ
  được cấp máu". What runs beneath a retinaculum (`passes_under`) is "Đi bên dưới" on both cards, in the order of the
  row's `order` on the retinaculum's. A group that a kind of card can never have rows in is not shown.
