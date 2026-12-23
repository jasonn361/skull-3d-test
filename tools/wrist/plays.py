"""The Plays of the arm's muscles turn about the joints where they stand now: every joint of content/upper_limb_muscles/
motions.json gets the pivot and the axis that content/joints.json has for it (tools/arm_muscles/build_content.py took them
from there), and the skin that palmaris brevis draws keeps to the edge of the palm (tools/motions/known.py). May run any number of times.

    python3 tools/wrist/plays.py [--check]"""
import json
import os
import re
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
PLAYS = os.path.join(ROOT, 'content', 'upper_limb_muscles', 'motions.json')


def palm_skin():
    t = open(os.path.join(ROOT, 'tools', 'motions', 'known.py'), encoding='utf-8').read()
    return [float(x) for x in re.search(r"draw_palm_skin.*?fixed\W+\[([^\]]+)\]", t, re.S).group(1).split(',')]


def main():
    raw = open(PLAYS, encoding='utf-8').read()
    m, joints, n = json.loads(raw), json.load(open(os.path.join(ROOT, 'content', 'joints.json'), encoding='utf-8'))['joints'], []
    for k, j in m['joints'].items():
        for x in ('pivot', 'axis'):
            if k in joints and joints[k].get(x) and j.get(x) != joints[k][x]:
                j[x] = joints[k][x]
                n.append(k)
    s = m['motions']['draw_palm_skin']
    if s['fixed'] != palm_skin():
        s['fixed'] = palm_skin()
        n.append('draw_palm_skin')
    if n and '--check' not in sys.argv:
        with open(PLAYS, 'w', encoding='utf-8') as f:
            f.write(json.dumps(m, ensure_ascii=False, separators=(',', ':')) + ('\n' if raw.endswith('\n') else ''))
    print('places of the Plays %s: %d %s' % ('that differ' if '--check' in sys.argv else 'set', len(n), ' '.join(n)))
    return bool(n) and '--check' in sys.argv


if __name__ == '__main__':
    sys.exit(main())
