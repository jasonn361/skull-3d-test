"""Step 6: what lies against the pericardium, settled on it.

The source lungs, bronchi and oesophagus touch the source heart with no room left for its sac (the lungs dip up
to 5 mm into where the sac lies). Each such piece has its surface there moved out to CLEAR off the pericardium;
the points round the place follow, less with distance, so that a hollow wall keeps its thickness and the piece
keeps its own mesh (the lungs' segment patches stay as they are).

Run: /tmp/bvenv/bin/python -I tools/organs/neighbours.py [WORK]
Out: WORK/settled.npz (the five lobes, the airway pieces, the oesophagus), WORK/settled_report.json"""
import sys, os, json
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sdf  # noqa: E402
from sources import WORK as WORK_DEFAULT, load_src, safe, LOBES  # noqa: E402

# how far outside the pericardium a neighbour's surface is kept (metres): the lungs leave room for the pleura
CLEAR_LUNG, CLEAR = 0.0012, 0.0004
SPREAD = 0.004            # a move fades out over this distance round the points that had to move


def settle(v, at, clear, spread=SPREAD):
    """Move the points nearer than `clear` to a closed surface (or inside it) out to that distance; the points
    round them follow, less with distance. at = sdf.signed_closest(surface). Returns (vertices, report)."""
    v = np.asarray(v, dtype=np.float64)
    moved, far = 0, 0.0
    for _ in range(4):
        S, N = at(v)
        need = clear - S
        bad = np.flatnonzero(need > 1e-6)
        if not len(bad):
            break
        tree = cKDTree(v[bad])
        step = np.zeros_like(v)
        for i, near in enumerate(tree.query_ball_point(v, spread)):
            if near:
                near = np.asarray(near)
                d = np.linalg.norm(v[bad[near]] - v[i], axis=1)
                w = need[bad[near]] * (1 - (d / spread) ** 2) ** 2
                k = int(np.argmax(w))
                step[i] = w[k] * N[bad[near[k]]]
        v = v + step
        moved = max(moved, int((np.linalg.norm(step, axis=1) > 1e-6).sum())); far = max(far, float(need.max()))
    left = float((clear - at(v)[0]).max())
    return v, {'points_moved': moved, 'furthest_mm': round(far * 1000, 2), 'short_of_clear_mm': round(max(left, 0) * 1000, 2)}


if __name__ == '__main__':
    WORK = sys.argv[1] if len(sys.argv) > 1 else WORK_DEFAULT
    p = np.load(os.path.join(WORK, 'pericardium.npz'))
    at = sdf.signed_closest(p['pericardium__v'], p['pericardium__f'])
    air = np.load(os.path.join(WORK, 'airway.npz'))
    todo = [(safe(n), load_src(n, WORK)[:2], CLEAR_LUNG) for n in LOBES]
    todo += [(k, (air[k + '__v'], air[k + '__f']), CLEAR) for k in sorted({n[:-3] for n in air.files if n.endswith('__v')})]
    todo += [('Oesophagus', load_src('Oesophagus', WORK)[:2], CLEAR)]
    out, report = {}, {}
    for key, (v, f), clear in todo:
        w, rep = settle(v, at, clear)
        out[key + '__v'] = w; out[key + '__f'] = np.asarray(f, dtype=np.int32)
        report[key] = rep
        print(key, rep, flush=True)
    np.savez_compressed(os.path.join(WORK, 'settled.npz'), **out)
    json.dump(report, open(os.path.join(WORK, 'settled_report.json'), 'w'), indent=1)
