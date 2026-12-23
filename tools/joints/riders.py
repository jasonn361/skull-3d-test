"""What sits on the skull and has no joint of its own goes where the skull goes (2026-12-23).

The cartilages of the nose and of the ears and the small bones in the ear are parts with models of their own. They stood in none of
the lists that say what a movement takes along ("moving" in content/joints.json, copied into every content/*/motions.json): when the
head moved, in a muscle's Play or by a joint's button, they stayed in the air, and the muscles of the face that hold on to the
nose were drawn out into strings (live from 11.3.0, when the cartilages came, to 11.4.1).

    python3 tools/joints/riders.py           completes the lists in the finished files; build.py does the same (idempotent)
    python3 tools/joints/riders.py --check   -> RIDERS: PASS|FAIL. Fails too for any other bone, tooth or cartilage, one that comes later
                                             as well, that lies above a joint of the spine and does not go along with it
"""
import glob, json, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
SKULL = 'maxilla_r'   # (a list that has it has the whole skull)
RIDERS = ['nose.septal_cartilage', 'nose.lateral_cartilage_r', 'nose.lateral_cartilage_l', 'nose.major_alar_cartilage_r', 'nose.major_alar_cartilage_l',
          'ear.auricular_cartilage_r', 'ear.auricular_cartilage_l', 'malleus_r', 'malleus_l', 'incus_r', 'incus_l', 'stapes_r', 'stapes_l']


def lacks(x):
    """a joint or a motion that moves the skull: which of them its list has not got"""
    l = x.get('moving') or []
    return [k for k in RIDERS if k not in l] if SKULL in l else []


def add(things):
    """things: joints or motions, { id: { moving: [...] } }"""
    for x in things.values():
        if lacks(x):
            x['moving'] += lacks(x)


def left_behind(joints):
    """the parts that lie wholly above a joint of the spine, or of the head on it, and are not in its list: (joint, part)"""
    parts = {}
    for f in [os.path.join(ROOT, 'models/manifest.json')] + glob.glob(os.path.join(ROOT, 'models/*/manifest.json')):   # (the first: the skull)
        for p in json.load(open(f, encoding='utf-8'))['parts']:
            if (p.get('layer') or 'bone') in ('bone', 'cartilage', 'teeth') and p.get('bbox') and not p.get('on'):   # (on: it says itself which bone it goes with)
                parts[p['id']] = p['bbox']['min'][1]
    # (a part whose lower end lies above this height, in metres, belongs to the head: the atlas' lies at 1.533; or to all that the
    # sacrum carries: its own lies at 0.866)
    return [(j, p) for j, low in (('atlanto_occipital', 1.54), ('intervertebral_l5_s1', 0.9)) for p, y in sorted(parts.items()) if y > low and p not in joints[j]['moving']]


def main():
    check, short = '--check' in sys.argv, 0
    for f in [os.path.join(ROOT, 'content/joints.json')] + sorted(glob.glob(os.path.join(ROOT, 'content/*/motions.json'))):
        d = json.load(open(f, encoding='utf-8'))
        n = sum(bool(lacks(x)) for k in ('joints', 'motions') for x in d[k].values())
        short += n
        if n:
            print(os.path.relpath(f, ROOT), n, 'lists', 'are short' if check else 'completed')
        if n and not check:
            add(d['joints'])
            add(d['motions'])
            with open(f, 'w', encoding='utf-8') as o:
                json.dump(d, o, ensure_ascii=False, separators=(',', ':'))
        if f.endswith('joints.json'):
            behind = left_behind(d['joints'])
    for j, p in behind:
        print(p, 'stays behind with', j)
    if check:
        ok = not short and not behind
        print('RIDERS:', 'PASS' if ok else f'FAIL ({short} lists are short, {len(behind)} parts stay behind)')
        sys.exit(not ok)


if __name__ == '__main__':
    main()
