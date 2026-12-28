# How nerves and vessels go with the bones (tools/follow)

A nerve or a vessel is a hose: it bends, but it does not get thicker or thinner. Until 10.4.2 the app moved each of its
points by itself, with the bones nearest to that point. The near and the far side of a tube then went different ways:
where a joint bends far the femoral vein swelled to a balloon, thin branches shrank to a thread, lines were folded back
on themselves, and a bone that only lay near (the ischium beside the vessels of the thigh) pulled on them.

Now every part brings its middle lines. The lines move, and every cross-section stays square on its line and keeps its
size (js/follow_tube.js, called from js/follow_shares.js). This folder works out how the lines go, writes it into the
models, and checks it.

## When to run it

After every new build of a nerve or vessel layer (a model that was built again has no middle lines, and check.py says
so), and when the muscles, content/joints.json, or how the app moves muscles (js/muscle_motion.js) have changed. When a
muscle only got another surface, and what runs beside it stayed where it is, `afloat.py` alone is enough (20 seconds).

A *set* is what lies in one bundle and is worked out together: `lower_limb` = the leg's vessels and nerves, `upper_limb`
= the arm's, `trunk` = the nerves between the ribs (SETS in lib.py: its layers, the view the muscles are recorded in, the
bones round it). The commands below are the leg's; for another set its name and its view take their places, for the trunk
`mix-vertebral_column-thorax-pelvis--bone-muscle` (under a minute each).

    PY=/tmp/bvenv/bin/python                                    # python with numpy and scipy
    $PY tools/follow/shares.py lower_limb stations              # the places along the lines
    python3 -m http.server 8765 &                               # the app, for the next step
    NODE_PATH=$(npm root -g) node tools/follow/record.mjs http://127.0.0.1:8765/ \
      mix-vertebral_column-thorax-pelvis-lower_limb--bone-muscle /tmp/follow_lower_limb
                                                                # what the muscles there do in every movement (2 minutes)
    OMP_NUM_THREADS=1 $PY tools/follow/shares.py lower_limb     # the shares, into the models of all three levels (2 minutes;
                                                                # works on all cores but one, FOLLOW_JOBS=n: on n)
    $PY tools/follow/check.py                                   # every set that is built; must end FOLLOW: PASS (1 minute)
    NODE_PATH=$(npm root -g) node tests/motion_width.mjs \
      "http://127.0.0.1:8765/?section=mix-pelvis-lower_limb--bone-nerve-vessel"         # MOTION WIDTH: PASS
    NODE_PATH=$(npm root -g) node tests/layers_move.mjs \
      "http://127.0.0.1:8765/?section=mix-pelvis-lower_limb--bone-muscle-ligament-nerve-vessel"   # LAYERS MOVE: PASS
    NODE_PATH=$(npm root -g) node tests/motion_afloat.mjs \
      "http://127.0.0.1:8765/?section=mix-pelvis-lower_limb--bone-muscle-nerve-vessel"            # MOTION AFLOAT: PASS (2 minutes)
    NODE_PATH=$(npm root -g) node tests/motion_even.mjs \
      "http://127.0.0.1:8765/?section=mix-pelvis-lower_limb--bone-muscle-nerve-vessel"            # MOTION EVEN: PASS (1 minute;
                                                                # for all sets at once: the view with every region, PART=1/3 to 3/3)

