"""The ligaments between the sacrum and the coccyx that the source atlas does not have (thread "Fix overlapping
ligaments", 2026-12-23): shaped on the app's own sacrum and coccyx (models/pelvis) and the disc between them (the source
atlas's own, as models/pelvis_ligaments holds it), from the descriptions that two sources each agree on (Kenhub
"Sacrococcygeal joint", Wikipedia's pages of the four ligaments after Gray 1918, Elsevier Complete Anatomy; the list with
every source: /mnt/project-files/ligaments/missing/plan.md):

  anterior sacrococcygeal ligament              down the front of the last sacral body, over the joint, onto the front of the
                                                coccyx; the downward end of the anterior longitudinal ligament
  deep posterior sacrococcygeal ligament        down the back of the last sacral body inside the end of the sacral canal, over
                                                the joint, onto the back of the coccyx; the downward end of the posterior
                                                longitudinal ligament
  superficial posterior sacrococcygeal ligament from the edge of the sacral hiatus (the arch above it and the two sacral horns)
                                                to the horns and the back of the coccyx; it roofs the end of the sacral canal
  lateral sacrococcygeal ligaments (right, left) from the lower outer angle of the sacrum to the transverse process of the
                                                first piece of the coccyx; with the bones it rings the gap that the front
                                                branch of the fifth sacral nerve leaves through

Each is a thin sheet or a flat band with both ends on the bone. This is only the source shape: the layout in the real order
of the layers (bone, disc, ligament, ligament on it) is the refit's (tools/ligaments/refit/fit/fit_pelvis.py).
Output: /tmp/lig/sc/sacrococcygeal.npz (app coordinates, m) and, with two file names, a copy of the source file holding
the new objects for tools/muscles (LAYER=ligament REGION=pelvis):

    /tmp/bvenv/bin/python tools/ligaments/sacrococcygeal.py [Startup.blend out.blend]
"""
import os, sys
import numpy as np
import trimesh
from scipy.interpolate import PchipInterpolator

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shapes import MM, parts, tube, loft_rows, to_blend

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
LIFT = 0.5 * MM
B = parts(os.path.join(ROOT, 'models/pelvis/pelvis_full.glb'))
SA, CO = B['sacrum'], B['coccyx']
DISC = parts(os.path.join(ROOT, 'models/pelvis_ligaments/ligaments_full.glb'))['lig.sacrococcygeal']
BONE = trimesh.util.concatenate([SA, CO, DISC])


def hits(x, y, z0, fwd):
    """where the line through (x, y), from z0 on forwards or backwards, meets bone or disc: z of every crossing, nearest first"""
    o = np.c_[x, y, np.full(len(x), z0)]
    loc, ray, _ = BONE.ray.intersects_location(o, np.tile([0, 0, 1.0 if fwd else -1.0], (len(x), 1)), multiple_hits=True)
    return [np.sort(loc[ray == i][:, 2])[:: 1 if fwd else -1] for i in range(len(x))]


def laid(ys, half, z0, fwd, nu=9):
    """rows of a sheet laid on what the lines from z0 meet first, from the first height to the last; half(y): its half width.
    A height where a line meets nothing takes what lies above and below it"""
    rows = []
    for y in ys:
        x = np.linspace(-half(y), half(y), nu)
        rows.append(np.c_[x, np.full(nu, y), [h[0] if len(h) else np.nan for h in hits(x, np.full(nu, y), z0, fwd)]])
    rows = np.array(rows)
    for c in range(nu):
        z = rows[:, c, 2]
        ok = ~np.isnan(z)
        rows[:, c, 2] = np.interp(ys[::-1], ys[ok][::-1], z[ok][::-1])[::-1]
    rows[:, :, 2] += -LIFT if fwd else LIFT
    return rows


def taut(rows, back):
    """every line of the sheet from top to bottom drawn tight over what it lies on: it spans a hollow instead of dipping into it"""
    t = -rows[:, 0, 1]   # (rising along the line)
    for c in range(rows.shape[1]):
        h = -rows[:, c, 2] if back else rows[:, c, 2]   # (height over the bone's side: the upper hull of it is the tight line)
        hull = []
        for i in range(len(t)):
            while len(hull) > 1 and (t[hull[-1]] - t[hull[-2]]) * (h[i] - h[hull[-2]]) - (h[hull[-1]] - h[hull[-2]]) * (t[i] - t[hull[-2]]) >= 0:
                hull.pop()
            hull.append(i)
        h = np.interp(t, t[hull], h[hull])
        rows[:, c, 2] = -h if back else h
    return rows


def heights(top, bottom, step=1.8):
    """the heights of a sheet's rows, closer together at its two rounded ends"""
    end = [0, 0.25, 0.7, 1.4, 2.4, 3.6]
    mid = np.linspace(top - 5.2, bottom + 5.2, max(3, int(round((top - bottom - 10.4) / step)) + 1))
    return np.r_[[top - e for e in end], mid, [bottom + e for e in end[::-1]]] * MM


def rounded(half, top, bottom, r_top, r_bottom):
    """half widths of a sheet that ends in a round edge on the bone, not in a cut with two corners (mm)"""
    def f(y):
        w = half(y)
        for s, r in ((top - y / MM, r_top), (y / MM - bottom, r_bottom)):
            if s < r:
                w = min(w, half(y) - (r - np.sqrt(max(0.0, r * r - (r - s) ** 2))) * MM)
        return max(w, 0.8 * MM)
    return f


