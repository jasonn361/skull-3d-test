"""Where the bones of the wrist and hand went (moved.py), for the notes: writes the table in js/places.js, or with --check only looks at it.

Every bone of the near row: its move as three rows of a matrix (a place p in the model's metres goes to R p + t). Every wrist
bone: the middle and half the size of its box as it stood before (which bone of a group a pinned note lies on, while the arm is
not loaded). The arm's models: their version now and in the releases before (WAS), which differ in these places only, but for
OTHER: tendons and nerves that bend, parts drawn anew, landmarks painted anew. That list is found by comparing the files.
Run it once more when a release goes out before the one with this correction (a line in WAS) or a model changes on the way there,
never after it: a model that changes later in another way is another model for the pages made before.

    python3 tools/wrist/places.py [--check]"""
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import moved as M  # noqa: E402
from glb_edit import Glb  # noqa: E402

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')
PLACES = os.path.join(ROOT, 'js', 'places.js')
WAS = {'11.2.0': '3084e995', '11.3.0': '3c91495e', '11.4.0': 'ceb56980', '11.4.1': 'ce019487', '11.5.0': '85c0b2db', '11.5.1': 'cfe950bd'}
REGIONS = ('upper_limb', 'upper_limb_muscles', 'upper_limb_ligaments', 'upper_limb_nerves', 'upper_limb_joint_cartilages')
SAME = 0.0003  # metres: a part whose places all fit to this only moved
PIN, AREA = 0.002, 0.7  # a landmark is the same as before when its spot moved no further than this beside its bone and the smaller area is this much of the larger
WRIST = ('scaphoid', 'lunate', 'triquetrum', 'pisiform', 'trapezium', 'trapezoid', 'capitate', 'hamate')


def then(rev, path):
    """a file as it was in a version before (empty: it was not there yet)"""
    return subprocess.run(['git', '-C', ROOT, 'show', '%s:%s' % (rev, path)], capture_output=True).stdout


def places(path):
    """name -> the places of a model's file, one row a corner"""
    return {k: p['POSITION'].astype(float) for k, p in Glb(path).parts().items()}


def compare():
    """what did more than move since the version just before (until then every page was drawn again with the model of the day):
    parts, and landmarks whose painted area lies elsewhere now or has another size"""
    other, rev = set(), list(WAS.values())[-1]
    for region in REGIONS:
        folder = 'models/' + region
        load = lambda f, r=None: json.loads(then(r, f'{folder}/{f}')) if r else json.load(open(os.path.join(ROOT, folder, f), encoding='utf-8'))
        model = load('manifest.json')['levels']['full']['file']
        now, paint, pins = places(os.path.join(ROOT, model)), load('landmark_regions.json')['marks'], load('landmarks.json')['landmarks']
        with tempfile.NamedTemporaryFile(suffix='.glb') as f:
            f.write(then(rev, model))
            f.flush()
            old = places(f.name)
        ways = lambda k: [M.matrix(k[:-2])] if region == 'upper_limb' else [np.eye(4), M.matrix('hamate')]
        for k, p in now.items():
            q = old.get(k)
            k = k if k.endswith('_r') else k + '_r'
            if q is None:
                continue  # (not there before: no page shows it)
            if q.shape != p.shape or min(np.abs(p - (q @ m[:3, :3].T + m[:3, 3])).max() for m in ways(k)) > SAME:
                other.add(k)
        before, stood = load('landmark_regions.json', rev)['marks'], {x['id']: x for x in load('landmarks.json', rev)['landmarks']}
        for x in pins:
            k, was = x['id'], stood.get(x['id'])
            if was is None or x['part'] in other or k not in paint or k not in before:
                continue
            q, a, b = np.array(was['p'], float), before[k].get('mm2') or 0, paint[k].get('mm2') or 0
            off = min(np.linalg.norm(np.array(x['p'], float) - (m[:3, :3] @ q + m[:3, 3])) for m in ways(x['part']))
            if off > PIN or not min(a, b) >= AREA * max(a, b):
                other.add(k)
    return sorted(other)


def table():
    if not M.is_set_right():
        raise SystemExit('the bones of this model still stand in the old places')
    parts = Glb(os.path.join(ROOT, 'models', 'upper_limb', 'upper_limb_full.glb')).parts()
    rows = ['const HAND = %s;' % json.dumps([round(x / 1000, 5) for x in M.HAND]), 'const NEAR = {']
    for b in M.NEAR:
        rows.append('  %s_r: %s,' % (b, json.dumps([round(float(x), 6) for x in M.matrix(b)[:3].ravel()])))
    rows += ['};', 'const STOOD = {']
    for b in WRIST:
        m = np.linalg.inv(M.matrix(b))
        p = (parts[b + '_r'] if b + '_r' in parts else parts[b])['POSITION'].astype(float) @ m[:3, :3].T + m[:3, 3]
        lo, hi = p.min(0), p.max(0)
        rows.append('  %s_r: %s,' % (b, json.dumps([round(float(x), 5) for x in (*(lo + hi) / 2, *(hi - lo) / 2)])))
    rows += ['};', 'const OTHER = new Set( %s );' % json.dumps(compare()), 'const MODELS = {']
    for r in REGIONS:
        path = 'models/%s/manifest.json' % r
        row = [json.load(open(os.path.join(ROOT, path), encoding='utf-8'))['data_version']]
        row += [json.loads(t)['data_version'] for t in (then(rev, path) for rev in WAS.values()) if t]
        rows.append('  %s: %s,' % (r, json.dumps(list(dict.fromkeys(row)))))
    return '\n'.join(rows + ['};'])


def main():
    t = open(PLACES, encoding='utf-8').read()
    head, end = re.search(r'// <table>[^\n]*\n', t).end(), t.index('// </table>')
    new = t[:head] + table() + '\n' + t[end:]
    if '--check' in sys.argv:
        print('PLACES: PASS' if new == t else 'PLACES: FAIL (run tools/wrist/places.py)')
        return new != t
    open(PLACES, 'w', encoding='utf-8').write(new)
    print('js/places.js written')


if __name__ == '__main__':
    sys.exit(main())
