# 3D anatomy study page

This static site has a skull chapter and a right lower-limb chapter. Serve the `site` directory over HTTP and open `index.html`. A plain start opens the Study page (`js/home.js`), whose cards open the regions; the button at the head of the parts list changes the regions and layers shown. `?section=skull` and `?section=lower_limb` open a specific chapter. The browser opens one model at a time and remembers the last chapter chosen and the last part selected in each. It opens at the chapter’s home angle.

The lower-limb chapter has 32 bones with three detail levels, a searchable regional tree, and the faint mirror setting under Display. Choose Left or Right to place the faint comparison on that side and study the opposite leg. A bone's card shows its Overview and, under it, one of Landmarks, Relations and Notes. Its tree, bone descriptions, checked facts, tips and questions come from the content pack in `content/lower_limb/`. The model's credits are in its manifest and in [credits.html](credits.html).

## Release numbers

Releases are numbered MAJOR.MINOR.PATCH (from 9.0.0) and bumped only with `node tools/bump_version.mjs patch|minor|major`; the rules are in [VERSIONING.md](VERSIONING.md). The number shows at the foot of the Display menu.

## The page

- **Rail** (`nav#rail`, left edge; along the bottom on a phone): Study, Model, Notes, Review, Display, light or dark, language, reload, frames per second. The language opens a small menu; Display opens beside its button (colouring, outlines, light, dark or auto, credits, release number).
- **Study page** (`section#home`, `js/home.js`): today's review, the part looked at last, the numbers, and the regions with their layers.
- **Parts list** (`aside#parts-drawer`): beside the model when the screen lies on its side (it can be folded, `listFolded`), over it when upright. Its head opens the region picker; the layer switches stand under the search. With the list folded, the layers and a search button stand in the strip over the model (`header#topbar`).
- **Model**: the canvas fills the window and the panels lie over it. `updateInsets()` in `js/main.js` tells the viewer which part of the window is free (`viewer.setInsets`) and sets the widths the styles use (`--stage-l`, `--stage-r`, `--stage-b`, `--top-r`, `--drawer-w`, `--card-w`). The view buttons and the spread slider stand at its foot (`#stage-foot`).
- **Card** (`section#card`, `js/card.js`): a column at the right, or a sheet with three heights when upright. It steps through the parts of its group.
- **Review and mock exam**: a round of questions fills the screen, with the model in its own frame.
- **Colours**: `data-theme="dark|light"` on `<html>`; every colour of the page's own parts is a custom property at the head of `css/app.css`.
- Every label has to fit its box in Vietnamese and in English, without being cut or shrunk: `tests/ipad/fit_audit.mjs` measures it, the iPad check `fit` runs it.

## Adding a chapter

A chapter is data. `js/sections.js` has one object per chapter and the list `SECTIONS`; `createSection( id, options )` gives a new chapter the shared defaults. A new chapter needs its object in `SECTIONS`, its name under `section_<id>` in `js/i18n.js`, its id and name in the inline script of `index.html`, and `models/<id>/manifest.json` with its models `models/<id>/<id>_<level>.glb`; with only these it loads, shows a flat parts list and spreads. The rest is optional and named in its object: the tree, tips, cards, facts, landmarks and questions (`content/<id>/*.json`, `models/<id>/landmarks.json`), the spread rules (`content/<id>_spread.json`), and its features: the modules in `featureModules` (for example `feat_landmarks.js`, `feat_review.js`) are what loads them, and `caseModules` adds their self-test cases (the `features` list is a label only). Its model's screen-reader line is `model_label` in the manifest's `ui_text`; `modelStrings: true` instead lays the lower limb's own table over the shared words, so a third chapter needs its own `model_label`. Nothing checks yet that the names in the inline script of `index.html` match `i18n.js`. Its stored settings use the keys `<id>.detail`, `<id>.guard` and `<id>.risk`, and `<id>.review` when it has questions. The self-test checks that the inline script of `index.html` agrees with `sections.js`. `test.html` runs the device benchmark.

## Review (lower limb)

The Review button on the rail opens the questions on the bones and landmarks of the chapter; a dot on it shows when some are due again. A day's review asks at most 40 items due again, plus up to 10 new ones; when more than 40 were due at the start of the day, new items pause for that day. “Review this part” on a card asks the same kinds about that part only. The kinds:

