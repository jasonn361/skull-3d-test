# The reds of the muscles in "Colour by bone"

Muscles that touch never have the same red (`colours.json`, chosen from a preview by the person, 2026-12-22). The Natural look
has one red for all and is not touched by any of this.

After every build that adds, redraws or takes away muscles:

    python3 tools/muscle_colours/apply.py           # writes the "color" of the parts in models/*_muscles/manifest.json
    python3 tools/muscle_colours/apply.py --check   # before the release

(Python with numpy and scipy.) `tools/layer_check.py` also fails while a muscle has no red of its own or a build brought an old one back.

Where chance finds no way, `apply.py` looks for the least change exactly (`exact`, an integer programme): since the hand's and the
throat's small muscles are in, up to seven muscles touch each other, and each of the seven reds is needed there.

To share all of them out anew (only when `apply.py` says it finds no way; show the person pictures first):

    mkdir -p WORK/ids; python3 -m http.server 8123 &
    python3 tools/muscle_colours/contacts.py WORK/contacts.json                                      # which touch
    NODE_PATH=$(npm root -g) node tools/muscle_colours/seen_pictures.mjs WORK/ids                    # which are seen side by side
    python3 tools/muscle_colours/seen.py WORK                                                        # (numpy, pillow)
    python3 tools/muscle_colours/share_out.py WORK/contacts.json WORK/seen.json WORK/new.json

Seven reds are the fewest that keep every touching pair apart. Wider sets were tried and looked wrong: a brown belly, a pink
chest, an orange side.
