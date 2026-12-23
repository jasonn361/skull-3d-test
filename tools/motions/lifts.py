"""Where a sheet gives way to the muscle under it: motions.json "lifts" (js/muscle_motion.js _giveWay).

A muscle and the sheet over it are carried by the same bones, but each point by the bones nearest to it, so in some movements
a thick muscle comes a millimetre or two out through the thin sheet that lies on it. Seen with tests/motion_through.mjs over
every Play and every joint's button of the leg, the arm and the head (2026-12-23). In life the sheet is what gives way: the
iliotibial tract over the greater trochanter, the platysma, which only lies on the neck's own muscles, over the omohyoid.
LIFTS: for a movement (its id in content/joints.json, so the joint's button has it too)

  part: the sheet; at: the middle of the place at rest; reach: how far from there nothing is left of it; by: how far and which
  way it is raised in the middle (all in metres); turn: the degrees of the joint at which it begins and at which it is whole
  (of a slide: its shares); both: the other side's twin too, mirrored, in the movement to the other side

A Play that turns many joints of the neck at once has its lift at one of them (C5 on C6, about where the place is).
Numbers: as small as they can be with tests/motion_through.mjs clean at the full and the medium level.
usage: python3 tools/motions/lifts.py [--check]        (any time after the layers' builders)"""
import glob, json, os, sys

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
    'neck_muscles': {
        # the head tilts: the omohyoid and the scalenes, held down at the collarbone, and further up the omohyoid at the hyoid bone
        'intervertebral_c5_c6_lateral_flexion_right': [
            dict(part='muscle.platysma_r', at=(-.056, 1.440, .000), reach=.045, by=(-.0058, .0055, .0043), turn=(0, 5), both=True),
            dict(part='muscle.platysma_r', at=(-.051, 1.466, -.006), reach=.030, by=(-.0036, .0022, .0018), turn=(2.8, 6.2), both=True),
            dict(part='muscle.platysma_r', at=(-.029, 1.488, .029), reach=.024, by=(-.0021, -.0008, .0034), turn=(1.5, 5), both=True)],
        # the head bends forward, and turns to the side: the omohyoid at the collarbone
        'intervertebral_c5_c6_flexion': [dict(part='muscle.platysma_r', at=(-.057, 1.430, .009), reach=.030, by=(-.0015, .0014, .0011), turn=(0, 4), both=True)],
        # the head turns far to one side: on the other the omohyoid, the digastric and the hyoid bone below the jaw, on this one the
        # front border of the trapezius
        'intervertebral_c4_c5_rotation_right': [
            dict(part='muscle.platysma_l', at=(.027, 1.499, .033), reach=.028, by=(.0031, -.0017, .0030), turn=(-3, -7.4), both=True),
            dict(part='muscle.platysma_r', at=(-.065, 1.443, -.014), reach=.040, by=(-.0042, .0036, .0020), turn=(-3, -7.4), both=True)],
        'atlanto_axial_rotation_right': [
            dict(part='muscle.platysma_r', at=(-.058, 1.430, .007), reach=.030, by=(-.0015, .0014, .0011), turn=(-6, -25), both=True),
            dict(part='muscle.platysma_l', at=(.058, 1.430, .007), reach=.025, by=(.0008, .0007, .0006), turn=(-10, -25), both=True),
            dict(part='muscle.platysma_r', at=(-.065, 1.443, -.014), reach=.030, by=(-.0010, .0009, .0005), turn=(-10, -28), both=True)],
    },
    'head_muscles': {
        # the hyoid bone comes up and forward: the omohyoid at the hyoid bone
        'hyoid_up_front': [dict(part='muscle.platysma_r', at=(-.018, 1.484, .036), reach=.026, by=(-.0010, -.0004, .0018), turn=(.3, 1), both=True)],
    },
}
OTHER = {'_right': '_left', '_left': '_right', '_r': '_l', '_l': '_r'}


def twin(name):
    """the same on the other side: hip_abduction_r, ..._lateral_flexion_right, muscle.platysma_r"""
    for a, b in OTHER.items():
        if name.endswith(a): return name[:-len(a)] + b
    return name


def entries(places, motions):
    out = {}
    add = lambda m, q, side, sign: out.setdefault(m, []).append({'part': q['part'] if side > 0 else twin(q['part']), 'at': [side * q['at'][0], *q['at'][1:]],
        'reach': q['reach'], 'by': [side * q['by'][0], *q['by'][1:]], 'from': sign * q['turn'][0], 'to': sign * q['turn'][1]})
    for m, l in places.items():
        for q in l:
            add(m, q, 1, 1)
            # (a movement to the other side turns about the mirrored axis, some with the sign changed, some not)
            if q.get('both'): add(twin(m), q, -1, 1 if (motions[m]['to'] > 0) == (motions[twin(m)]['to'] > 0) else -1)
    return out


def main():
    wrong = 0
    for layer, places in LIFTS.items():
        p = os.path.join(ROOT, 'content', layer, 'motions.json')
        d = json.load(open(p, encoding='utf-8'))
        new = entries(places, d['motions'])
        parts = {q['id'] for f in glob.glob(os.path.join(ROOT, 'models', '*_muscles', 'manifest.json')) for q in json.load(open(f, encoding='utf-8'))['parts']}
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
