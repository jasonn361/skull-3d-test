# iPad release tests

Automatic checks that tap through the app the way a student does on an iPad, so nobody has to
test by hand. They open the app in a headless Chromium at iPad size (portrait 810x1080 and
landscape 1080x810), with touch only, and go through:

| check | what it does |
|---|---|
| `boot` | the app opens, the model is drawn, no errors or missing files |
| `view3d` | a finger drag turns the model, a flick keeps it gliding and it comes to rest, a view button turns it |
| `card` | a tap on a bone opens its card, every tab shows something, X closes it; the data first: every source, card and fact is listed once, and every source that a card cites is listed (`tools/sources/check.mjs`, 1 s, also runs by itself) |
| `notes` | a new lined page is saved the moment it opens; finger drawing is saved; a sticky note is added and saved; the scroll handle and one-finger scrolling move the page; after a reload every page, stroke and sticky note is still there; a note pinned to a bone of the wrist or the hand before these were set right (2026-12-23) stays on its bone (`tests/places.mjs`, less than a second, also runs by itself) |
| `notesbar` | the note page's bar in each 3D mode (3D off, the small window dragged under the menus, split, full screen): every menu, strip and panel is opened by a real tap (the 3D menu by a hold) and must lie on top at every point, also with the text row showing; in full screen the tools, finger drawing, the menus and the 3D button answer, Add and the eraser's "Clear page" are dimmed, Undo and Redo show on the 3D at once, Escape closes a menu, then the full screen, never the page; after leaving and a reload every stroke and page is still there |
| `picroom` | a new picture on a note page lies on free paper: with writing in the middle of the page a stroke on the split 3D, the small window's camera and a photo each bring a picture that covers nothing (a new sticky note and a new checklist cover nothing either), and an empty page still gets it in the middle; a picture dragged over writing, then moved, made smaller, turned and deleted takes only what was drawn on it, the writing that was there first stays exactly as it was, and Undo puts everything back; a page written full takes no picture: the stroke stays on the 3D, a Vietnamese message says why and its button brings a new page that takes the stroke; after a reload every page, stroke and picture is still there (the search for the free place itself: `node tests/page_room.mjs`) |
| `layernotes` | a page and a typed note on a nerve open from My notes while the nerves are off: the view comes up with that layer switched on, the layers that were on stay on, and the nerve is the part chosen when the page closes |
| `fillin` | a fill-in (label) page makes all its figure pages at once, no "Next figures" button, Show answers works; the page's bar counts all of them; a finger's tap up to 19 px beside a number on a figure is the number's, with finger drawing on and off, while a line of the finger or the Pencil begun there is drawn and a scroll may begin on a number |
| `review` | the daily review is answered to the end (every question type, including tap-it) and returns to the dashboard; no "Remembered / Not yet" |
| `exam` | in the mock exam a tap on the model does not open a part card, nothing covers the answers, handing in shows the result |
| `answers` | after a test every question is listed with its own right answer, in words: the data of every view in both languages (`tools/right_answers/check.mjs`, 5 s, also runs by itself), then on the screen the list of misses and the same test opened again from the dashboard (portrait) |
| `onecard` | two landmark cards for one place became one (`content/renames.json`, the outer angle of the scapula): a marked page with a 3D picture, label pages, review answers and a test, made by hand and stored under the id of the card that went, all stand on the card that stays, together with what was made there: the pages open as they were, their pictures and numbers show the place, the review counts both cards' answers, the tests open again in words, and no stored record is changed (portrait) |
| `everyside` | a "tap it" answer is right anywhere in the asked landmark's painted area on every bone it lies on, left and right (pelvis, skull, ribs with muscles and ligaments) |
| `reach` | every part of every layer comes up in the daily review, at the day's pace, and can be practised: the data of every view, a month lived through in every region (`tools/review_reach/check.mjs`, 40 s, also runs by itself), then on the screen in both languages the practice list under its layer headings, one muscle studied to the end, its answers kept, and the "Why not" lines of a wrong bone (portrait) |
| `language` | the English view has no Vietnamese text (main view, every card tab, review dashboard) and switching back gives the Vietnamese view |
| `cardtext` | the upright part card (portrait): its text shows under the tabs and its buttons scroll into reach; a tab, a landmark low in the list and another part, opened from low in the card, each start at their first line, and "‹ Mốc" goes back to the same place of the list |
| `readable` | every text can be read in the Light and in the Dark setting: the Home Screen hint card in each of its forms, the first hint, messages, the new version message and the main screens (region picker, Display menu, parts list, part card and its tabs, note page and its menus, My notes, review and a question); each text's colour is measured against what is painted behind it and must reach 4.3:1, or 2.9:1 for large text (portrait) |
| `flaky` | a server error (HTTP 503) on one file: passing errors are asked again and everything loads; a layer whose files stay missing (the larynx cartilages, the leg's muscles) is left out, the rest works, and a note in the page's language names the layer with a "Try again" (portrait) |
| `regions` | the parts list of every view (every choice of regions with every choice of layers) has its headings and does not fall back to plain groups (`tests/parts_trees.mjs`, 1 s, also runs by itself); every ready region opens with its model and no errors (portrait) |
| `search` | the parts search finds short names: with only the leg's bones shown, "acl" lists the anterior cruciate ligament under "In other layers" and a tap opens the ligaments with it selected, a bone hidden before still hidden; "pcl" and "dcct" find one part each and a text that fits nothing says so; from the skull, "acl" is listed under "In other regions" in the page's language only, and "tmj" finds the joint; "mcl" on the Vietnamese page (the tibial collateral ligament, and the first letters of mấu chuyển lớn and mào củ lớn) finds both with the ligament first: before the parts list when its layer or region is off (a tap opens it), as the list's first row when the view holds it; a text typed with the list scrolled down shows what it finds from the first row; the content check `tools/search/check.mjs` passes |
| `relations` | the rows of the Relations tab (portrait): the data of every pack (`tools/relations/check.mjs`), then one tap on each kind of arrow: from the femur with only bones loaded no row says "Chưa có 3D"; to the hip bone and back; to the popliteal fossa, painted on the bone, its name and the way back in sight, and back to the row where it was; to the iliopsoas, a whole of two muscles in a layer that is not loaded; from an artery to a muscle that is switched off, which lists its nerve and its origins in another region though neither is loaded; from the sternocleidomastoid to the manubrium in another region, which lists the muscle too |
| `spreadearly` | a part picked before the page is ready, by the address (found by the search in another region, a link) or by a tap in the first seconds: the others go aside for it as soon as the page is ready, with one layer on and with several |
| `spreadmix` | several regions on (portrait): in the spread what hangs together goes together as it does in each region on its own (forearm and hand), a region that hides nothing of the selected part stays where it is, an arm or leg beside the selected part stays in one piece, no part stands in another one, the selected part is seen, a pick from the list keeps the angle of the view where the part shows from it and turns to a part that is hidden there (one region alone turns to the part), and the spread is kept, with a part selected or none, when regions or layers are added or taken away (with a layer added the arm opens up around the humerus: the hand a little apart from the forearm, no part far off, none see-through) |
| `spreadtrunk` | the thorax with every layer on (portrait), one world for the spread: for a selected bone, muscle, ligament or nerve, from three sides, it stays put and is seen, the chest opens up around it (at least four parts in five move, by about the opening's 70 mm and no more), no part flies off, what belongs together goes as one, no two parts are left inside each other; three real picks as drawn, with no layer see-through; and the page is not held while a broad muscle's spread is worked out |
| `spreadall` | the whole body with every layer on (portrait), one world for the spread: for parts of every region and layer, from the view's own side and the front, the selected part stays put and is seen, its own region opens up around it, a part of another region goes only when it stands in front of the selected part or with a bone that goes; a region goes along, whole and one way, only when its bones would end in the opened ones or in the bone it hangs on, and as one piece where a bone in the way could only be drawn out through its others (the head lifts off the top vertebra); no bones of two regions are left standing in each other, one that would be a little in another gives way by itself (24 mm at most); a tooth comes out of its jaw along its root; nothing that goes ends in the selected part, what belongs together goes as one, no part flies off and no two are left inside each other; four real picks from the list as drawn (an upper tooth: the lower jaw drops; a rib, a muscle, a nerve), with no layer see-through |
| `spreadone` | (portrait) views of one layer, every region's bones, the whole skeleton and a leg's muscles, ligaments and vessels: the same spread as with every layer on (`tests/ipad/spread_fn.mjs` measures both), no bones left in each other, a row of vertebrae stays in line, a finger around the bone picked in it goes in the pieces that still hang together; a view stored with a note before that has its parts where they stood then, also when its picture is drawn again |
| `spreadhand` | (portrait) the whole body with every layer on: a part slid by hand along its rail stays where it was put when other parts are picked after it; such a pick does not hold the page, the new part goes to its place (or as near as it is free of the slid one) and the others open up around it; picked again the slid part stands as it was left, and sent back as if it had never been moved; what belongs to a part goes along with it (a lower jaw's teeth, the ear bones in a temporal bone), and no other bone ends in the one that was moved |
| `spreadshow` | (portrait) the whole body with every layer on: with a part picked and spread around, a layer turned on and "Show all" leave it in sight (what comes goes aside at once, without a turn); after a slide by hand the spread of a part picked later still follows a turn (with only the bones on too), and the slid part stays where it was put |
| `spreadscale` | (portrait) with the spread slider at ×2, the whole body with every layer on and the arm's bones alone: at each pick, at the next one and at "Put back" every part sets off from where it stands (none jumps); what was slid by hand stays where it was put, at later picks and when the slider moves; closing the card moves nothing |
| `spreadbeside` | (portrait) the whole body with every layer on: the spread's plans and solids are made by a worker beside the page (js/spread_worker.js); after picks, turns, a slide by hand, parts hidden and the view turned meanwhile, and with bones and muscles off, the parts stand where the page's own plans (`?plans=main`) put them; without a worker (`?plans=broken`) the page does it by itself; no turn of the spread's work holds the page |
| `pickside` | (portrait) a part picked from the list is looked at from a side it can be seen from: kneecap, patellar ligament and shin muscles from the front, also with the left side studied, the arm's and the head's muscles; in the skull the usual side stays where it shows the part well, and in every view for what lies deep (inside the voice box, the ear bones, under the thigh's and the forearm's muscles); with only the leg's ligaments on the femur from the front (two sides show as much of it), and the transversus thoracis of both sides from behind; and over every third part of the leg, arm and head |
| `pickturn` | (portrait) the whole body with every layer on: a part picked from the list turns the view only when it is hidden from where one looks (a back muscle picked from in front, the breastbone from behind), to a side that shows it; its outline is drawn first, then the view goes, then the parts make way for the new side; a hand on the model, another pick, a view button or letting go right after the pick calls the turn off; framed again it keeps its angle |
| `spreadturn` | (portrait) the whole body with every layer on: after a turn the parts in the way go aside once, a second after the last finger lifts (a slow turn, a flick, three turns one after the other, a finger put back on the model, a view button), when the view stands still to the eye and by the plan for that view; turned there and back within the second nothing moves; a second turn while the parts are on their way makes no part jump or run back and forth; turned right after a pick the parts spread at once and go on once more after the turn; put back or played within the second, nothing spreads any more; nothing is drawn at rest |
| `jointmuscles` | (portrait) a joint's movement has its muscles in views with one, two and three motion files (the leg, the skull, thorax + pelvis, skull + spine): the joints know all that each file says of its muscles (their movements, whom they help, the bones that carry them, what they pull on), a muscle turns red with a movement it makes and is plain again after, the shoulder's button turns the deltoid and the supraspinatus red and the arm's own muscles go up with the arm, and nothing is asked for under an address that does not exist |
| `jointbuttons` | (portrait, about a minute) the buttons on the joints' cards, pressed one after the other (all of the arm and the leg, every sixth of the trunk and of the neck and head): every shown muscle, tendon sheet and cartilage goes with its bones: its painted ends stay on them within 5 mm, no point stays where it is while the bones round it go, none goes astray; the nose and the ears go with the head, in the muscles' own Plays too. The page function is `joints_fn.mjs` (what is measured, the limits, and `KNOWN`: what stays behind today and is being repaired); all 581 buttons: `tests/joint_buttons.mjs` |
| `playview` | (portrait) Play turns the view only when its muscle is hidden from where one looks (the calf from in front, the biceps from behind); else the angle stays, also after a turn by hand. What hides a deep muscle goes see-through while it plays and comes back, the landmark colours step back and return, and what the person hid, the layers and the switches stay as they are. A group's card plays the movement its muscles share. When the back bends both arms go along |
| `playtap` | (portrait) a tap on Play: with the card open for a moment the side to look from is known by then; tapped at once it is looked for after the tap, a little between pictures, and the same side is found; a hand on the model calls the look off and what covers the muscle goes see-through all the same; nothing of it is left with the card closed |
| `playchip` | (portrait) the arm's Plays are put together by the graphics chip (`js/play_poses.js`): made ready while the card is open and the page rests, with nothing drawn or moved for it; then every picture comes from the chip with little sent to it, no program made and few draws; paused, at any place of the slider and with the slider pulled from one end to the other and back at once it is the picture that the engine's own points give, in both themes; with the card closed every part lies exactly as before |
| `playsolid` | (portrait) every Play of every muscle and group, from the view it opens in: only what hides a deep muscle goes see-through, never a muscle that takes part, a tendon or a bone the muscle is fastened to, and nothing when the muscle can be seen; no tendon in the picture is lost to it; "Show only affected muscles" leaves their tendons; the calcaneal tendon, the iliotibial tract, the epicranial aponeurosis and the linea alba stay in sight all along (measured on the picture) |
| `nosheath` | (portrait, both languages) the sheath of the rectus abdominis is not drawn: nothing but the pyramidalis stands in front of the rectus abdominis with nothing picked, with each flat belly muscle picked and playing, in its own Play and in the group's; the model, the list of parts and the bar hold nothing of the sheath; no question asks for it; its names stay for the notes made on it (it runs `rectus_fn.mjs` on the page) |
| `seenasked` | every question that highlights a part or a group ("which part is highlighted?"), in every region with all its layers and in every cut view: at least 250 CSS px2 of it is marked where no bar or panel lies over it, and at least a quarter of its shape, whatever covers it; the same for the leg's ligaments and nerves with their layer switched off, and once through the review itself; a part that a question names ("which bone does the sartorius insert on?") stands in view, whatever the question before left, and so does every part looked at after a test or from the dashboard's lists; a test marks "the highlighted tooth" whose number it asks (portrait, about 5 minutes; it runs `seen_fn.mjs` on the page) |
| `seenplace` | the same for every question that highlights a landmark: at least 200 CSS px2 of its paint in sight (portrait, about 6 minutes) |
| `perf` | the style files hold no rule that is dear in Safari, and every rule that reads an edge of the stage can (`tests/style_rules.mjs`, also runs by itself); leg + pelvis with bones and muscles (portrait): nothing drawn and a quiet page at rest (what stands there is the finished picture, the fine lines laid on the bones), one sharp picture size while turning and sliding (2x screen), a muscle's outline drawn within 900 ms of a tap, a frame of muscle motion under 10 ms of work, a spread slider move under 8 ms; the outlines' pass drawn only on the squares a line can reach gives the same picture to the pixel as on the whole screen, at two poses of a Play and after it |
| `home` | a plain start opens the Study page ("Học"); the regions and layers chosen there open the model; "continue" goes back to the part last studied |
| `looks` | light and dark: the look follows the device until one is chosen, and the choice is kept |
| `menus` | the menus grow out of their button and fade away, on the note page too, and cost the 3D view nothing |
| `rail` | a note page beside the rail: every place on the rail leaves it, and what was drawn stays |
| `mynotes` | "My notes" stands in the card's place and gives it back |
| `standwhole` | A model that stood whole on the screen stands whole beside the review's dashboard and My notes too, and goes back when they close |
| `besidelist` | upright, with the parts list open over the model: a muscle found in a layer that was off stands in the middle of the area beside the list, and stays where it is when a layer is added from the list |
| `round` | a round of questions fills the screen; leaving it goes back to where it was started |
| `answered` | one question of every sort answered, on an iPad and at three phone sizes: no line of the question is cut in half by the edge it goes under, the answer stands clear of the foot, "Next" is in view |
| `soon` | the notes' and the review's code held back: Notes and Review stand on the rail, the sections and "Review this part" on the card from the first moment; a tap that comes too early shows and is carried out when they are ready, a tap somewhere else lets go of it, an opened section waits and is filled in, and nothing has moved when the real buttons are there; the Home Screen hint stands clear of the spread's slider, which comes and goes |
| `musclecard` | a muscle's card: Play can be tapped without scrolling, the button keeps its width while it plays; each fact stands under its label in a table and no label is said twice (muscles and ligaments, both languages) |
| `phone` | a phone, upright (390x844) and on its side (844x390), by real taps: list, card, layers, look, language, turning it; the model is drawn up to the top edge |
| `firstlang` | (portrait, about 1 minute) the language at the start, on all four pages: a new device has English from the first paint on, with the words on the buttons before any code has come, and on its second visit too; a device that holds one thing of the app's and no language stays in Vietnamese and keeps that beside what it had; a kept language, the language menu, a link with `lang=`; the self-test keeps nothing; the manifest an iPad's Home Screen icon is made from |
| `fit` | every label fits its box in Vietnamese and in English, nothing lies over anything else, each highlight is as large as its box (measured by `fit_audit.mjs`), on an iPad and a phone |
| `tapfirst` | (portrait) a tap on the model draws its highlight first: the frame with it comes before the page is told of the pick, the card has its turn then and the parts list the one after the next frame; the tap's own late mouse events reach the model, not a button that came under the finger; a finger set down or a key right after tells the page first, and a pick by the list or the app is told at once. The graphics chip's programs (`js/ahead.js`): every one a first tap needs is made while the app is left alone after it opened, none at the tap, at picks of bones with drawn lines, at a layer switched off and on, or at "Only this"; then nothing is drawn any more. While a finger rests on a part its spread is worked out ahead (`viewer.tapAhead`), dropped when the finger turns the model instead, and a tap then spreads the parts exactly as a pick by the page does |
| `holds` | (portrait, about 2 minutes, alone on the machine; for both engines) the whole body with every layer: the parts list opened, a word typed in its search with the Home Screen tip still there, the list closed, the first tap on a part, the next part, "Only this", all shown again, a turn and two Plays: the page's own work never lets a finger wait for more than 0.3 s (`longestHold` in `lib.mjs`; the drawing is left out, an iPad's graphics chip does it). In Safari's engine the search held the page for 25 seconds in 11.7.1, with every check passed; since 11.9.4 the longest of these is 0.07 |
| `together` | (portrait, about 2 minutes) the parts that look alike are drawn together (`js/together.js`): the leg with every layer at rest, with a muscle picked and spread, turned, with "Only this", Colour by bone, the other theme, without outlines, during a Play and after it: the same picture to the pixel as with every part drawn on its own (`together_fn.mjs`; pixels where two parts share a surface are counted apart: there the order of drawing decides), in a few draws; no program made at any of these; nothing "flat" in a shader and no corner written twice (iPads are slow at both and this browser does not show it); nothing drawn at rest; the drawing lost and given back; and every part on its own again should it fail |
| `lighter` | leg and pelvis with every layer: while the page rests, lighter lists of corners are made for the parts (nothing is drawn for them, little of the page's time); a turn with the finger is drawn with fewer triangles, the finished picture with all of them and the same as with every part on its own; a slow turn's picture beside the finished one: hardly a pixel is off; without the worker every picture is made of the full lists |
| `seamless` | a layer turned on while the model is in use: nothing covers it, it turns and can be tapped while the files come, the layer's button fills and keeps its size; pressed again it is called off; a file that cannot be had leaves a word and the model; then the page changes once, with the old picture held until the new one stands: the same part picked, the camera, the spread and the landmarks where they were |
| `onesize` | (portrait, about 1 minute) the canvas keeps its size: through two turns with the finger, drawn smaller than the picture at rest, nobody sets it, and there is memory for two pictures at most (`js/picture.js`); the sharp picture is to the pixel the one that the browser's own memory gives (`own=0`), the smaller one is stretched over the canvas as the browser stretches it, also after the drawing was lost and given back; nothing is drawn at rest |
| `perfbig` | the whole body with every layer (portrait): a quiet page soon after opening, light frames, the outlines' picture drawn in one go, a pick and its spread without a long stop; the outlines' pass drawn only on the squares a line can reach (`js/ink-mask.js`; its own test `node tests/ink_mask.mjs`, 2 s, no browser) gives the same picture to the pixel as on the whole screen, from three sides and with a part picked and spread, and takes under 60 % of the screen; every part's fine lines lie on that part, and no shader asks for more than any device has (256 uniform vectors; in every check a shader above an iPad's 1024 fails, as it does there) |
| `selftime` | (portrait, about 3 minutes) the app finds its own limits. The size of the moving picture (`js/movesize.js`; its rules are tested on made-up devices by `node tests/move_size.mjs`, 2 s, no browser): slow frames make it smaller on a 2x screen, never under 1x, sharp at rest; what a visit learned is stored at rest under the view's own name and the next visit begins there; a stored "a smaller picture buys nothing here" keeps the picture sharp while it turns; a malformed store counts as nothing; a Play's frames are judged on their own (the viewer tells them by the new set of parts `MuscleMotion.set` makes for every pose), a Play that stands still and is turned by hand is plain turning. The frame timed while the page is left alone (`js/selftime.js`): never in a browser that draws in software (this one: nothing drawn, nothing stored); forced with `selftime=1` every stage gets its number, the view is left as it was to the pixel, the numbers are on the device, nothing shows, a second visit does not time again, a touch in the middle stops it and it ends at the next rest; a frame over 150 ms ends it, once it is known that drawing the parts together is not the reason. A device that is slower at drawing the parts together (`js/together.js`; made so here) goes back to one by one by itself, the picture the same to the pixel, and stays so until the app's next version; so does one that makes another picture of them (here with half of every part missing) |
| `listlayers` | the parts list holds only what is on: with the leg's muscles switched off no muscle, no heading and no count of them is left, with every layer off a line says why the list is empty, and all on again gives the same list with what was open still open; a part, a landmark or a joint of a layer that is off is found under "Ở lớp khác", and a tap turns that layer on without loading the page again; a region hidden by its eye while a layer is off has that layer's parts hidden too when it comes back; a scrolled list keeps its place, also without the browser's own scroll anchoring; the skull opened with its bones off lists no bones or teeth and finds a side by its name and a tooth by its number; the teeth's own switch; a hip bone in the pelvis, every vertebra by "đốt sống", places that share a name each with their vertebra or tooth, and the muscles of a group by its name; and a region taken away in the picker leaves the list (from the skull on portrait only) |
| `showmark` | "Show on model" on a landmark's card, tapped after the model was turned away, brings the landmark into the free part of the picture, large enough and not hidden: the four curves of the spine, alone and with every region on, joints after other parts were picked and spread, small places of the ribs and at the ends of the leg's bones; also from a card opened while another landmark was shown alone, after a covered landmark's bone was shown alone, after a review, with a layer turned on over an open joint, and when the iPad is turned, also with a note page open |
| `keepview` | a region or a layer added or taken away keeps the angle, the zoom, the selected part and what is hidden (portrait) |
| `inview` | after a change to other regions something of the model is always in the picture (portrait) |
| `layersmove` | in a muscle's Play the ligaments and nerves at the moving bones go along with them; without the bones layer every part moves just as far as with it, and the other limb stays still (portrait) |
| `zoomout` | the whole body, skull + arm and the leg open with the whole model in the picture and the button for the front shows it whole; two fingers zoom out until the whole model is in the free part of the screen, also with a part picked at either end of it (the pick itself stays near) and with the parts spread as far as the slider goes; with a part picked the button for the front looks at the part from as near as the pick |
| `zoomkeep` | a leg looked at from as far as it goes with a toe picked: the zoom stays when the card is closed and when a layer is added, and a view stored on a note page comes back from as far away; the iPad turned behind an open note page: the part shown alone fills the picture when the page is closed |
| `keepangle` | "Show all" after "Only this" keeps the angle the model was turned to (portrait) |
| `outlinesoff` | with Outlines off nothing has a black line, the selected part included, and the blue edge of the highlight is as it was (measured on the picture): the skull, a part of every layer with two regions on, a Play half way; switched on again the black lines are back (portrait) |
| `outlinesreview` | the same for the part a review question marks (bone, muscle, ligament, nerve) and in a cut view, whose borrowed note picture gives it its blue line back (portrait) |
| `cartfade` | while a bone's landmarks are coloured the joint cartilage on it is see-through (on both sides where both are painted) and a tap goes through it to the landmark; with nothing painted it is solid again (portrait) |
| `cartspread` | spread around a bone, a ligament and a sheet of cartilage in the arm and the chest: every piece of joint cartilage and its ink stand exactly where their own bone went, also at each step of the glide (with the slider at twice as far too) and on a level of detail that comes meanwhile; such a piece can be tapped where it stands; a picked sheet stays home; put back, every point is as before (portrait) |

Every check runs in a fresh tab with empty storage, so nothing of anyone's notes is touched.

## Run

Needs Node 18+ and Playwright's Chromium (once: `cd tests/ipad && npm install && npx playwright install chromium`).

```
node tests/ipad/run.mjs                       # this repository's root as the site
node tests/ipad/run.mjs --site path/to/site   # the folder about to be published
node tests/ipad/run.mjs --url https://…/      # an already-served site (e.g. the live app)
node tests/ipad/run.mjs --only notes,exam --orient portrait
node tests/ipad/run.mjs --only review,exam --section skull   # the card/review/exam checks on another region (default lower_limb)
node tests/ipad/run.mjs --skip momentum       # leave out the flick-glide check (a site without momentum yet)
node tests/ipad/run.mjs --browser webkit      # in Safari's engine, see below
```

Exit code `0` = all passed, `1` = something failed, `2` = the tests could not run. The last line
is `IPAD TESTS: PASS` or `IPAD TESTS: FAIL (n/m checks passed)`. The report goes to
`tests/ipad/results/<time>/` (or `--out DIR`): `report.md`, `report.json`, and `index.html` with
the pictures taken along the way.

Every check ends with two questions to each page it opened: no errors, and every class that stands for something shown or
hidden (`.card-head.no-step`, `.notice-on` ...) says what is so (`classesRight` in `lib.mjs`; why there are such classes:
`tests/style_rules.mjs`).

## In Safari's engine

Chrome's engine is what the tests run in unless told otherwise. An iPad has only one engine, Safari's (WebKit), in whatever
browser the app is opened, and some things go wrong or are slow in it alone: thirteen style rules cost 6 to 30 ms at every
small change of the page there until 11.9.1, a search in the parts list held it for 9 seconds and more, and no check saw it
(`tests/style_rules.mjs` keeps their kind out since). A canvas without samples of its own, as the app's is
(`js/picture.js`), shows its last drawing in a picture taken there only after one more: a check that reads the page's
picture draws twice.

```
tests/ipad/webkit.sh                                          # once per machine, some seconds: fetches the engine
node tests/ipad/run.mjs --browser webkit --only card,menus    # the same checks, with a real finger
node tests/ipad/safari.mjs --site DIR                         # the checks of a release, 3 at a time, about 10 minutes
node tests/ipad/safari.mjs --site DIR --all                   # every check that says something there, for the weekly sweep
```

It is Playwright's own build of WebKit for Linux. It shows errors, looks, layout and how long the page's own work takes as
on an iPad; it does not show the iPad's graphics chip (the 3D is drawn by the processor, as in Chrome's engine here), its
memory limit, or the app opened from the Home Screen icon.

**A loop in the page that waits.** What a check runs in the page is often one long loop that measures something in each round
and waits in between. When memory runs short, Safari throws the code it has compiled away in such a pause, and the loop goes
on with new code. Small functions made in a later round can then keep the values of an earlier one: `spreadall` failed there
in most runs (December 2026), because it measured the picks from the front with the eye of the side before. So the inside of
a loop that waits goes into a function of its own, called once in each round (`measure` in `spread_fn.mjs`). The app itself
has only short loops of that kind; plans of the spread whose code was thrown away in the middle came out right.

## As the publish gate

Before a release, run it on the exact folder that will be published and stop if it fails:

```
node tests/ipad/run.mjs --site <build>/site --out <build>/ipad-tests || exit 1
```

What a student has on the device must be the same after the release. Two gates open the build that is live and then
the new one at the same address (a folder with `old/` and `new/`, links are enough), and end with PASS or FAIL:

```
node tests/ipad/notes_gate.mjs ROOT              # the stored notes are the same, byte for byte
node tests/ipad/carry_gate.mjs ROOT [portrait]   # settings, note pages, review answers and the progress numbers are too,
                                                  # and the language of a device on which none was ever chosen
```

Where two landmark cards became one since the live build, `node tests/ipad/joined_gate.mjs ROOT` does what `onecard` does,
with everything made by hand on the older build, for a person who had the old card only and for one who had both.

Bump the release number first (`node tools/bump_version.mjs patch|minor|major`, see `VERSIONING.md`)
and check it with `node tools/bump_version.mjs --check`.

Notes are never lost by an update: put the live build in `ROOT/old` and the build about to be published in `ROOT/new`
(links are fine) and run `node tests/ipad/notes_gate.mjs ROOT`; its last line is `NOTES GATE: PASS` or `FAIL`. Pages made
by touch on the old build must be byte for byte the same after the new one has opened them. Pages whose picture lies over
writing that was there before it (put there by the old build, dragged there, and with some words recoloured afterwards)
are then changed on the new build: moved, made smaller, turned, deleted, each time undone, with every stroke accounted for.
Notes on a part that the model no longer draws (the sheath of the rectus abdominis: a typed note, a page with writing and a
3D picture, its label page and the label page of its group) stand under "Phần đã đổi" by the name they were made under,
and each page opens as it was made.

A machine without a GPU draws the 3D view with SwiftShader (the default flags). On a PC with a
GPU, `--gpu` uses it and is faster. The whole run takes about 8 minutes in the cloud.

## Audit tour (not a gate)

`node tests/ipad/tour.mjs [--site DIR | --url URL]` walks a whole study session (card tabs, notes
pages and menus, fill-in page, My notes, review dashboard tabs, a question, the mock exam and its
result) in Vietnamese and English, portrait and landscape, and saves `tour.html` with the two
languages side by side, plus `findings.md`: VI labels that wrap where EN fits, text cut off,
low contrast, small tap targets and Vietnamese left in the English view. It is the starting
point of the weekly bug sweep and of the audit after each major update.

## The page's own self-test

`?selftest=1&section=upper_limb` runs the app's built-in cases (10 to 40 minutes in the cloud; the title says
`SELFTEST DONE` or `FAIL`, the page lists what failed). `&stages=` runs only some of them: `layout,card` the page's frame (the
rail, the menus, the list and its search, the card's column and its sheet; 2 to 4 minutes), and `section`, `regions`,
`language`, `features` (landmarks, relations, review), `notes`, `parts` (the parts list) by themselves.

## Adding a check

Checks are in `checks.mjs` (those of the layout in `checks_layout.mjs`): an `id`, a `title` and `run( t )`, where `t.page` is the app,
`t.ok( pass, label, detail )` records a result, `t.shot( name )` saves a picture and
`t.open( query )` opens another fresh tab. Both are an iPad set to Vietnamese (`openApp`); `L.newIpad` is one that has never
seen the app and opens it in English. Helpers for touch gestures, picture comparison and the
notes store are in `lib.mjs`, and so are `setList`, `openRegions`, `pickRegions` and `setLanguage`: where the page keeps
its parts list, its region picker and its languages. A bare address opens the Study page; `?section=skull` the model.
