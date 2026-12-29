"""Coccygeus, drawn on the pelvic side of the sacrospinous ligament.

The Z-Anatomy part lay behind that ligament, and the sacrotuberous ligament ran through its back. The textbook order from the
pelvis backwards is muscle, sacrospinous ligament, sacrotuberous ligament: the muscle lies "anterior to the sacrospinous
ligament", which is "in relation, anteriorly, with the Coccygeus" (Gray, twice; Radiopaedia; Kenhub). Its two ends stay where
they were:

  apex      the pelvic face of the ischial spine
  base      the margin of the lowest piece of the sacrum and of the coccyx, on the pelvic side of the ligament's end

It is a thin fan between the two. Everything is measured on the models (Floor), in the ligament's own directions: along it
towards the coccyx, across it upwards, out of it into the pelvis; `height` is the last of the three. The sheet lies on the
ligament (CLEAR), its upper border faces piriformis, across the gap through which the nerves and vessels leave the pelvis. Its
lower border laps over the hind edge of levator ani, on its pelvic side, so that the floor of the pelvis has no slit there: it
curves round the ligament's lower edge down to that muscle, and towards the coccyx, where the hindmost slip of levator ani
covers it, it passes behind the slip, as the source had it, and reaches the coccyx where that muscle does. Wherever the room
is smaller than its thickness, the muscle gets thinner. The lighter models hold the same fan at fewer places, each fitted
between the neighbours of its own level. The left side is the right one mirrored.

    python3 tools/trunk_muscles/coccygeus.py            the muscle into the three model files of pelvic_muscles and the manifest
    python3 tools/trunk_muscles/coccygeus.py --check    measures the stored muscle against its neighbours; exit 1 on a fault

Afterwards: the painted ends (tools/soft_landmarks/build.py pelvic_muscles --only ...) and the Plays (tools/motions)."""
import os
import sys

import numpy as np
from scipy.ndimage import gaussian_filter, gaussian_filter1d, maximum_filter1d

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import chest_wall as CW  # noqa: E402
import quadratus as QL  # noqa: E402

unit, smooth_step = CW.unit, QL.smooth_step
PART = 'coccygeus'
SPINE = (-11.5, -21.5)              # mm, the ischial spine in the ligament's directions (along, up): the middle of the fan
APEX = ((-16.2, -21.8), (-11.0, -21.9))     # ... and the two ends of the line on its pelvic face from which the muscle comes
ANGLES = (68.0, 16.2)               # degrees: the directions of the fan's upper and lower border (0: along the ligament)
SAG = 1.2                           # mm, how far the upper border stands back from a straight line
LAP = 1.3                           # mm, how far the lower border goes beyond a straight line, over the hind edge of levator ani
LAPS = (0.06, 0.45, 0.72)           # shares of that border's length: it does so in full from the first to the second, and not at all from the third on, where it passes behind the slip
FOOT = (2.5, 0.86)                  # mm, how far the lower corner of its base goes down the margin of the coccyx, to where levator ani is fastened; from this share of the length on
THICK = 4.0                         # mm, the muscle in the middle of its length
RIM = 1.2                           # mm, its borders
ALONG = ((0.0, 0.36), (0.1, 0.62), (0.25, 0.95), (0.4, 1.0), (0.65, 0.92), (0.85, 0.62), (1.0, 0.42))      # its thickness from the spine to the base, share of THICK
OVER = 2.0                          # mm, how far inside the bones' margin the middle of its base lies
SINK = 0.7                          # mm, how deep its two ends sit in the bone
BESIDES = 4.0                       # degrees: its base reaches as far as the bone's margin asks for this far to either side, so that no gap is left at a corner of the bone
CLEAR = 0.3                         # mm, the least room to a neighbour
SLOPE, STEEP = 0.35, 0.8            # mm in every mm: how steeply its hind and its pelvic face go down behind the slip of levator ani
SOFT, LEAST = 0.6, 0.8              # mm: how round the bend of its pelvic face is there; its least thickness
GRID = {'full': (18, 14), 'medium': (9, 7), 'low': (5, 4)}      # quads along and across each face
FINE = 4                            # the room is measured over a grid this many times as fine
LIGAMENT, FLOOR = 'lig.sacrospinous_r', 'muscle.levator_ani_r'
BESIDE = (LIGAMENT, FLOOR, 'lig.sacrotuberous_r', 'lig.anterior_sacrococcygeal', 'lig.lateral_sacrococcygeal_r', 'muscle.piriformis_r', 'muscle.obturator_internus_r', 'muscle.gluteus_maximus_r')
HOLDS = ('hip_bone_r', 'sacrum', 'coccyx', 'lig.sacrococcygeal')        # (the last: the disc between the two)


