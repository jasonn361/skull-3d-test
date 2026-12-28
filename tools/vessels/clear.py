"""No vessel is left inside a bone.

Z-Anatomy's vessel lines and this model's bones do not fit everywhere: in places a line runs a few millimetres under a
bone's surface (the great saphenous vein along the shin, the dorsalis pedis artery over the medial cuneiform, the
digital vessels of the toes). A vessel lies on a bone, never in it, so before anything is built from the lines:

1. Every point whose tube reaches into a bone is moved straight out of it by the nearest way, to where the tube rests
   MARGIN off the surface. The move is eased in and out along the line, so the vessel rises onto the bone instead of
   stepping.
2. An end that sits on another vessel of its kind (a branch on its parent, a vessel on the one it continues) follows
   that vessel's move, so every junction stays a junction.

Only what has to move moves: a line that touches no bone comes back exactly as Z-Anatomy drew it. The report gives, per
line moved, how far, and what is left over (a vessel between two bones that are closer together than it is thick).

Used by build_paths.py:  za, report = clear.clear(za, objects, REGION)
On its own it prints the report:
    LAYER=vessel REGION=lower_limb /tmp/bvenv/bin/python -I tools/vessels/clear.py [ZA_LINES_JSON] [OUT_JSON]"""
import copy, json, os, sys
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from surf import FILES, Model, arc, even, step01  # noqa: E402

MARGIN = 0.0002     # the tube ends up 0.2 mm off the bone
STEP = 0.001        # lines are worked on at 1 mm


class Bones:
    def __init__(self, region):
        self.m = Model(FILES[region]['bones'] + FILES[region].get('near_bones', []))
        self.names = sorted(self.m.g)
        self.box = {b: (np.asarray(self.m.g[b].vertices).min(0), np.asarray(self.m.g[b].vertices).max(0)) for b in self.names}

    def need(self, P, R):
        """For every point, the move that brings its tube MARGIN outside each bone it reaches into."""
        D = np.zeros_like(P)
        pad = R.max() + 0.001
        for b in self.names:
            lo, hi = self.box[b]
            sel = np.where(np.all((P >= lo - pad) & (P <= hi + pad), axis=1))[0]
            if not len(sel):
                continue
            S = self.m(b)
            q, d = S.closest(P[sel])
            near = d < R[sel] + MARGIN
            if not near.any():
                continue
            idx = sel[near]
            ins = S.inside(P[idx])
            n = P[idx] - q[near]
            n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
            n[ins] *= -1
            sd = np.where(ins, -d[near], d[near])
            D[idx] += n * (R[idx] + MARGIN - sd)[:, None]
        return D


def lift(bones, P, R, w, rounds=10):
    P = P.copy()
    for _ in range(rounds):
        D = bones.need(P, R) * w[:, None]
        if np.abs(D).max() < 2e-5:
            break
        P += D
    return P


def eased(E, n):
    """The move along the line, spread over its neighbours (the ends keep theirs)."""
    E = E.copy()
    for _ in range(n):
        E[1:-1] = 0.25 * E[:-2] + 0.5 * E[1:-1] + 0.25 * E[2:]
    return E


def one(bones, P0, J, R, w):
    """One line: its junction shift J, then out of the bones, eased."""
    start = P0 + J
    P = lift(bones, start, R, w)
    E = P - start
    flips = int(sum(1 for a, b in zip(E[:-1], E[1:]) if np.linalg.norm(a) > 3e-4 and np.linalg.norm(b) > 3e-4 and a @ b < 0))
    if np.abs(E).max() < 1e-6:
        return start, flips
    P = lift(bones, start + eased(E, 12) * w[:, None], R, w)
    P = lift(bones, start + eased(P - start, 2) * w[:, None], R, w, rounds=4)
    return P, flips


def kind(obj):
    return 'vein' if ('vein' in obj.lower() or 'venous' in obj.lower()) else 'artery'


def objects_of(parts):
    """The Z-Anatomy objects a part list draws from (its pieces' own notation, see build_paths.py)."""
    out = []
    for _, pieces in parts:
        for piece in pieces:
            if piece.startswith('built:'):
                continue
            for s in piece.replace('<', '+').replace('>', '+').split('+'):
                obj = s.partition('#')[0]
                if obj not in out and not obj.startswith('@'):
                    out.append(obj)
    return out