BACK, FRONT, CANAL = -0.2, 0.05, -86.6 * MM   # where the lines start: behind the bones, in front of them, inside the end of the sacral canal


def build():
    out = {}
    mm = lambda *a: np.array(a, float) * MM

    def smooth(pts):
        p = PchipInterpolator([q[0] for q in pts][::-1], [q[1] for q in pts][::-1])
        lo, hi = pts[-1][0], pts[0][0]
        return lambda y: float(p(np.clip(y / MM, lo, hi))) * MM

    # ---- front: from the last sacral body over the joint to the second piece of the coccyx
    half = rounded(smooth([(880, 6.2), (872, 5.6), (862, 4.9), (843, 3.6)]), 880, 843, 5.0, 2.9)
    out['anterior_sacrococcygeal'] = loft_rows(taut(laid(heights(880, 843), half, FRONT, False), False), 1.0 * MM)
    # ---- back, deep: on the back of the last sacral body (the floor of the canal's end), over the joint, onto the coccyx between its horns
    half = rounded(smooth([(884, 3.6), (851, 3.0)]), 884, 851, 2.6, 2.2)
    out['deep_posterior_sacrococcygeal'] = loft_rows(taut(laid(heights(884, 851), half, CANAL, True, nu=7), True), 0.8 * MM)
    # ---- back, superficial: from the arch over the hiatus and the two sacral horns, free over the canal's end, to the horns and the back of the coccyx
    ys = heights(887.5, 845.5)
    half = rounded(smooth([(887.5, 9.3), (874, 9.3), (866, 9.0), (858, 8.4), (852, 7.0), (845.5, 5.2)]), 887.5, 845.5, 7.2, 4.2)
    rows = laid(ys, half, BACK, True, nu=13)
    # (stretched between the horns of both bones: level with them, it never dips into the hiatus or between the coccyx's horns)
    top = float(rows[:4, :, 2].min()) / MM
    level = smooth([(887.5, top), (881, min(top, -91.4)), (874, -90.3), (866, -88.6), (857, -86.6), (853, -85.0), (849, -83.2), (845.5, -82.4)])
    for r, y in enumerate(ys):
        rows[r, :, 2] = np.minimum(rows[r, :, 2], level(y))
    for c in range(rows.shape[1]):   # (no step where it comes to lie on the bone)
        z = rows[:, c, 2].copy()
        for _ in range(8):
            z[1:-1] = (z[:-2] + 2 * z[1:-1] + z[2:]) / 4
        rows[1:-1, c, 2] = np.minimum(rows[1:-1, c, 2], z[1:-1])
    out['superficial_posterior_sacrococcygeal'] = loft_rows(rows, 0.9 * MM)
    # ---- sides: lower outer angle of the sacrum -> tip of the transverse process of the first piece of the coccyx
    sv, cv = SA.vertices, CO.vertices
    for side, sg in (('r', -1), ('l', 1)):
        q = sv[(sv[:, 1] > 880 * MM) & (sv[:, 1] < 885 * MM)]
        a = q[np.argmax(sg * q[:, 0])]
        q = cv[cv[:, 1] > 848 * MM]
        t = q[np.argmax(sg * q[:, 0])]
        p0, p1 = a + mm(-sg * 1.2, 0.8, 0), t + mm(-sg * 1.2, 0.6, 0)   # (both ends a little way onto the bone)
        d = (p1 - p0) / np.linalg.norm(p1 - p0)
        out[f'lateral_sacrococcygeal_{side}'] = tube(np.array([p0 + (p1 - p0) * s for s in np.linspace(0, 1, 12)]), 2.4 * MM, 0.6 * MM, up=np.cross(d, [0, 0, 1.0]))
    return out


NAMES = {   # object names in the blend (Z-Anatomy style)
    'anterior_sacrococcygeal': 'Anterior sacrococcygeal ligament (built)',
    'deep_posterior_sacrococcygeal': 'Deep posterior sacrococcygeal ligament (built)',
    'superficial_posterior_sacrococcygeal': 'Superficial posterior sacrococcygeal ligament (built)',
    'lateral_sacrococcygeal_r': 'Lateral sacrococcygeal ligament (built).r',
    'lateral_sacrococcygeal_l': 'Lateral sacrococcygeal ligament (built).l'}

if __name__ == '__main__':
    out = build()
    os.makedirs('/tmp/lig/sc', exist_ok=True)
    np.savez('/tmp/lig/sc/sacrococcygeal.npz', **{k + '_v': m.vertices for k, m in out.items()}, **{k + '_f': m.faces for k, m in out.items()})
    for k, m in out.items():
        d = [trimesh.proximity.closest_point(b, m.vertices)[1].min() for b in (SA, CO)]
        print(k, len(m.faces), 'tris | watertight', m.is_watertight, '| closest to sacrum/coccyx mm', np.round(np.array(d) / MM, 2),
              '| bbox mm', np.round(m.bounds / MM, 1).tolist())
    if len(sys.argv) > 2:
        to_blend(out, NAMES, sys.argv[1], sys.argv[2])
