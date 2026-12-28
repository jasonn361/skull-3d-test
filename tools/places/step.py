"""Writes a step of js/places.js: which parts a release drew anew, and where it laid the middle lines of its nerves, so that notes
pinned on them before stay on them.

    python tools/places/step.py STEP REV FOLDER ... [--lines FOLDER=OLD.json,NEW.json] [--nearest FOLDER] [--check]
    python tools/places/step.py 2 8157eac5 upper_limb_nerves upper_limb_ligaments upper_limb_muscles lower_limb_ligaments \
        vertebral_column_ligaments thorax_ligaments pelvis_ligaments larynx_ligaments skull_ligaments      (step 2 as it was run)
STEP: its number in js/places.js (the block between "// <step 2>" and "// </step 2>"). REV: the version before the release (git).
FOLDER: the models that changed, in models/. Nerves and vessels have their middle lines in tools/follow/lines; --lines names the
files where they are kept elsewhere (the head's: WORK/lines.json of its two builds). A line is compared with the one that has its
name and number in the new models. --nearest: the nerves of this folder were drawn anew altogether, with other lines in another
order; a place goes on to the nearest one of its nerve then.
Bones that only moved, as a whole, get a step of their own kind (tools/wrist/places.py).

ANEW: every part with a place that lies more than MOVED from its old surface (a left part under its right one's name, as
js/places.js asks for it; one of the middle under its own). LAID: the stretches of a line that moved, right side:
[x, y, z, how far it went in x, y, z], tenths of a millimetre.
Run it when the models are final, before tests/places.mjs, and never after the release: the next one is another step."""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
from scipy.spatial import cKDTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path[:0] = [os.path.join(ROOT, 'tools', 'wrist'), os.path.join(ROOT, 'tools', 'vessels')]
from glb_edit import Glb  # noqa: E402
from surf import closest_on_triangles  # noqa: E402

PLACES = os.path.join(ROOT, 'js', 'places.js')
# all in metres
MOVED = 0.0005   # a part whose every place lies nearer to its old surface is the same part
OFF = 0.001      # a line has moved where it lies further off (less than that a spot finds its way to the surface without a row)
STILL = 0.0001   # ... and the stretch ends where it is nearer than this
FINE = 0.0005    # lines are looked at this finely
ROW = 0.003      # a row at most this often
EXACT = 0.0003   # ... and only where the rows beside it would be off by more
ROUGH = 0.0015   # ... for lines drawn anew altogether (js/places.js puts the spot on the surface in any case)
LEAP = 0.003     # there two places side by side can go to two branches: no row lies between them


def then(rev, path):
    return subprocess.run(['git', '-C', ROOT, 'show', f'{rev}:{path}'], capture_output=True).stdout


def meshes(path):
    return {k: (p['POSITION'].astype(float), p['tri'].astype(int)) for k, p in Glb(path).parts().items()}


def off(P, mesh):
    """how far each of the places P lies from a surface (its nearest corners' triangles)"""
    Q, F = mesh
    of = [[] for _ in range(len(Q))]
    for i, f in enumerate(F):
        for k in f:
            of[k].append(i)
    near = cKDTree(Q).query(P, k=min(6, len(Q)))[1].reshape(len(P), -1)
    out = np.full(len(P), np.inf)
    pairs = [(i, t) for i, row in enumerate(near) for t in {t for c in row for t in of[c]}]
    if pairs:
        i, t = np.array(pairs).T
        d = np.linalg.norm(closest_on_triangles(P[i], Q[F[t]]) - P[i], axis=1)
        np.minimum.at(out, i, d)
    return out


def drawn_anew(folder, rev):
    model = f"models/{folder}/{json.load(open(os.path.join(ROOT, 'models', folder, 'manifest.json'), encoding='utf-8'))['levels']['full']['file'].split('/')[-1]}"
    now = meshes(os.path.join(ROOT, model))
    with tempfile.NamedTemporaryFile(suffix='.glb') as f:
        f.write(then(rev, model))
        f.flush()
        was = meshes(f.name)
    out = []
    for k, (P, F) in now.items():
        if k not in was:
            continue          # (it was not there: nothing is pinned on it)
        Q, G = was[k]
        if len(P) == len(Q) and np.abs(P - Q).max() < MOVED:
            continue
        if off(Q, (P, F)).max() > MOVED:
            out.append(k[:-1] + 'r' if k.endswith('_l') else k)   # (js/places.js asks for a left part by its right one's name)
    return out


def lines(text):
    return {(part, piece, k): np.array(line, float)[:, :3] for part, pieces in json.loads(text).items() if not part.endswith('_l')
            for piece, made in pieces.items() for k, line in enumerate(made['lines'] if isinstance(made, dict) else made)}


