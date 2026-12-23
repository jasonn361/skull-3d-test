"""No joint turns past its range, no bone spins (person, 2026-12-19: "the finger animations doing a 360").
For every muscle layer's motions.json, each muscle's Play (its "muscles" list, times its "scale"):
- each movement plays no more than the joint's normal range (content/joints.json "range": the largest value a
  source gives), and
- each bone's turns added along its chain (MCP + PIP + DIP for a fingertip) stay under 170 degrees: past that the
  part folds through its neighbours and the turn reads as a spin. Turns about the same line add up, opposite ones cancel
  (the thigh lifted while the knee bends leaves the shin as it hung), so they are added as arrows along their axes.
Exit 1 with a list when anything is over.   python3 tools/motions/range_check.py   (tools/layer_check.py runs it)"""
import json, math, os, re, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
J = json.load(open(os.path.join(ROOT, 'content/joints.json')))
LIMIT = 170


def range_max(mid):
    m = J['motions'].get(re.sub(r'_l$', '', mid)) or {}
    vals = []
    for v in (m.get('range') or {}).get('values', []):
        d = v.get('deg'); vals += d if isinstance(d, list) else [d]
    return max(vals) if vals else None


bad = []
for L in sorted(os.listdir(os.path.join(ROOT, 'content'))):
    p = os.path.join(ROOT, 'content', L, 'motions.json')
    if not os.path.isfile(p): continue
    d = json.load(open(p))
    for pid, lst in d.get('muscles', {}).items():
        sc = (d.get('scale') or {}).get(pid, 1)
        per_bone = {}
        for mid in dict.fromkeys(lst):
            m = d['motions'].get(mid) or {}
            if m.get('kind') == 'contract' or m.get('slide') or 'joint' not in m: continue
            fr, to = (m.get('from') or 0) * sc, (m.get('to') or 0) * sc
            sg = 1 if to >= fr else -1
            # how far past rest it ends (its own range), and how far into the opposite movement it starts (an
            # extension of the knee plays back from a bent knee: that start is checked against flexion's range)
            for far, rid in ((max(0, sg * to), m.get('base_motion') or mid), (max(0, -sg * fr), m.get('opposite'))):
                rm = range_max(rid) if rid else None
                if far and rm is not None and far > rm + 0.5:
                    bad.append(f'{L} {pid}: {mid} goes {far:.0f} deg into {rid}, range {rm}')
            moving = m.get('moving') or (d.get('joints', {}).get(m['joint']) or {}).get('moving') or (J['joints'].get(m['joint']) or {}).get('moving') or []
            axis = m.get('axis') or (d.get('joints', {}).get(m['joint']) or {}).get('axis') or J['joints'][m['joint']]['axis']
            n = math.hypot(*axis)
            for b in moving: per_bone[b] = [v + (to - fr) * a / n for v, a in zip(per_bone.get(b, (0, 0, 0)), axis)]
        for b, v in per_bone.items():
            a = math.hypot(*v)
            if a > LIMIT: bad.append(f'{L} {pid}: {b} turns {a:.0f} deg in all (over {LIMIT})')
for x in bad: print('OVER', x)
print('RANGE CHECK: ' + ('FAIL' if bad else 'PASS'))
sys.exit(1 if bad else 0)
