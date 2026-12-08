# 3D anatomy study page

This static site has a skull chapter and a right lower-limb chapter. Serve the `site` directory over HTTP and open `index.html`. The title button and the switch in the Parts drawer change chapter. `?section=skull` and `?section=lower_limb` open a specific chapter. The browser opens one model at a time and remembers the last chapter chosen and the last part selected in each. It opens at the chapter’s home angle.

The lower-limb chapter has 32 bones with three detail levels, a searchable regional tree, a bilingual Overview, and the faint mirror setting under Display. Choose Left or Right to place the faint comparison on that side and study the opposite leg. Its tree, bone descriptions, checked facts and tips come from the supplied content pack. The model’s credits are in its manifest.

New chapters are described in `js/sections.js`. The inner-line renderer allocates space for up to 51 parts per section. The lower limb uses 32. `test.html` runs the existing device benchmark.

## Skull controls

- **Top bar:** the views (Front, Back, Right, Left, Top, Below, Reset), the Display menu
  (colouring, outlines, background, credits) and the language switch.
- **Parts drawer:** the tab on the left shows how many parts are shown (51, or for example 3/51)
  and opens a search (names with or without accents, English names, tooth numbers) and the
  parts tree, with an eye for each part and group; the teeth are grouped by jaw and side.
- **Card:** a tap on a part opens its card: on the right on wide screens (it can be folded),
  as a bottom sheet with up to three heights when the screen is held upright. Its buttons:
  Hide, Only this, Spread apart and Show all.
- **Spread apart:** the parts that touch the selected part step back from it (4 to 10 mm),
  and what they would run into goes with them; the rest stays. A part standing in the
  selected part's way out is moved aside (for an upper tooth, the lower jaw with its teeth).
  While spread, round arrows
  let the selected part slide out along a rail (drag, or tap to step) and "Back in place"
  brings it home. Selecting a part spreads it automatically. Selecting another part adds to the
  spread, and Put back reassembles the model. The planning is in
  `js/spread.js` (solids of 2 mm cubes; nothing in it knows the region), the arrows in
  `js/rails.js`. What is special about a region is in `content/skull_spread.json`: the
  midline, the groups that move as one unit (a jaw with its teeth) and a part's own way out
  (a tooth's long axis). Without that file the general rules alone are used.
- **Look:** cel shading with outlines and thin inner lines (`js/inner-lines.js`, one extra
  draw call, from each detail level's own mesh). No dark tone in the hollows (`uCavShow` 0 in
  `js/cel-material.js`) and no baked crease shadow (`uAoShow` 0); 1 brings either back.
  Suture lines are drawn with `uSutRise` 0.6 at every level. The fallback look (`shader=toon`)
  draws no inner lines.
- **Ending a selection:** the card's X, Escape (one thing per press: the menu, the search
  text, the drawer, the card), Hide, or the eye of the selected part or its group. A tap on
  empty space changes nothing.
- **Address options:** `drawer=1` (or `panel=parts`), `menu=1`, `sheet=peek|half|tall`,
  `apart=1` with `select=PART`.
- **Stored on the device:** language, colouring, background, outlines, the memory tip left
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

**3D models** (`models/*.glb`) and the picture in `test-assets/` are derived from
[Z-Anatomy](https://z-anatomy.com), an open 3D atlas of anatomy shared under CC BY-SA 4.0,
which is built on the BodyParts3D data. The credit lines the licences ask for:

> "BodyParts3D, © The Database Center for Life Science licensed under CC Attribution-Share Alike 2.1 Japan"
>
> mixed and modified by 'Z-anatomy.com'
>
> "Z-Anatomy - The libre 3D atlas of anatomy - CC-BY-SA 4.0"

What was changed here: only the skull was taken (22 bones, the hyoid and 28 teeth); the model was
simplified into three detail levels, small faults in its surfaces were repaired and shading data was added.
These modified models and the picture are shared under the same licence,
[CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/).
Full credits, with links to the BodyParts3D terms and to Z-Anatomy's licence file, are in [credits.html](credits.html).

**Libraries** in `vendor/`: three.js and three-mesh-bvh, both under the MIT licence (texts in `licenses/`).

**Memory tips** in `content/` are drafts written for this project. They are not official course-book text.
