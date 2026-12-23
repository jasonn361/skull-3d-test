"""Takes the kept middle lines (lines/) along with what another tool has moved in the models since.

    python tools/follow/carry.py REV lower_limb_vessels [lower_limb_nerves ...]

tools/sheets runs after tools/follow and lifts veins and skin nerves over its straps, and a corrected muscle may push a
vessel aside. The lines then lie beside their tubes, and shares.py refuses them. REV is the version (git) whose models hold
the lines as they are kept, with the same points as the models have now. Every line goes where the middle of each
cross-section has gone. Then run shares.py (all of it: the muscles beside the lines are others now)."""
import json
import os
import subprocess
import sys
import tempfile

import numpy as np

import lib

KEPT = os.path.join(lib.HERE, 'lines')
MM = .001
STILL = .02 * MM              # what moved less stays as it is


def length(L):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(L[:, :3], axis=0), axis=1))]


def moved(at, d, n):
    """How far the middle of the line went at each of its n stations: at the points' places on it, d how far each point went.
    A cross-section is what lies at one place."""
    o = np.argsort(at)
    at, d = at[o], d[o]
    ring = np.r_[0, np.cumsum(np.diff(at) > .02)]
    many = np.bincount(ring)
    place = np.bincount(ring, at) / many
    return np.column_stack([np.interp(np.arange(n), place, np.bincount(ring, d[:, c]) / many) for c in range(3)])


def carry(folder, rev):
    stem = folder.rsplit('_', 1)[1]
    model = os.path.join('models', folder, f'{stem}_full.glb')
    with tempfile.NamedTemporaryFile(suffix='.glb') as f:
        f.write(subprocess.run(['git', '-C', lib.ROOT, 'show', f'{rev}:{model}'], capture_output=True, check=True).stdout)
        f.flush()
        was = lib.parts_of(f.name)
    now = lib.parts_of(os.path.join(lib.ROOT, model))
    path = os.path.join(KEPT, folder + '.json')
    lines = json.load(open(path))
    for pid, pieces in lines.items():
        if len(was[pid]['v']) != len(now[pid]['v']) or 'tube' not in was[pid]:
            raise SystemExit(f'{pid}: {rev} has other points, or no middle lines')
        d, t = now[pid]['v'] - was[pid]['v'], was[pid]['tube']
        if np.linalg.norm(d, axis=1).max() < STILL:
            continue
        first, k, most = np.cumsum([0, *t['lines']]), 0, 0
        for ls in pieces.values():
            for i, l in enumerate(ls):
                A = np.asarray(l, float)
                a = length(A)
                if len(A) < 2 or a[-1] < 1e-9:
                    continue
                n = t['lines'][k]
                here = (t['at'] >= first[k]) & (t['at'] < first[k] + n)
                k += 1
                if here.any():
                    way = moved(t['at'][here] - first[k - 1], d[here], n)
                    A[:, :3] += np.column_stack([np.interp(a / a[-1] * (n - 1), np.arange(n), way[:, c]) for c in range(3)])
                    ls[i] = np.round(A, 6).tolist()
                    most = max(most, np.linalg.norm(way, axis=1).max())
        if k != len(t['lines']):
            raise SystemExit(f'{pid}: {len(t["lines"])} lines in the model, {k} kept')
        print(f'{pid}: its lines go along, by up to {most / MM:.1f} mm')
    with open(path, 'w') as f:
        json.dump(lines, f)


if __name__ == '__main__':
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    for name in sys.argv[2:]:
        carry(name, sys.argv[1])