The middle lines come from the layers' own builds (`/tmp/<folder>_build/lines.json`, or `--lines <folder>=<its work
folder>`); without them the kept ones are used, so shares.py runs on a fresh copy of the repository too.
It stops when they are not the lines of the models as they are now: a work folder may hold those of another day, and
tools/sheets, which runs after this tool, lifts what lies on its straps. `carry.py REV <folder>` then takes the kept lines
along with what was moved since the version REV.
`--to <folder>` writes into copies of the models, for trying; `--dry` writes nothing.

## Files

- shares.py: the places along the lines, the bones that carry each of them, and their shares. How they are found is in
  its head; every setting stands beside what it is for.
- record.mjs: opens the app and writes down where the muscles' points beside the lines go in every movement. The app is
  asked, so nothing of how it moves muscles is written a second time here.
- carry.py: the kept lines go along with a model that another tool has moved.
- afloat.py: which stretches run under the skin, on which muscles, and which way is out there (shares.py runs it at its
  end). The app lifts them when these muscles swell (js/follow_afloat.js).
- check.py: the models hold the lines of `lines/`, all levels move alike, no branch comes off its trunk, no line leaves
  the bone it lies on, none folds back on itself. Needs nothing but the repository; part of the checks before a release.
- lib.py: the sets, model files in and out, the joints' turns, the hose reckoned as js/follow_tube.js does.
- pace.py: how fast the shares may change along a line, and which three bones each place keeps where more than three
  carry it (a small quadratic program a line; used by shares.py).
- crew.py: works out several lines at a time and comes to what one after the other would come to (used by shares.py).
- lines/: the middle lines the models' shares were worked out with (check.py reads them).

In a model file: `extras.follow` = the bones a part goes with; `extras.tube` = its middle lines (per line its number of
stations; per station its place, three bones and their shares, and how much of the short way it takes); `extras.past` =
the bones it only runs past, however near (`past` in lib.py; the app does not read it, tests/layers_move.mjs does);
`extras.tube.afloat` = what afloat.py says, in the numbering of that level's stations;
`_FOLLOW_AT` = the place of each point on those lines (the station before it, plus how far on to the next).

## What was learnt

- Shares for every point, however even, do not keep a tube round: the two sides of a thick tube are carried by different
  turns. The rings have to stand on a moved line.
- A line that is evened out over a long way (24 mm and more) sinks into the muscles at the groin and lies behind the
  thigh; one that follows its neighbours point by point folds where the muscles fold. About 8 mm (four radii of a thick
  tube) is where both are small.
- Near a bone a place turns round the joint with the bone; among muscles it goes the short way, as the muscles do.
  Turning everywhere lifted the vessels off the thigh, the short way everywhere drew them through the knee.
- A place held wholly to the bone it lies on, between two that are not, folds the line. It is held only as far as the
  test for it asks.
- Two toes lie against one another: a vessel between them that went with both hung in the air when they parted. A line
  goes with the toe it lies nearest to, all the way.
- The vein under the skin of the thigh lies against the spermatic cord, which does not carry it (`apart` in lib.py).
- Where little lies beside a line, that little still says more than the nearest bones: by its distance the thigh bone
  carried the vessels under the skin of the belly along, though the belly's wall stays.
- A Play bends several joints at once, and what one of them alone hardly shows adds up: with every joint tried alone the
  lines were whole, yet in the Play of the sartorius (hip and knee) the femoral vessels folded, and when the whole trunk
  bent the vessels under the skin of the belly curled. So every Play is tried too.
- In front of the belly a whole row of bones lies about equally far off, and a place keeps three of them only. When every
  place chose its own three, each change of them was a small step in the line. The lines that run together in the open now
  agree on three (the hip bone, the fourth lumbar vertebra, the eighth rib); it costs them about 1 mm.
- What a line takes over from the lines beside it has to be spread along it, or it has a notch where the other line comes
  to lie beside it.
- Far from the joint a hundredth of a share moves a line by millimetres, and by about that much the muscles beside it differ
  from place to place: the skin nerve at the back of the thigh ran in waves. The shares are ironed there (a steady change
  stays, a wave goes), not near the joint, where they have to change fast.
- A bone was left out from 15 cm on. Its share was a few hundredths there still, and the line had a step where it ended. It
  counts up to 30 cm now, and its share runs out by itself.

From the arm, whose lines pass from the neck and the chest over the shoulder blade to the hand:

- What the muscles beside a line say is not always where the line goes. `past` in lib.py: bones that have no part of a
  line however near they lie (the hanging arm lies against the ribs). `apart`: muscles that do not carry what runs beside
  them (pectoralis major, latissimus dorsi and serratus anterior are the walls of the armpit, and the vessels and nerves
  that run through it to the arm go with the humerus, not with the walls). `joins`: bones that lines pass between though
  no joint joins them (the shoulder blade glides on the ribs).
- How fast the shares may change goes with the shares themselves: below the shoulder the first half of the way from the
  shoulder blade to the humerus presses a line together when the arm is raised, the second half draws it out. A limit that
  holds for every stage of the change kept the vessels on the shoulder blade half way down the arm. So the limit is worked
  out for the shares as they are, again after every change.
- Lines that run on into one another are one line for this: in front of the elbow the change from the humerus to the
  radius takes 4 cm, and the radial nerve parts in two in the middle of it.
- Where more than three bones carry a line (rib, first thoracic vertebra, shoulder blade, humerus behind the collarbone),
  which three a place keeps is chosen for the whole line at once, and a bone that comes or goes grows from nothing.
- What ties two lines that run side by side is by how far the one had to leave its own shares. Drawn to the other's shares,
  the median nerve hung half way between its muscles and the veins in the fat of the armpit, 4 cm off.
- Between two bones that come together there may be no room: with the elbow bent, the front of the humerus and of the
  radius meet, and a nerve that lies on both would be folded up between them. It lifts off both, up to 18 mm in the middle.
  check.py tells this from a line that simply leaves its bone: there is no room where the line is pressed or drawn out as
  far as it may be all the way to where it goes with that bone. Such a place is not let go: it is drawn to its bone as near
  as the line may come.
- The limits are worked out for the shares as they are, and every line looks at the lines beside it, so one pass does not
  settle it. Each round tries every movement and tightens the limit where a line folded. The first three rounds move
  everything; from then on only what folds, is drawn out too far or is off its bone by check.py's own rule is touched, or
  a line that had become good is spoilt again by its neighbour. It ends when nothing of that is left, and the best round
  is kept.
- A line may only lie on a bone all the way if there is a way from that bone to the next one. Nothing joined the ulna to
  the wrist (no movement turns the one against the other by itself), so the back branch of the ulnar nerve went to the hand
  by way of the radius and hung 13 mm off the ulna when the forearm turned (`joins`: ulna to the bones beside it).
- A line has to stay on a bone that stands still as well. When the elbow bends the humerus does not move, and a radial nerve
  that left it for the forearm was not noticed as long as only the bones that move were asked about.
- Look at what the app does with the muscles before judging the lines: until PR 116 the biceps' tendon sheet stood still in
  every joint movement, and the vein in front of it was drawn in two.

What runs under the skin, on a muscle that swells:

- The bones cannot say how thick a muscle gets. Lines that went with the bones as they should lay 8 to 13 mm deep in the calf
  at the end of its own movement. So this part is done by the app, in every picture, when the muscles have their shape:
  it holds each stretch as far off the muscle's face as it was at rest.
- Which way is out, and what is under the skin at all, is worked out once, here. Sideways never works: in the groove between
  the two heads of the calf the swelling one pushed the vein into the other.
- What comes out from beneath a muscle or a strap goes back beneath it when that moves over it. The brachial vein came up
  through the bicipital aponeurosis at the bent elbow until every stretch that a muscle covers was left alone.
- A lifted line takes its branches along, and a lifted branch must not leave its trunk (12 mm at the elbow, in between).
- The muscle's own cross-section has to be looked at, not its nearest points: with these the tube sank into the groove or
  stood off it. A strip of five points side by side under every 5 mm of the line is enough, and takes a tenth of the time.
- A nerve in the hollow of the knee or in the groin sees the sky between the muscles at rest and is hidden among them when
  the joint is bent. That is so in the body too, and nothing is lifted out of a closed fold.
- Held at its end or half way a movement looked right, and on the way a vein twitched in about half of all movements, the
  small saphenous vein by 10 mm in the bending knee. Whatever counted or did not count did it: a part of the face up to
  5 mm along the line and no further, a strip that had slipped to the side, the far side of a fold from the moment it was
  over the line, a muscle only once it had begun to change its shape. Each of these now counts by degrees, and
  tests/motion_even.mjs goes through every movement in small steps.

## What it does not see

- shares.py tries every movement and every Play at its end only (a Play that does not start from rest at its start too).
  check.py holds them at a quarter, half and three quarters of the way as well.
- Where the muscles go is recorded for every joint alone. In a Play the lines are asked whether they stay whole and on
  their bones, not how far they lie from the muscles then.
- In the fold behind the bent knee and in the groin the muscles themselves fold into one another. The lines there may not
  fold back, so they lie up to 1.5 cm deeper than the muscles beside them.
- Where a line runs is not judged here (tools/vessels/planes.py does that): a line that lies beside the wrong toe goes
  with the wrong toe.