class Floor(QL.Loin):
    """what the muscle lies between, in mm, under the names of the right side; side 'l': the left side seen in a mirror"""
    PACKS = ('pelvis', 'pelvis_ligaments', 'pelvic_muscles', 'lower_limb_muscles')

    def __init__(self, level='full', side='r'):
        super().__init__(level, side); v = self.mesh(LIGAMENT).vertices; self.middle = v.mean(0); w = np.linalg.svd(v - self.middle, full_matrices=False)[2]
        along, out = w[0] * np.sign(w[0][0]), w[2] * np.sign(w[2][2]); self.axes = np.stack([along, np.cross(out, along), out])
        q = np.stack(np.meshgrid(np.arange(-30, 50, 0.7), np.arange(-30, 20, 0.7), indexing='ij'), -1).reshape(-1, 2); lo = self.heights([FLOOR], q)[1]; lig = self.heights([LIGAMENT], q)[0]
        self.slip = q[np.isfinite(lo) & (q[:, 1] > -5) & (q[:, 0] > 0), 0].min() - 0.7; edge = np.array(SPINE) + 50 * way(ANGLES[1]) - APEX[1]; under = np.isfinite(lo) & (q[:, 0] > self.slip) & ((q - APEX[1]) @ [-edge[1], edge[0]] > 0); on = np.isfinite(lig)
        self.behind, self.before = (q[under], lo[under]), (q[on], lig[on])      # the hind face of the hindmost slip of levator ani; the pelvic face of the ligament

    def place(self, q, h):
        """the points at the places q (along, up) of the ligament's plane, h high"""
        return self.middle + np.concatenate([q, np.asarray(h)[..., None]], -1) @ self.axes

    def heights(self, names, q):
        """how high the pelvic and the hind face of the things stand over the places q (nan: nothing there)"""
        flat = q.reshape(-1, 2); hi = np.full(len(flat), np.nan); lo = hi.copy(); far = 60.0
        for m in self.near(names):
            p, ray, _ = m.ray.intersects_location(self.place(flat, np.full(len(flat), far)), np.tile(-self.axes[2], (len(flat), 1)), multiple_hits=True); h = (p - self.middle) @ self.axes[2]
            np.fmax.at(hi, ray, h); np.fmin.at(lo, ray, h)
        return hi.reshape(q.shape[:-1]), lo.reshape(q.shape[:-1])


def filled(y):
    """the row of numbers y with its gaps (nan) bridged in straight lines"""
    i = np.arange(len(y)); k = np.isfinite(y); return np.interp(i, i[k], y[k])


def way(angle):
    a = np.radians(angle); return np.stack([np.cos(a), np.sin(a)], -1)


