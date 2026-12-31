# The person's rules, and what checks each of them

The person, 2026-12-28: "Like i set rules in place and your constantly bypassing it". Every rule has a check that a release
cannot pass while it breaks the rule, or says here why no check can see it.

| Rule | Checked by |
| --- | --- |
| 1 Each language has its own version | `tests/person_rules.mjs`: English never speaks of Vietnamese; an English fact has two English sources |
| 2 Memory tips adapted to each language | `tests/person_rules.mjs`: no Vietnamese tip whose trick needs an English phrase or abbreviation. A tip on where a name comes from may name the foreign word. Whether a tip is a good one is for the reader (rule 4) |
| 3 Languages never mixed | `tests/person_rules.mjs` (every text), iPad `language`, `latin` |
| 4 Every new text is read | `tools/wording/check.mjs`, `tools/wording/pass.mjs` (iPad `names`) |
| 5 Two sources, disputed facts hidden | `tests/person_rules.mjs` |
| 6 Teeth, capitals, "còn gọi" | `tests/person_rules.mjs`, `tools/caps/check.mjs`, iPad `names`, `askedas` |
| 7 Textbook grouping, no new regions | iPad `textbook`, `order`, `scope` |
| 8 Parts ship complete, both sides | `tools/layer_check.py`, iPad `mirror`, `reach`, `relations` |
| 9 Nothing stands in something else | `tools/motions/rest_check.py` (soft parts in bones, at rest), `clip_check.py` (bones, during a Play), iPad `nosheath`. Soft parts in one another: not checked |
| 10 A landmark a card names is on the model | `tests/person_rules.mjs` |
| 11 A Play shows the primary movement, all layers go along | `tests/person_rules.mjs` (one movement), `range_check.py`, iPad `layersmove`, `playview`, `playsolid`. Which movement is the primary one: by the textbook, not by a check |
| 12 Green cartilage, colours apart, highlight seen | `tests/person_rules.mjs`, `tests/tissue_colours.mjs`, iPad `picked` |
| 13 Picking changes no other part | iPad `rules` (views and every inside view) |
| 14 Only this, Reset, far lines | iPad `onlythis`, `onlythiselse`, `resetall`, `farlines` |
| 15 The view is kept, the turning point follows | iPad `keepview`, `inview`, `keepangle`, `zoomkeep`; turning point: `rules` |
| 16 Spread | iPad `spread`, `spreadmix`, `spreadone`, `spreadturn` ... |
| 17 Short names | `tests/region_names.mjs` (iPad `order`), iPad `fit` |
| 18 60 fps | iPad `perf`, `perfbig`, `holds` |
| 19 Notes are safe | iPad `notes`, `onecard`, the notes gates of tests/ipad/README.md |
| 21 Real question types, landmarks not written | `tests/person_rules.mjs` (runs `tools/written_answers/check.mjs`), iPad `review`, `exam` |
| 20 Pictures of everything, 22 no course questions | rules for the work, not for the app: no check |

`known.json` holds what broke a rule on the day it got its check. The list only gets shorter: a case that is not on it fails, and a case
on it that is right by now fails until it is taken off (`node tests/person_rules.mjs --trim`; "screen" by hand;
`python3 tools/motions/rest_check.py --trim` for `tools/motions/rest_known.json`). Never put a new case on it to get a release through:
repair the case. "fine" is for a case that was looked at and keeps the rule; write why in the commit.
