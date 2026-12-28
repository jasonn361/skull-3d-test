# Blood vessel layer (tools/vessels)

Arteries and veins as soft-tissue member regions (`<region>_vessels`, layer `vessel`, toggle "Mạch máu"), on the
shared tools (tools/muscles config LAYER=vessel, tools/soft_landmarks, tools/soft_questions, tools/layer_check.py).
The nerve layer (tools/nerves) is the model. Part ids `artery.<name>_r` / `vein.<name>_r`, cards `artery.<name>` /
`vein.<name>` of type `vessel`, groups `v_...`.

Source: Z-Anatomy Startup.blend, collection "5: Cardiovascular system" (bevelled curves: centre lines + radius).
Check each source object's course, not its label (leg.py notes the mislabelled ones). Groups, headings and names
follow VTT (lower limb: book pages 173 to 176), then the Y Hà Nội chapter; English and Latin from TA98.

Order: muscles, then nerves, then vessels. The vessels rest on the muscle and nerve models in the repo, so after a change
of either the whole list below runs again.

Rebuild (leg):

    /tmp/bvenv/bin/python -I tools/vessels/dump_za.py                      # Z-Anatomy curves -> /tmp/vessels_za_lines.json (bpy)
    LAYER=vessel REGION=lower_limb /tmp/bvenv/bin/python tools/vessels/build_paths.py
                                                                           # leg.py parts; sizes.py widths are written in first;
                                                                           # planes.py brings every line into its textbook layer
                                                                           # (about a minute; kept in WORK/settled.json);
                                                                           # clear.py lifts every line out of the bones;
                                                                           # built.py draws what the source lacks
    LAYER=vessel REGION=lower_limb /tmp/bvenv/bin/python tools/vessels/planes.py
                                                                           # the check: must end VESSEL LAYERS: PASS
    LAYER=vessel REGION=lower_limb NO_PREVIEW=1 sh tools/muscles/run_all.sh
    python3 tools/vessels/build_content.py leg                             # cards, facts, relations, tips, tree, registry, packs, sources
                                                                           # (only courses or sizes changed, off_ligaments.py:
                                                                           # `leg --manifest` writes the models' numbers into the
                                                                           # manifest and nothing else)
    LAYER=vessel REGION=lower_limb /tmp/bvenv/bin/python tools/vessels/check_links.py leg
    python3 -I tools/latin_names/match.py <ta98.sqlite> . && python3 -I tools/latin_names/build.py <ta98.sqlite>
    LAYER=vessel REGION=lower_limb /tmp/bvenv/bin/python tools/vessels/landmarks.py lower_limb_vessels
                                                                           # after build_content (it rewrites cards.json)
    python3 tools/soft_questions/build.py lower_limb_vessels
    python3 tools/relations/names.py && node tools/relations/across.mjs    # the rows on the cards of other packs and regions
    python3 tools/layer_check.py && node tools/relations/check.mjs

Then, always, tools/follow (its README has the commands): how the lines go with the bones when a joint moves. A model that
was built again has no middle lines, and its nerves and vessels swell and sag in every Play until shares.py has written
them (tools/follow/check.py must end FOLLOW: PASS). The leg's nerves and vessels are worked out together.

Files:
- leg.py: which source objects make each part (pieces "Obj#0,1", "Obj#0<Other", "Obj#0>Other", "a+b", "built:<id>").
- routes_leg.py: the course of every vessel that the source has in another layer than the books: way points read off cross
  sections of our own models (ROUTES), lines the source lacks (DRAWN), what may run through a muscle or a joint capsule
  (THROUGH), what runs over and under what (ORDER; 'but' names what a line "over everything" does not run on: the great
  saphenous vein and the cord that hangs in front of the thigh), where a vessel turns sharply by nature (BENDS), the
  textbook relations the check tests (BESIDE, ROWS) and what it accepts, with the reason (EXCEPT). A routes file may have
  a check(world, lines) of its own, which planes.py runs with the others: the leg's holds the deep arch of the sole where
  it was measured (ARCH: how far in front of the tarsometatarsal joints it crosses each metatarsal, and that it lies on
  the bones).
- planes.py: settles the lines along those routes, outside bones, nerves, other vessels, muscles and joint capsules, takes
  the sharp bends out that this leaves, and checks the result.
  The nerves use it too (LAYER=nerve, tools/nerves/routes_<region>.py). surf.py: the surfaces of our models it reads.
- tubes.py: the tubes round the lines, with a ring wherever a line has turned 12 degrees; `tubes.py WORK` makes them for finished
  lines (off_ligaments.py), then tools/muscles/run_all.sh builds the models: for a layer whose landmarks are painted again
  anyhow (the vessels). relay.py keeps the rings where they are and the painted areas with them (the nerves).
- relay.py: lays single parts of the finished layer on a new course, when a muscle near them was corrected afterwards and
  the rest of the layer still passes planes.py. Cross-sections, triangles and painted areas stay; its head has the commands.
