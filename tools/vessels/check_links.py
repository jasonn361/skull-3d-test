"""Do the drawn vessels agree with the links the cards state?

    LAYER=vessel REGION=lower_limb python tools/vessels/check_links.py leg

For every "a is a branch of b" / "a continues b" / "a drains into b" in data_<region>.LINKS where both are parts of
the model, an end of one of a's centre lines has to lie on b (within the two tubes' widths plus a small slack). A
source object that carries the wrong name fails here: Z-Anatomy's "Superior medial genicular artery" held two lines
that start on the femoral artery (the descending genicular artery), and its "Middle genicular artery" is the sural
arteries.

Reads WORK/lines.json (tools/vessels/build_paths.py). Exit 1 when a link does not hold."""
import importlib
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'muscles'))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import WORK  # noqa: E402

D = importlib.import_module('data_' + sys.argv[1])
SLACK = 0.004            # metres beyond the two radii
LINES = json.load(open(os.path.join(WORK, 'lines.json')))


def dense(lines, step=0.001):
    """Every centre line of a part, resampled every millimetre: points and radii."""
    out = []
    for piece in lines.values():
        for line in piece:
            p = np.array(line, float)
            seg = np.linalg.norm(np.diff(p[:, :3], axis=0), axis=1)
            s = np.concatenate([[0], np.cumsum(seg)])
            t = np.arange(0, s[-1] + step, step).clip(0, s[-1])
            out.append(np.stack([np.interp(t, s, p[:, k]) for k in range(4)], axis=1))
    return np.vstack(out)


def ends(lines):
    return np.array([line[i] for piece in lines.values() for line in piece for i in (0, -1)], float)


def lines_of(eid):
    """the right one of a pair, or the vessel that has no side"""
    return LINES.get(eid + '_r') or LINES.get(eid)


bad = 0
for a, typ, b in D.LINKS:
    pa, pb = lines_of(a), lines_of(b)
    if pa is None or pb is None:
        continue
    e, d = ends(pa), dense(pb)
    gap = np.linalg.norm(e[:, None, :3] - d[None, :, :3], axis=2) - e[:, None, 3] - d[None, :, 3]
    # a vessel that continues another, or receives it, may also meet it end to end from the other side
    e2, d2 = ends(pb), dense(pa)
    gap2 = np.linalg.norm(e2[:, None, :3] - d2[None, :, :3], axis=2) - e2[:, None, 3] - d2[None, :, 3]
    g = min(gap.min(), gap2.min()) if typ != 'branch_of' else gap.min()
    ok = g <= SLACK
    bad += not ok
    if not ok or '-v' in sys.argv:
        print(('ok  ' if ok else 'FAIL'), f'{a} {typ} {b}: nearest end {max(g, 0) * 1000:.1f} mm away')
print(f'links checked against the drawing: {sum(1 for a, t, b in D.LINKS if lines_of(a) and lines_of(b))}, not met: {bad}')
sys.exit(1 if bad else 0)