# ---------------------------------------------------------------- the fan: its places, its middle sheet, its two faces
def base(L, angle):
    """where the fan meets the margin of the sacrum and the coccyx in each direction: how far from the spine it ends, and how high the
    middle of the muscle stands there"""
    s = np.arange(20, 62, 0.25); q = np.array(SPINE) + s[None, :, None] * way(angle)[:, None]; top, bottom = L.heights(HOLDS[1:], q); half = THICK * ALONG[-1][1] / 2; step = abs(angle[1] - angle[0]); some = np.isfinite(top)
    first = np.where(some.any(1), s[some.argmax(1)], np.nan); first[np.abs(first - gaussian_filter1d(filled(first), 8 / step, mode='nearest')) > 4] = np.nan; first = filled(first)      # (nan: a notch between the bones, which a ligament bridges)
    slip = np.where((q[..., 0] > L.slip) & (np.abs(s - first[:, None] - OVER / 2 + 1) < OVER / 2 + 1), L.heights([FLOOR], q)[1], np.nan); at = lambda t, x: np.array([np.interp(y, s[k], u[k]) if (np.abs(s[k] - y) < 0.5).any() else np.nan for y, u, k in zip(x, t, some)])      # noqa: E731
    high = gaussian_filter1d(filled(np.fmin(at(top, first + OVER), np.nan_to_num(slip, nan=np.inf).min(1) - CLEAR - half)), 3 / step, mode='nearest'); on = (s >= first[:, None]) & some & (np.nan_to_num(top, nan=-np.inf) >= high[:, None])
    end = np.minimum(np.where(on.any(1), s[on.argmax(1)], np.inf), first + OVER)                 # (it goes on until the bone stands higher than itself, there and a little to both sides)
    return maximum_filter1d(end, 2 * int(np.ceil(BESIDES / step)) + 1, mode='nearest') + SINK, np.fmax(high, filled(at(bottom, first + OVER)) + half)


def fan(n, k, angle, end):
    """(n + 1) rows of places from the spine to the base, (k + 1) in each from the upper border to the lower one"""
    t = np.linspace(0, 1, k + 1)[None, :, None]; s = np.linspace(0, 1, n + 1)[:, None, None]; a, b = np.array(APEX); start = a + (b - a) * t; stop = np.array(SPINE) + (end[:, None] * way(angle))[None]
    def clockwise(j):                        # across the j-th line of the fan: into it from the upper border, out of it from the lower one
        x, y = unit(stop[0, j] - start[0, j]); return np.array([y, -x])
    over = LAP * smooth_step(s / LAPS[0]) * (1 - smooth_step((s - LAPS[1]) / (LAPS[2] - LAPS[1]))) * smooth_step((t - 0.7) / 0.3) + FOOT[0] * smooth_step((s - FOOT[1]) / (1 - FOOT[1])) * smooth_step((t - 0.6) / 0.4)
    return start + (stop - start) * s + clockwise(0) * SAG * np.sin(np.pi * s) * (1 - smooth_step(t / 0.35)) + clockwise(-1) * over


def thickness(n, k):
    """the thickness it should have at every place of the fan"""
    t = np.linspace(0, 1, k + 1); mid = np.interp(np.linspace(0, 1, n + 1), *np.array(ALONG).T) * THICK; return np.minimum(RIM, mid)[:, None] + (mid - RIM).clip(0)[:, None] * (1 - (2 * t[None] - 1) ** 2) ** 0.6


def room(L, q, thick):
    """over the places q the least height of the muscle's hind face (it lies on the ligament, and on the hind edge of levator ani),
    the greatest one (it goes down behind the hindmost slip of that muscle in good time, as far as the ligament lets it), and the
    greatest height of its pelvic face"""
    d = lambda P: np.linalg.norm(q[..., None, :] - P[0], axis=-1)                               # noqa: E731
    slip, away = d(L.behind), d(L.before); hi, lo = L.heights([FLOOR], q); on = q[..., 0] > L.slip
    ground = np.nan_to_num(np.fmax(L.heights([LIGAMENT], q)[0], np.where(on, np.nan, hi)), nan=-np.inf) + CLEAR; under = (L.behind[1] + SLOPE * slip).min(-1) - CLEAR - thick
    return ground, np.where(on & np.isfinite(lo), under, np.maximum(under, (L.before[1] - SLOPE * away).max(-1) + CLEAR)), (L.behind[1] + STEEP * slip).min(-1) - CLEAR


