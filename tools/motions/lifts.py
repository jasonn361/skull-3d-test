"""Where a sheet gives way to the muscle under it: motions.json "lifts" (js/muscle_motion.js _giveWay).

A muscle and the sheet over it are carried by the same bones, but each point by the bones nearest to it, so in some movements
a thick muscle comes a millimetre or two out through the thin sheet that lies on it. Seen with tests/motion_through.mjs over
every Play and every joint's button of the leg, the arm and the head (2026-12-23): three places, all in the leg. In life the
sheet is what gives way. LIFTS: for a movement (its id in content/joints.json, so the joint's button has it too)

  part: the sheet; at: the middle of the place at rest; reach: how far from there nothing is left of it; by: how far and which
  way it is raised in the middle (all in metres); turn: the degrees of the joint at which it begins and at which it is whole

Numbers: as small as they can be with tests/motion_through.mjs clean at the full and the medium level.
usage: python3 tools/motions/lifts.py [--check]        (any time after the leg's builders)"""
import json, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
LIFTS = {
    'lower_limb_muscles': {
        # the thigh goes out: the gluteus medius over the greater trochanter through the iliotibial tract
        'hip_abduction': [dict(part='muscle.iliotibial_tract_r', at=(-.1535, .904, -.016), reach=.05, by=(-.0029, 0, 0), turn=(-14, -30))],
        # the thigh comes up: the adductor brevis through the adductor longus and the adductor magnus through the gracilis, seen from the middle
        'hip_flexion': [dict(part='muscle.adductor_longus_r', at=(-.049, .760, .027), reach=.045, by=(.0014, 0, 0), turn=(-36, -60)),
                        dict(part='muscle.gracilis_r', at=(-.020, .742, .018), reach=.035, by=(.0018, 0, 0), turn=(-40, -60))],
        # the foot points down before the tibialis anterior (and the long extensors) raise it: the soleus through the calcaneal tendon
        'ankle_dorsiflexion': [dict(part='muscle.calcaneal_tendon_r', at=(-.069, .1415, -.076), reach=.035, by=(0, 0, -.0016), turn=(4, 25))],
    },
}


def entries(places):
    return {m: [{'part': q['part'], 'at': list(q['at']), 'reach': q['reach'], 'by': list(q['by']), 'from': q['turn'][0], 'to': q['turn'][1]} for q in l] for m, l in places.items()}


def main():
    wrong = 0
    for layer, places in LIFTS.items():
        p = os.path.join(ROOT, 'content', layer, 'motions.json')
        d = json.load(open(p, encoding='utf-8')); new = entries(places)
        parts = {q['id'] for q in json.load(open(os.path.join(ROOT, 'models', layer, 'manifest.json'), encoding='utf-8'))['parts']}
        for m, l in new.items():
            if m not in d['motions']: raise SystemExit(f'{layer}: no movement {m}')
            for q in l:
                if q['part'] not in parts: raise SystemExit(f"{layer}: no part {q['part']}")
        if d.get('lifts') == new: print(layer, sum(map(len, new.values())), 'places, as they stand'); continue
        wrong += 1
        if '--check' in sys.argv: print(layer, 'differs'); continue
        d['lifts'] = new
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(layer, 'written:', sum(map(len, new.values())), 'places')
    if '--check' in sys.argv: print('LIFTS:', 'FAIL' if wrong else 'PASS'); sys.exit(1 if wrong else 0)


if __name__ == '__main__': main()