def even(P, step=FINE):
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    t = np.linspace(0, s[-1], max(2, int(np.ceil(s[-1] / step)) + 1))
    return np.stack([np.interp(t, s, P[:, c]) for c in range(3)], 1)


def thin(R, exact):
    """rows that the ones beside them say as well are left out"""
    keep = sorted({0, len(R) - 1, *range(0, len(R), max(1, round(ROW / FINE)))})
    while True:
        worst = None
        for j in range(1, len(keep) - 1):
            u, v = keep[j - 1], keep[j + 1]
            w = np.linspace(0, 1, v - u + 1)[:, None]
            e = np.abs(R[u:v + 1] - (R[u] * (1 - w) + R[v] * w)).max()
            if e < exact and (worst is None or e < worst[0]):
                worst = (e, j)
        if not worst:
            return [[int(round(x * 1e4)) for x in R[j]] for j in keep]
        del keep[worst[1]]


def rows_near(old, news):
    """the same for a line whose nerve was drawn anew altogether (news: all its lines now)"""
    O, N = even(old), np.vstack([even(n) for n in news])
    d, at = cKDTree(N).query(O)
    G = N[at] - O
    gone = d > OFF
    out, i = [], 0
    while i < len(O):
        if not gone[i]:
            i += 1
            continue
        b = i
        while b < len(O) - 1 and gone[b + 1] and np.linalg.norm(G[b + 1] - G[b]) < LEAP:
            b += 1
        if b > i:
            out.append(thin(np.hstack([O[i:b + 1], G[i:b + 1]]), ROUGH))
        i = b + 1
    return out


def rows(old, new):
    """the stretches of one line that moved: [[x, y, z, dx, dy, dz], ...] each"""
    O, N = even(old), even(new)
    tree = cKDTree(N)
    d, at = tree.query(O)
    out, i = [], 0
    while i < len(O):
        if d[i] <= OFF:
            i += 1
            continue
        a, b = i, i
        while a > 0 and d[a] > STILL:
            a -= 1
        while b < len(O) - 1 and (d[b] > STILL or d[b:b + 10].max() > OFF):
            b += 1
        ends = [0 if a == 0 else at[a], len(N) - 1 if b == len(O) - 1 else at[b]]
        t = np.linspace(ends[0], ends[1], b - a + 1)
        G = np.stack([np.interp(t, np.arange(len(N)), N[:, c]) for c in range(3)], 1) - O[a:b + 1]
        out.append(thin(np.hstack([O[a:b + 1], G]), EXACT))
        i = b + 1
    return out


def block(step, name, a, given):
    laid, anew = {}, []
    for folder in a.folders:
        anew += drawn_anew(folder, a.rev)
        own = f'tools/follow/lines/{folder}.json'
        if folder in given:
            old, new = (lines(open(p, encoding='utf-8').read()) for p in given[folder])
        elif os.path.exists(os.path.join(ROOT, own)) and then(a.rev, own):
            old, new = lines(then(a.rev, own)), lines(open(os.path.join(ROOT, own), encoding='utf-8').read())
        else:
            continue
        for key, line in old.items():
            if folder in a.nearest:
                news = [n for k, n in new.items() if k[0] == key[0]]
                got = rows_near(line, news) if news else []
            elif key in new:
                got = rows(line, new[key])
            else:
                got = []
            if got:
                laid.setdefault(key[0], []).extend(got)
    short = lambda x: json.dumps(x, separators=(',', ':'))
    print(f'step {step}: {len(laid)} nerves or vessels laid anew ({sum(len(r) for v in laid.values() for r in v)} rows), {len(set(anew))} parts drawn anew')
    return '\n'.join([f'const {name}_LAID = {{', *(f"  {json.dumps(k)}: {short(v)}," for k, v in sorted(laid.items())), '};', f'const {name}_ANEW = {json.dumps(sorted(set(anew)))};'])


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('step', type=int)
    p.add_argument('rev')
    p.add_argument('folders', nargs='+')
    p.add_argument('--lines', action='append', default=[])
    p.add_argument('--nearest', action='append', default=[])
    p.add_argument('--check', action='store_true')
    a = p.parse_args()
    t = open(PLACES, encoding='utf-8').read()
    head = re.search(rf'// <step {a.step}>[^\n]*\n', t).end()
    end = t.index(f'// </step {a.step}>')
    name = re.search(r'const (\w+)_LAID', t[head:end]).group(1)
    new = t[:head] + block(a.step, name, a, {k: v.split(',') for k, v in (x.split('=', 1) for x in a.lines)}) + '\n' + t[end:]
    if a.check:
        print('STEP: PASS' if new == t else 'STEP: FAIL (run it without --check)')
        return new != t
    open(PLACES, 'w', encoding='utf-8').write(new)
    print('js/places.js written')


if __name__ == '__main__':
    sys.exit(main())