- **Choice and fill in:** four answers to pick from, or a sentence with a blank. The blank is typed when it stands for a whole part, a main part of one (`js/main_parts.js`: the head, neck or shaft of a bone) or a number; any other landmark's name is picked from choices.
- **True or false:** a choice question with one proposed answer; True or False.
- **Choose all:** "choose every landmark on this bone" from six names; only names that do not give their bone away are offered, and the wrong ones are landmarks of other bones.
- **Name it:** a landmark is lit in orange on the model, or a bone is tinted blue, and its name is picked from four. With the `Gõ tên` / Type the name switch the name of a whole part or a main part is typed (tone marks are not needed); a landmark's name never is, because landmarks overlap. Meanwhile the landmark labels are hidden, and a bone asked by name is not selected, so neither the card nor the tree shows its name; while questions run the card is closed.
- **Tap it:** the name is given and the answer is a tap on the model. A tap is right on the landmark's painted area, or when the landmark nearest the tap is the one asked and the tap is within 8 mm of it. A landmark hidden by another bone is asked on its bone alone.

During a question the asked part is shown even if it was hidden, and the spread is off. When the review closes, the hidden parts, the spread, the selection and the camera come back as they were. Core asks only the main landmarks; Full detail asks them all. Progress is stored in the browser's own storage on this device (IndexedDB) and nothing is sent anywhere.

The review's own page also offers a timed mock exam (Thi thử) of 20, 40 or 60 questions, mixing every kind, one question per item, with 45 seconds a question (15, 30 or 45 minutes). Each answer shows at once whether it was right and the right answer, with the running score above the question (the daily review shows the same running score); Skip leaves a question unanswered, and Hand in (tapped twice) or the end of the time finishes it. The end shows the score and every miss or unanswered question with its answer. Answers are stored like review answers, so a miss comes back in the daily review; a skipped question stores nothing.

No question is answered by "Remembered" or "Not yet": every question in the review and the mock exam is one she answers. The true/false and choose-all questions are made on the device from the choice questions and the landmark cards (js/questions.js `derive`); they add no fact and no wording of their own.

## Skull controls

- **View buttons** (foot of the model): Front, Back, Right, Left, Top, Below, Reset.
- **Parts list:** its head shows how many parts are shown (51, or for example 3/51); below it a
  search (names with or without accents, English names, tooth numbers) and the parts tree, with
  an eye for each part and group; the teeth are grouped by jaw and side.
- **Card:** a tap on a part opens its card. Its buttons: Hide, Only this, Spread apart, Show all,
  See inside where the part has a cut view, and Review this part.
- **Spread apart:** the selected part stays where it is and everything around it opens up, whether one
  layer is on or all of them. Every part of its region goes away from it on its own line, the farther off
  it is the farther it goes (70 mm at most), and what belongs together goes as one (a jaw with its teeth,
  a hand). What then still stands in front of the selected part goes aside, bone, muscle or nerve, of any
  region; a region whose bones would end in the opened ones moves along in one piece, and the others stay
  where they are. After a turn of the model the parts in the way go aside for the new view, a second
  after the finger lifts. While spread, round arrows
  let the selected part slide out along a rail (drag, or tap to step) and "Back in place"
  brings it home. Selecting a part spreads it automatically. What was slid by hand stays where it was
  put when another part is selected, and Put back reassembles the model. The planning is in
  `js/spread.js` (`_front`; solids of 2 mm cubes; nothing in it knows the region) and runs beside the page
  (`js/spread_worker.js`), the arrows are in
  `js/rails.js`. What is special about a region is in `content/skull_spread.json`: the
  midline, the groups that move as one unit (a jaw with its teeth) and a part's own way out
  (a tooth's long axis). Without that file the general rules alone are used. A view of one layer that was
  stored with a note before 11.9.0 is drawn with the planner of then (`viewer.spreadThen`), so what was
  written on its picture stays on its part.
- **Look:** smooth light and shade on every layer (`uSmooth` 1 in `js/cel-material.js`; set per
  part in `js/viewer.js`) with outlines and thin inner lines (`js/inner-lines.js`, one extra
  draw call, from each detail level's own mesh). The cut views of "See inside" keep the flat
  cel tones, and `smooth=none` in the address shows them everywhere. No dark tone in the hollows
  (`uCavShow` 0) and no baked crease shadow (`uAoShow` 0); 1 brings either back.
  Suture lines are drawn with `uSutRise` 0.6 at every level. The fallback look (`shader=toon`)
  draws no inner lines. After a rebuild of a soft-tissue model run `tools/outward/turn.py` (turns
  surfaces that face inwards), after a rebuild of the skull `tools/suture_normals/build.py`.
- **Ending a selection:** the card's X, Escape (one thing per press: the menu, the search
  text, the drawer, the card), Hide, or the eye of the selected part or its group. A tap on
  empty space changes nothing.
- **Address options:** `drawer=1` (or `panel=parts`), `menu=1`, `sheet=peek|half|tall`,
  `apart=1` with `select=PART`.
- **Language at the start** (`js/page_lang.js`, one rule for `index.html`, `cai-dat.html`, `credits.html` and `test.html`):
  `lang=vi` or `lang=en` in the address, for that visit; else the language kept on the device; else English on a new
  device, and Vietnamese on one that already holds something of the app's (everyone who used it before new readers
  started in English). The answer is kept at once. The icon on an iPad's Home Screen has a storage of its own: added from
  a page in Vietnamese it starts in Vietnamese (`manifest.vi.webmanifest`, the same as `manifest.webmanifest` but for
  `start=vi`: change both). The English of the words in view before the code has loaded stands at the end of `index.html`.
