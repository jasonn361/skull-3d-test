"""Puts what face.py, throat.py and trunk.py work out into the layers' motions.json (each writes only its own entries, so
any of them can be run again on its own, and after the layers' own builders)."""
import json, os

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
LAYERS = ['head_muscles', 'neck_muscles', 'thorax_muscles', 'pelvic_muscles']


def put(joins, motions, muscles, joints=None, helps=None, labels=None):
    """joins, joints: whole entries. motions: whole ones for a joint's turn, or what changes in a contract. muscles: who plays
    what now. helps: added to. labels: the Play row's words. Each goes into the layers that hold the muscles concerned."""
    joints, helps, labels = joints or {}, helps or {}, labels or {}
    left = {**{('motion', k): 1 for k in motions}, **{('muscle', k): 1 for k in muscles}, **{('join', k): 1 for k in joins}}
    for L in LAYERS:
        p = os.path.join(ROOT, 'content', L, 'motions.json')
        d = json.load(open(p, encoding='utf-8')); was = json.dumps(d)
        mine = {k: l for k, l in muscles.items() if k in d['muscles']}
        for k, l in mine.items(): d['muscles'][k] = list(l); left.pop(('muscle', k), None)
        used = {m for l in d['muscles'].values() for m in l}
        for k, m in motions.items():
            if k not in used: continue   # (one that a muscle only helps with needs no copy there)
            d['motions'][k] = {**d['motions'].get(k, {}), **m}; left.pop(('motion', k), None)
            j = d['motions'][k].get('joint')
            if j in joints: d.setdefault('joints', {})[j] = joints[j]
        for k, j in joins.items():
            # (a join stands in every layer with a muscle that pulls on it; parts that are not in the view are passed over)
            if any(i in d['muscles'] for i in j.get('move') or j['parts']): d.setdefault('joins', {})[k] = j; left.pop(('join', k), None)
        for k, l in helps.items():
            if k in d['muscles']: d.setdefault('helps', {})[k] = list(dict.fromkeys(d['helps'].get(k, []) + l))
        for k, t in labels.items():
            if k in d['muscles']: d.setdefault('labels', {})[k] = {'vi': t[0], 'en': t[1]}
        if json.dumps(d) != was:
            json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
            print(L, 'written:', len(mine), 'muscles,', len(d.get('joins', {})), 'joins')
    if left: raise SystemExit(f'found no place for {list(left)}')