- retube.py: builds the tubes of single parts of the finished layer again, for a line that became much longer or shorter, or
  that bends where its tube has no rings (the radial vessels in front of pronator teres). Its head has the steps after it.
- off_ligaments.py: brings the finished nerves or vessels out of ligaments and joint capsules that were laid anew or added
  after the layer was built: nerves first, then the vessels, each with relay.py and planes.py after it (its head has the
  commands). A line moves by no more than its tube stands in the ligament, runs out along itself, and comes no nearer to
  anything else than it was. Better than building the layer again: a full build of the arm is not a fixed point (the ulnar
  nerve comes to lie up to 5 mm elsewhere at the wrist). When a line comes out wrong, correct its way (DRAWN) and run it for
  that part alone (--again, --drawn): the way starts beside the ligament, not beneath it.
  A line that the source has in the wrong place altogether gets a way in ROUTES and is named with --led: it is laid along
  that way, and what leaves or joins it goes with it (the deep arch of the sole lay 15 mm too far back, and 16 lines with
  it). The lines are gone through in the order of the build, arteries first, the thicker first: a line keeps off those
  before it and off every thicker one, and the thinner ones after it give way to it; a led line holds its neighbours at
  the full distance only where its way moved it. At the end the ligament has the last word over a muscle: where a muscle
  lies right on a ligament, the line is left on the ligament (planes.py does not call that "deep in the muscle").
  How a tube may meet a ligament: beneath it, or on it with the ligament's edge under it, never in it. A region whose
  ligaments are finished says so with BANDS in its routes file: then planes.py holds every line against them. A row of
  BANDS gives, for a ligament where the nearest way out is the wrong side, the way out ({ligament: direction}, or
  {(line, ligament): direction} for one line alone): the common palmar digital arteries lie in front of the deep
  transverse metacarpal ligament, the intercapitular veins pass through its gaps to the back of the hand. A ligament with
  None has no outer side, the lines go round its edge: the nerves and vessels of the buttock leave the pelvis over the upper
  border of the sacrospinous ligament. A thin ligament has hardly a tube inside it, so planes.py also finds a line that goes
  straight through one ("runs through"). Ligaments of a neighbouring region stand in surf.py under near_ligaments.
- wall.py: the grooves under the ribs (vein, artery and nerve in them), the layers of the belly's wall, and on which side of
  each muscle a line runs. The intercostal nerves are laid with it; the intercostal vessels take theirs from it too.
- data_leg.py: names, còn gọi, groups (TREE), LINKS (branch_of / continuation_of / tributary_of), origin and function
  facts with two sources each, muscle supply, named branches (BRANCHES, BRANCH_FACTS), places on the course (COURSE,
  COURSE_FACTS), pulse points (CLINICAL), bone and space relations (RELATIONS), memory tips (tips()), SOURCES.
- sizes.py: measured diameters (SIZES by height, CAP for branch starts, REACH), keyed by the pieces of leg.py and
  written into the source lines before anything else reads them. A value is the mean of two measuring studies that
  were read; the file lists them, the entries that rest on one study, and the vessels checked and left alone.
- check_links.py: every LINKS pair really touches in the model.

Landmarks (landmarks.py; its docstring has the full rule), after the books' "nguyên ủy, đường đi, tận cùng":
- an artery is marked where it begins ("nguyên ủy"), a vein where it ends ("tận cùng"); veins whose fact says where
  they begin are marked there too; named branches are painted whole; COURSE rows are places the books name.
- a junction is found from the geometry, never from the direction a line was drawn in: the source draws some
  lines against the blood flow.
- of a plural part (digital arteries and veins), a line that does not join the vessel the card's fact names (the
  outer one of the little toe, which joins the arch) gets no mark.
- each record takes a point and a side from which no bone and no other vessel covers it (clear_side), and a
  palette colour that does not read as red on an artery or blue on a vein (TINTS).

Thickness: Z-Anatomy draws the femoral artery and vein at one width from groin to knee and starts every side branch
at the width of its parent (a 7 mm descending genicular artery). In-vivo studies give the inside of a vessel and
cadaver studies the outside; the two differ by about 0.5 mm in the leg, less than the studies differ from each other.
After any change to sizes.py run the whole list above: landmarks and questions sit on the tubes.

Rules that came from mistakes:
- a source line is not right because it lies near the right place: about 175 stretches of the leg's vessels and 53 of its
  nerves ran inside a muscle, on the wrong side of a membrane or in one another. Look at cross sections through our own
  muscles next to the book's description, write the relation into routes_<region>.py, and let the check hold it.
- never cite a page that was not read (a page behind a robot check is not read); DROPPED_SOURCES removes a record.
- shared JSON files keep the layout they have (build_content.py shared()).
- outlines of thin strands: js/edge-ink.js strand rule (see its header); no inner lines on vessel or nerve tubes.