def clear(za, objects, region, log=None):
    bones = Bones(region)
    L = []
    for obj in objects:
        for k, line in enumerate(za[obj]['lines']):
            a = np.asarray(line, float)
            if len(a) < 2:
                continue
            P0 = even(a[:, :3], STEP)
            R = np.interp(arc(P0), arc(a), a[:, 3])
            L.append({'obj': obj, 'k': k, 'kind': kind(obj), 'P0': P0, 'R': R, 'J': np.zeros_like(P0), 'w': np.ones(len(P0)),
                      'rank': (float(a[:, 3].max()), float(arc(a)[-1]), obj, k), 'ends': {}, 'flips': 0})
    # which ends sit on which other line (found on Z-Anatomy's own lines)
    owner = np.concatenate([np.column_stack([np.full(len(l['P0']), i), np.arange(len(l['P0']))]) for i, l in enumerate(L)])
    tree = cKDTree(np.concatenate([l['P0'] for l in L]))
    for i, l in enumerate(L):
        for e in (0, len(l['P0']) - 1):
            p, best = l['P0'][e], None
            for c in tree.query_ball_point(p, 0.008):
                m, j = int(owner[c][0]), int(owner[c][1])
                o = L[m]
                d = float(np.linalg.norm(o['P0'][j] - p))
                if m == i or o['kind'] != l['kind'] or d > max(0.001, o['R'][j] + 0.0005):
                    continue
                inner = min(j, len(o['P0']) - 1 - j) * STEP > 0.002      # (on the other line's length, not on its end)
                if not inner and o['rank'] < l['rank']:
                    continue                                              # (end on end: the thinner follows the thicker)
                key = (inner, -d)
                if best is None or key > best[0]:
                    best = (key, m, j)
            if best:
                l['ends'][e] = (best[1], best[2])
                s = arc(l['P0'])
                s = s if e == 0 else s[-1] - s
                l['w'] = l['w'] * step01(s / max(0.002, L[best[1]]['R'][best[2]] + 0.001))
    for l in L:
        l['P'], l['flips'] = one(bones, l['P0'], l['J'], l['R'], l['w'])
    for sweep in range(6):
        worst, dirty = 0.0, []
        for l in L:
            for e, (m, j) in l['ends'].items():
                o = L[m]
                c = (o['P'][j] - o['P0'][j]) - l['J'][e]
                n = float(np.linalg.norm(c))
                if n < 5e-5:
                    continue
                worst = max(worst, n)
                s = arc(l['P0'])
                s = s if e == 0 else s[-1] - s
                l['J'] = l['J'] + c[None] * step01(1 - s / float(np.clip(8 * n, 0.006, 0.03)))[:, None]
                if l not in dirty:
                    dirty.append(l)
        for l in dirty:
            l['P'], l['flips'] = one(bones, l['P0'], l['J'], l['R'], l['w'])
        if log:
            log(f'  junction sweep {sweep}: {len(dirty)} lines follow, largest step {worst * 1000:.2f} mm')
        if not dirty:
            break
    out, report = copy.deepcopy(za), {}
    for l in L:
        move = np.linalg.norm(l['P'] - l['P0'], axis=1)
        if move.max() < 1e-6:
            continue
        left = float(np.linalg.norm(bones.need(l['P'], l['R']) * l['w'][:, None], axis=1).max())
        out[l['obj']]['lines'][l['k']] = np.round(np.column_stack([l['P'], l['R']]), 6).tolist()
        report.setdefault(l['obj'], {})[str(l['k'])] = {
            'moved_mm': round(float(move.max()) * 1000, 2), 'over_mm': int((move > 1e-4).sum()), 'of_mm': int(round(arc(l['P0'])[-1] * 1000)),
            'left_in_bone_mm': round(left * 1000, 2), 'changes_side': l['flips']}
    return out, report


if __name__ == '__main__':
    sys.path.insert(0, os.path.join(HERE, '..', 'muscles'))
    from config import PARTS, REGION  # noqa: E402
    args = [a for a in sys.argv[1:] if not a.startswith('-')]
    za = json.load(open(args[0] if args else '/tmp/vessels_za_lines.json'))
    new, rep = clear(za, objects_of(PARTS), REGION, log=print)
    for obj, ls in sorted(rep.items(), key=lambda kv: -max(v['moved_mm'] for v in kv[1].values())):
        for k, r in ls.items():
            print(f"{obj:55s} #{k:2s} moved up to {r['moved_mm']:5.2f} mm over {r['over_mm']:3d} of {r['of_mm']:3d} mm"
                  + (f", still {r['left_in_bone_mm']:.2f} mm in bone" if r['left_in_bone_mm'] > 0.05 else '')
                  + (f", changes side {r['changes_side']}x" if r['changes_side'] else ''))
    print(len(rep), 'objects,', sum(len(v) for v in rep.values()), 'lines moved')
    if len(args) > 1:
        json.dump(new, open(args[1], 'w'))