def lower_border(L, edge):
    """how high the hind face stands along the lower border: close over the hind edge of levator ani (measured under the border and a
    millimetre beyond it), then behind the slip"""
    along = unit(edge[-1] - edge[0]); up = np.array([-along[1], along[0]]); s = CW.way_along(edge); ground, roof, _ = room(L, edge, RIM); beside = L.heights([FLOOR], edge[:, None] - np.arange(0, 1.1, 0.25)[:, None] * up)[0]
    level = np.nan_to_num(beside, nan=-np.inf).max(1) + CLEAR; level[(edge[:, 0] > L.slip - 5) | ~np.isfinite(level)] = np.nan; level = np.where(edge[:, 0] > L.slip, roof, level)
    return CW.soft(np.maximum(np.minimum(filled(level), roof), ground), 1.5 * len(s) / s[-1])


def relaxed(q, h, ground, roof, free, rounds=3000):
    """the heights h drawn taut over the places q where `free`, between ground and roof (the ground wins)"""
    d = lambda a, b: 1 / np.maximum(np.linalg.norm(q[a] - q[b], axis=-1), 0.5)            # noqa: E731
    al, ac = d(np.s_[1:], np.s_[:-1]), d(np.s_[:, 1:], np.s_[:, :-1]); W = np.zeros_like(h); W[1:] += al; W[:-1] += al; W[:, 1:] += ac; W[:, :-1] += ac
    turn = np.add.outer(*map(np.arange, h.shape)) % 2; h = h.copy()
    for _ in range(rounds):
        far = 0.0
        for c in (0, 1):                      # (every other place at a time, as on a chessboard, each a little beyond the mean of its neighbours)
            g = np.zeros_like(h); g[1:] += al * h[:-1]; g[:-1] += al * h[1:]; g[:, 1:] += ac * h[:, :-1]; g[:, :-1] += ac * h[:, 1:]; g = np.maximum(np.minimum(h + 1.9 * (g / W - h), roof), ground)
            k = free & (turn == c); far = max(far, np.abs(g - h)[k].max()); h[k] = g[k]
        if far < 1e-4:
            break
    return h


def faces(L):
    """over a fine fan: its places, how high the muscle's hind and its pelvic face stand there, and the limits of the two"""
    n, k = np.array(GRID['full']) * FINE; angle = np.linspace(*ANGLES, k + 1); end, high = base(L, angle); q = fan(n, k, angle, end); thick = thickness(n, k); ground, roof, most = room(L, q, thick)
    start = filled(L.heights(HOLDS[:1], q[0])[0]) - SINK; high = high - thick[-1] / 2; h = start + (high - start) * np.linspace(0, 1, n + 1)[:, None]
    u = np.linspace(0, 1, n + 1); level = lower_border(L, q[:, -1]); h[:, -1] = level + (start[-1] - level[0]) * (1 - smooth_step(u / 0.1)) + (high[-1] - level[-1]) * (1 - smooth_step((1 - u) / 0.1))
    free = np.zeros_like(h, bool); free[1:-1, :-1] = True; hind = relaxed(q, h, ground, roof, free)
    front = gaussian_filter(-SOFT * np.logaddexp(-(hind + thick) / SOFT, -most / SOFT), FINE, mode='nearest'); return q, gaussian_filter(hind, FINE / 2, mode='nearest'), front, ground, most      # (a bend that runs aslant over the rows has to be as wide as they are)