- **Stored on the device:** language, colouring, light, dark or auto (`theme`, `themeMode`), outlines,
  whether the parts list is folded, the memory tip left
  open and the open groups of the parts tree (`skull.settings`, key `open` for the groups),
  plus the detail level the page settled on (`skull.detail`) and which detail levels worked
  (`skull.guard`).
- **A slow or broken connection:** if the page's code has not started after 60 seconds, or
  one of its code files or its list of parts did not arrive, the page says so in both languages and asks to check the
  connection and reload. If the model file is still loading 45 seconds after the code
  started, a notice in both languages says so until the model arrives. If the model file
  fails to download, a notice says so with a Try again button. A planned picture
  view was dropped.

Not yet checked on a real iPad (Safari): the upright tab text, the toolbar height, the
on-screen keyboard over the search, touch scrolling of the panels, and touches when the
iPad turns.

## Credits and licences

**3D models** (`models/*.glb` and `models/lower_limb/*.glb`) and the picture in `test-assets/` are derived from
[Z-Anatomy](https://z-anatomy.com), an open 3D atlas of anatomy shared under CC BY-SA 4.0,
which is built on the BodyParts3D data. The credit lines the licences ask for:

> "BodyParts3D, © The Database Center for Life Science licensed under CC Attribution-Share Alike 2.1 Japan"
>
> mixed and modified by 'Z-anatomy.com'
>
> "Z-Anatomy - The libre 3D atlas of anatomy - CC-BY-SA 4.0"

What was changed here: two parts were taken, the skull (22 bones, the hyoid and 28 teeth) and the
right lower limb (32 bones, with the hip bone); each was simplified into three detail levels, small faults in its
surfaces were repaired and shading data was added. The left leg is drawn from one more file,
`models/lower_limb/lower_limb_ghost.glb` (the right leg's low level in one piece), mirrored by the page as a faint copy.
These modified models and the picture are shared under the same licence,
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
A few small muscles that Z-Anatomy lacks (lumbricals of the foot, palmar interossei of the hand, intertransversarii of the
neck) come straight from BodyParts3D (`tools/muscles/missing_pieces.py`): "BodyParts3D, © The Database Center for Life
Science licensed under CC Attribution 4.0 International". The thumb's palmar interosseous and the neck's lowest pair (C7 to
T1), which no free model has, are this site's own work (same tool).
Psoas minor, articularis genus and palmaris brevis, which no free model has either, are shaped on the site's own bones from
published measurements (`tools/muscles/own_pieces.py`, which names the studies).
Full credits, with links to the BodyParts3D terms and to Z-Anatomy's licence file, are in [credits.html](credits.html).

**Libraries** in `vendor/`: three.js and three-mesh-bvh, both under the MIT licence (texts in `licenses/`).

**Memory tips** in `content/`: each tip says where it comes from (an international mnemonic, with a link to
where it was found; one adapted from it; what the name means; or a textbook comparison). They are not official
course-book text.
