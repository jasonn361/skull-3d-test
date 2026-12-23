"""The kneecap in the Plays, and the joints' places as content/joints.json has them (2026-12-22). Run after known.py, before
sternum.py and groups.py.

1. THE KNEECAP glides round the end of the femur when the knee bends, held to the shin by its ligament (sources and numbers:
   tools/joints/kneecap.py). In the leg's Plays it went with the shin as one piece and hung 14 mm off the femur at the end. Now
   every bend of the knee has a movement of the kneecap's own that goes along with it: SHARE as far, about a line of its own.
   When the shin only turns about its length, the kneecap stays in its groove.
2. A joint's pivot and axes and a movement's axis are copies of content/joints.json in the layers' files; after a change there
   (the forearm's line through the middle of the radius' head) they are brought up to date here.
    python3 tools/motions/patella.py      (idempotent)
"""
import json, os, sys
from shoulder import J, ROOT

sys.path.insert(0, os.path.join(ROOT, 'tools', 'joints'))
CONTENT, KNEE, CAP = os.path.join(ROOT, 'content'), 'knee_r', 'patella_r'
GLIDE = {'flexion': J['motions']['knee_patella_down'], 'extension': J['motions']['knee_patella_up']}
SHARE = GLIDE['flexion']['to'] / J['motions']['knee_flexion']['to']
SUFFIX = '__patella'


def copies(d):
    """what the layer took over from joints.json, as it is there now"""
    n = []
    for src, fields in (('joints', ('pivot', 'axis', 'along')), ('motions', ('axis', 'pivot'))):
        for k, x in d[src].items():
            for f in fields:
                now = J[src].get(k, {}).get(f)
                if f in x and now and x[f] != now: x[f] = now; n.append(f'{k} {f}')
    return n


def bends(d):
    """the movements that bend or straighten the knee: { id: 'flexion' | 'extension' }"""
    way = lambda k, m: m.get('kind') or k.rsplit('_', 1)[-1]
    return {k: way(k, m) for k, m in d['motions'].items() if m.get('joint') == KNEE and way(k, m) in GLIDE and not k.endswith(SUFFIX)}


def kneecap(d):
    for k in [k for k in d['motions'] if k.endswith(SUFFIX)]: del d['motions'][k]
    on = bends(d)
    for m in d['motions'].values():
        if m.get('joint') == KNEE and CAP in m.get('moving', []): m['moving'].remove(CAP)
    for k, way in on.items():
        m, g = d['motions'][k], GLIDE[way]
        d['motions'][k + SUFFIX] = {'joint': KNEE, 'axis': g['axis'], 'pivot': g['pivot'], 'moving': [CAP],
                                    'from': round(m['from'] * SHARE, 2), 'to': round(m['to'] * SHARE, 2), 'kind': 'follow',
                                    **({'order': m['order']} if 'order' in m else {}), 'name': g['name']}
    for pid, l in d['muscles'].items():
        l = [m for m in l if not m.endswith(SUFFIX)]
        d['muscles'][pid] = [x for m in l for x in ((m, m + SUFFIX) if m in on else (m,))]
    return sorted(on)


def main():
    for L in sorted(os.listdir(CONTENT)):
        p = os.path.join(CONTENT, L, 'motions.json')
        if not os.path.isfile(p): continue
        d = json.load(open(p, encoding='utf-8')); was = json.dumps(d)
        n, on = copies(d), kneecap(d)
        if json.dumps(d) == was: continue
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(L, 'brought up to date:', ', '.join(n) or 'nothing', '| the kneecap glides in:', ', '.join(on) or 'none')


if __name__ == '__main__': main()