def lifted(h, ground, i, j, rounds=60):
    """the heights h of a wide grid, raised until the faces between its points clear the ground, which is given over a finer one; i, j:
    where the finer one's rows and columns lie in the wide one"""
    a, b = np.floor(i).astype(int).clip(0, h.shape[0] - 2), np.floor(j).astype(int).clip(0, h.shape[1] - 2); h = h.copy()
    for _ in range(rounds):
        short = (ground - QL.sampled(h[..., None], i, j)[..., 0]).clip(0); need = np.zeros_like(h)
        if short.max() < 0.02:
            break
        for da, u in ((0, 1 - (i - a)), (1, i - a)):
            for db, v in ((0, 1 - (j - b)), (1, j - b)):
                np.maximum.at(need, np.ix_(a + da, b + db), short * (np.outer(u, v) > 0.1))
        h[1:-1] += 0.5 * np.maximum(need, 1.5 * gaussian_filter(need, 1.0, mode='nearest'))[1:-1]        # (what lies round about goes with it, so that no bump comes of it; the two ends stay in their bones)
    return h


def body(level):
    """points (mm), triangles and shape normals of the right muscle at a level of detail, among the neighbours of that level"""
    L = Floor(level); q, hind, front, ground, most = faces(L); n, k = GRID[level]; r, c = np.linspace(0, q.shape[0] - 1, n + 1), np.linspace(0, q.shape[1] - 1, k + 1); i, j = np.linspace(0, n, q.shape[0]), np.linspace(0, k, q.shape[1])
    wide = lambda x: QL.sampled(x[..., None], r, c)[..., 0]; hind = lifted(wide(hind), ground, i, j)                       # noqa: E731
    front = np.maximum(-lifted(-wide(front), -most, i, j), hind + np.minimum(wide(thickness(q.shape[0] - 1, q.shape[1] - 1)), LEAST)); return CW.shell(*(L.place(QL.sampled(q, r, c), x) for x in (front, hind)))


# ---------------------------------------------------------------- the stored muscle among its neighbours
DEEP = {'full': 0.3, 'medium': 0.8, 'low': 1.4}       # mm the muscle and a neighbour it is not fastened to may lie in one another
HELD = 4.0                                            # ... and the bones it is fastened to


def check():
    """the stored muscle of both sides against its neighbours as they are now, and which of the two, muscle and ligament, stands on the
    pelvic side"""
    from lumbar_part import lies_in
    bad = []; q = np.stack(np.meshgrid(np.arange(-30, 50, 1.0), np.arange(-30, 20, 1.0), indexing='ij'), -1).reshape(-1, 2)
    for level in CW.LEVELS:
        for side in 'rl':
            L = Floor(level, side); pid = f'muscle.{PART}_r'; m = L.mesh(pid); p = QL.spots(m); most = (0.0, '')
            for other in BESIDE + HOLDS:
                if other in L.raw:
                    b = L.mesh(other); deep = max(QL.depth(b, p, lies_in), QL.depth(m, QL.spots(b), lies_in)); held = other in HOLDS; most = max(most, (deep, other)) if not held else most
                    if deep > (HELD if held else DEEP[level]) or (held and not deep and other in ('hip_bone_r', 'coccyx')):
                        bad.append(f'{level} {side}: {deep:.1f} mm in {other}')
            over = L.heights([pid], q)[0] - L.heights([LIGAMENT], q)[0]; over = over[np.isfinite(over)]
            print(f'{level} {side}: deepest in a neighbour %.2f mm %s; in front of the ligament at %d of %d places' % (most[0], most[1], (over > 0).sum(), len(over)))
            if (over <= 0).any() or len(over) < 200:
                bad.append(f'{level} {side}: not on the pelvic side of the ligament')
    print('COCCYGEUS IN FRONT OF THE SACROSPINOUS LIGAMENT:', 'PASS' if not bad else 'FAIL (' + '; '.join(bad) + ')'); sys.exit(1 if bad else 0)


def main():
    if '--check' in sys.argv:
        check()
    CW.write(lambda name, level: [body(level)], [PART], lambda name: 'drawn on the app\'s bones (tools/trunk_muscles/coccygeus.py)', 'pelvic_muscles')


if __name__ == '__main__':
    main()
