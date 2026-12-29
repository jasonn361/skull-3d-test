# The muscle groups as the textbooks have them (head, neck, trunk, upper limb)

The person's rules: groups, their names and their order follow the textbook, nothing is grouped by a design of our own;
and each language has its own books. The Vietnamese list follows the Võ Trường Toản lecture (VTT) first, the English list
follows English books (Gray's, Moore, OpenStax, TeachMeAnatomy, Kenhub) and never names a Vietnamese one. On 2026-12-28
every page of VTT on the muscles of head, neck and trunk was read against the app (the list:
`/muscle-models/vtt-survey-head-neck-trunk.md` of the project files), and the English groups against the English sources
below. This folder sets what those readings found about groups. What they found about sentences is in
`tools/relations/vtt_ends.py`.

```
python3 tools/textbook_groups/apply.py            # writes what differs, says what it wrote
python3 tools/textbook_groups/apply.py --check    # writes nothing; exit 1 when something is left to do
```

`groups.py` is the table: for each pack and each region of its parts list, the groups in the book's order, each with
its parts in the book's order. `TREES` is the Vietnamese list, and the English one too where the books agree;
`ENGLISH` holds the English list of a region that English books divide in another way. `apply.py` makes the packs say
the same. It changes nothing when it is run again.

## What it writes

| File | What |
| --- | --- |
| `content/<pack>/tree.json` | the groups of the region's muscle layer: nesting, order, labels, `full` (the name that stands on its own, where the label does not), `find` (search words), `join`, `langs` |
| `content/<pack>/cards.json` | a group's card: its names; in the head and neck packs also its one sentence and `group` on each muscle's card |
| `content/<pack>/facts.json` | head and neck: the fact behind a group card's sentence, with its sources |
| `content/<pack>/entities.json` | trunk: a row for each group with its `members`; head and neck: `group` on each muscle |
| `content/<pack>/motions.json` | trunk: `groups` (which parts a group's Play moves) |
| `content/arm_muscles_view/tree.json` | the same names, order and marks for the view that shows the arm's groups (`VIEWS`) |
| `content/index.json` | trunk: an entry for each group |
| `content/alt_names.json` | a group's other names from a textbook ("còn gọi") |
| `content/sources.json` | the sources of this table that no other tool brings (`SOURCES`) |
| `tools/latin_names/manual.json` | trunk: `null` for a new group (Terminologia Anatomica has no term for a layer) |

It never moves a part to another region, never touches a part's own card, and writes a file only when its content
differs. It stops, and writes nothing, on a group that is not in the table, on a part that would be left without a
place, on a group left empty and on a part that only one of the two lists has.

## Two languages, one list

Both lists stand in one file. A row that both languages have at the same place stands once. A row that only one of them
has there carries `"langs": ["vi"]` or `["en"]`, and a part or a group that stands at two places stands twice, once for
each language (`merged`). js/joined.js `treeIn` gives the page the list of its language, `node tests/parts_trees.mjs`
reads every view in both.

- **One id for a group in both lists.** "Các cơ trước cột sống" stands under "Lớp sâu" in the Vietnamese list and by
  itself in the English one; it is one group with one card, one set of notes.
- **A group of one language has its name in both.** Notes that were made on "Các cơ cổ trước bên: lớp sâu" are kept
  when the page is changed to English, and stand there under "Deep muscles of the neck" (js/notes_ui.js,
  `otherHeadings` of js/joined.js), though the English list has no such heading.
- **The sentence of a group's members** (head and neck) names what the list of that language has under it, and is
  written only for the languages that have the group. It stands on two sources of its own language or more; the tool
  stops when an English sentence has fewer than two English ones. A part of the group that is not a muscle (`beside`)
  is named after the muscles: "…, cùng với vòng gân chung".

## Rules of the table

- **An id is never given up.** Notes on a group are kept under `grp:<id>` (js/notes_ui.js), progress and search go by
  the id too. A group that gets another name or another place keeps its id (`m_back_intermediate` is now the third
  layer of the superficial back muscles in Vietnamese, and still "Intermediate back muscles" in English). Only a group
  that no book has would go, and none did.
- **The list's label is the book's heading at that place** ("Lớp nông" under "Các cơ cổ trước bên"). The
  group's card is opened from elsewhere too, so its name stands on its own: "Các cơ cổ trước bên: lớp nông"
  (`card='layer'`). The list keeps that name too, as `full`: notes on the group stand under it, with the parts of both
  packs where two hold the group (js/notes_ui.js `readTrees`).
- **A former name stays a search word** (`find`): "Các cơ lưng lớp giữa" still finds the third layer. A name another
  textbook uses is shown as "còn gọi" and is a search word too (`alt`).
- **Three levels of groups** are the most js/tree.js draws (`checkTree`). A group around one single group hides that
  group's row and its notes button (`_rowsOf`), so the back of the neck is one group, "Cổ sau: các cơ dưới chẩm",
  and not a group in a group. A group of one part is drawn as that part ("Cơ thành trong nách" with the serratus
  anterior).
- **Two packs, one list.** The head's and the neck's files are joined into one list (js/joined.js). A group both
  packs have carries `join` in the neck's file; its unmarked children come first. Only a group with the same mark in
  both languages can stand once for both: the English "Superficial muscles of the neck" carries none, so that it comes
  before the head pack's suprahyoid muscles.
- **A group that needs a part the pack does not have yet** is left out until the part is there (`needs`): the two
  layers of the pharynx (p. 187–188) come with the salpingopharyngeus. Then each of the two needs a second English
  source as well. `optional` groups (the ear's, the palate's) are set only where the pack has them.
- **No group Play where the book gives the group no movement in common** (`play=False`): the chest wall as a whole,
  whose outer layer raises the ribs and whose middle layer lowers them (each has its own Play), and its inner layer,
  whose subcostal muscles raise the ribs in the book and whose transversus thoracis has no known action there (p. 59).
- A part that stands in a group and is not named in the table stays there, after the named ones. A part that stands
  in no group of the table stops the tool.

## What the Vietnamese groups follow

| Place | VTT | Second source |
| --- | --- | --- |
| Face: "Các cơ mặt" over the muscles of scalp, ear, eye, nose and mouth | p. 28–33 | Y Hà Nội, the head's lesson (`tyh-co-dau`) |
| "Nhóm cơ nhai", "Các cơ nhãn cầu" | p. 33, p. 141 | the same lesson ("Các cơ nhai", "các cơ ngoài nhãn cầu": shown as "còn gọi") |
| Neck: cổ trước bên in three layers, cổ sau | p. 35–40 | Y Hà Nội, the trunk's lesson (`tyh-co-mac-co-than`) |
| Pharynx: outer circular and inner longitudinal layer | p. 187–188 | Y Hà Nội, nose and throat (`tyh-mui-hau`) |
| Chest wall: outer, middle and inner layer | p. 57–59 | Y Hà Nội, the trunk's lesson |
| Back: superficial muscles in three layers, deep muscles in three layers | p. 66–71 | Y Hà Nội, the trunk's lesson |
| The two splenius muscles | fig. 3.22 only | Y Hà Nội counts them with the deep muscles: kept as their own group there |
| "Hoành chậu hông" | p. 334 | Y Hà Nội, the trunk's lesson |
| Upper limb | the groups `tools/arm_muscles/data.py` has had since it was built | |

## What the English groups follow

Read on 2026-12-28; the addresses stand in `content/sources.json`, what each says stands beside the group in `groups.py`.

| Place | English sources |
| --- | --- |
| Neck: superficial, suprahyoid, infrahyoid, prevertebral (with rectus capitis lateralis), lateral vertebral, suboccipital | Kenhub, "Muscles of the neck: an overview"; TeachMeAnatomy's page on each group |
| Face, mastication, extra-ocular muscles, tongue | TeachMeAnatomy; Wikipedia |
| Chest wall: one group, no layers | TeachMeAnatomy, Kenhub, Complete Anatomy (Gray's 41st, Moore): the three intercostal muscles lie in layers, but no book puts the levatores costarum in one of them |
| Back: superficial, intermediate, deep (splenius, erector spinae, transversospinales, segmental) | TeachMeAnatomy, StatPearls, Kenhub |
| "Muscles of the pectoral region", with serratus anterior | TeachMeAnatomy; Gray 1918 |
| Front of the forearm: superficial, intermediate and deep layer; back: superficial (7) and deep (5) | TeachMeAnatomy; Kenhub |
| "Intermediate muscles of the hand" | OpenStax 11.5; Gray 1918, "The Intermediate Muscles" |

## Order of the tools

A builder of one of these packs writes the groups as it has them, so this tool comes after it:

1. the pack's builder (`tools/head_neck/build_content.py` and what `tools/head_neck/rebuild.sh` runs after it;
   `tools/trunk_muscles/build_content.py`; `tools/arm_muscles/build_content.py`)
2. `python3 tools/textbook_groups/apply.py`
3. `python3 tools/motions/groups.py` (the group Plays, from `groups` in motions.json)
4. `python3 tools/relations/vtt_ends.py` (the sentences that follow each language's books), then
   `tools/relations/muscles.py`, `names.py` and `node tools/relations/across.mjs`
5. `python3 -I tools/latin_names/build.py <ta98.sqlite>`
6. `python3 tools/wording/fix.py`, `python3 tools/names/vtt_names.py`, `node tools/wording/check.mjs`

Checks: `apply.py --check`, `vtt_ends.py --check`, `node tests/parts_trees.mjs` (every view's parts list, both
languages), `node tools/relations/check.mjs`, `node tools/search/check.mjs`, `python3 tools/layer_check.py`, and the
iPad checks `listlayers`, `layernotes`, `names`, `search`, `cardtext`, `relations`.

## A new muscle

Name it in `groups.py` in the group and at the place the book has it, before its builder runs or after: the tool
passes over a part the pack does not have. Where `ENGLISH` has the region too, name it in both lists. The mouth and
throat muscles that are built and not yet released have their entries already.
