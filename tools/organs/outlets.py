"""The thin wall between the heart's two outlets, shared between the two ventricles again (used by build_raw.py).

Behind the pulmonary opening the right ventricle's cone lies on the root of the aorta. In the source the linings of the
two ventricles come within a millimetre of each other there and cross, so heart.py, which gives every point of the wall
to the chamber with the nearest lining, gave its whole thickness to the left ventricle at one place and to the right one
just beside it: two round gaps of four millimetres, each showing the other chamber.

Within FULL of the line AXIS (through the two gaps) the two pieces now meet on the surface midway between the wall's
two faces; the change fades out at FADE. Round THIN the wall is at least LEAST thick, a millimetre for each ventricle,
and its faces, which stepped there from one lining to the other, are evened."""
import numpy as np
from scipy import ndimage

import sdf
from mouths import Opened

AXIS = np.array([[0.0256, 1.3122, 0.0338], [0.0268, 1.3165, 0.0318]])
ACROSS = np.array([0.50, 0.13, 0.855])                   # from the left ventricle's side of the wall to the right one's
ACROSS = ACROSS / np.linalg.norm(ACROSS)
FULL, FADE = 0.0036, 0.0066
THIN, LEAST = np.array([0.0264, 1.3145, 0.0330]), 0.0022
THIN_FULL, THIN_FADE = 0.0042, 0.0066
EVEN = 0.0008
BOX = 0.0030                                             # grid beyond FADE, so nothing is missing at its edge


def off_axis(p):
    """distance of the points p from the line AXIS"""
    a, b = AXIS
    t = np.clip((p - a) @ (b - a) / ((b - a) @ (b - a)), 0, 1)
    return np.linalg.norm(p - (a + t[:, None] * (b - a)), axis=1)


def fading(d, full, fade):
    """1 up to `full`, 0 from `fade` on"""
    x = np.clip((d - full) / (fade - full), 0, 1)
    return 1 - x * x * (3 - 2 * x)


class Shared:
    """right, left: (vertices, faces) of the two ventricles. field(side, grid, f) gives back the field f of one of them
    ('right' or 'left', below 0 inside) with the wall between the outlets shared anew"""

    def __init__(self, right, left):
        lo, hi = AXIS.min(0) - FADE - 2 * BOX, AXIS.max(0) + FADE + 2 * BOX
        whole = {'right': right, 'left': left}
        near = {s: f[((v[f].mean(1) > lo) & (v[f].mean(1) < hi)).all(1)] for s, (v, f) in whole.items()}
        winding = {s: sdf.winding(v, f) for s, (v, f) in whole.items()}
        off = {s: sdf.distance(whole[s][0], near[s]) for s in whole}
        self.signed = {s: (lambda p, s=s: np.where(winding[s](p) > 0.5, -1.0, 1.0) * off[s](p)) for s in whole}
        free = []                                        # the wall's own two faces: triangles that do not lie between the pieces
        for s, other in (('right', 'left'), ('left', 'right')):
            v, f = whole[s][0], near[s]; t = v[f]
            n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-20)[:, None]
            k = self.signed[other](t.mean(1) + 0.0001 * n) > 0.00005
            free.append((v, f[k], n[k] @ ACROSS))
        self.face = {}
        for s, sign in (('right', 1), ('left', -1)):
            vs, fs, at = [], [], 0
            for v, f, lean in free:
                vs.append(v); fs.append(f[sign * lean > 0.25] + at); at += len(v)
            self.face[s] = sdf.distance(np.concatenate(vs), np.concatenate(fs))

    def field(self, side, grid, field):
        near = grid.box(AXIS.min(0), AXIS.max(0), pad=FADE + BOX); at = np.flatnonzero(near.ravel()); p = grid.points(at)
        shape = tuple(int(near.any(axis=tuple(a for a in range(3) if a != k)).sum()) for k in range(3))
        even = lambda x: ndimage.gaussian_filter(x.reshape(shape), EVEN / grid.h).ravel()
        r, l = self.signed['right'](p), self.signed['left'](p); a, b = self.face['right'](p), self.face['left'](p)
        wall = np.minimum(r, l); touch = (np.abs(wall) < 0.0002) & (np.maximum(r, l) < 0.0003) & (np.minimum(a, b) > 0.0003)
        solid = (wall < 0) | touch                       # (touch: on the surface between the two pieces, inside the wall)
        wall = np.where(solid, -np.maximum(np.minimum(a, b), -wall), wall)
        to_right, to_left = np.where(~solid & (a < b), -a, a), np.where(~solid & (a >= b), -b, b)      # (below 0 beyond that face)
        midway, thick = even((to_right - to_left) / 2), even(to_right + to_left)
        k = 0.0004; thick = 0.5 * (thick + LEAST + np.sqrt((thick - LEAST) ** 2 + k * k))
        w = fading(np.linalg.norm(p - THIN, axis=1), THIN_FULL, THIN_FADE)
        wall = w * (np.abs(midway) - thick / 2) + (1 - w) * wall
        w = fading(off_axis(p), FULL, FADE)
        between = (1 if side == 'right' else -1) * (w * midway + (1 - w) * (r - l) / 2)
        out = field.copy(); o = out.reshape(-1); far = np.abs(field).max(); change = w > 0
        o[at[change]] = np.clip(np.maximum(wall, between), -far, far)[change]
        return out


def sharing(name, fitted):
    """for tidy(): how the chamber `name` shares that wall, and the left atrium's vein mouths (mouths.py; None for the right atrium);
    fitted(name) -> (vertices, faces) of a chamber"""
    if name == 'left_atrium':
        return Opened(*fitted(name))
    if not name.endswith('ventricle'):
        return None
    wall = Shared(fitted('right_ventricle'), fitted('left_ventricle'))
    return lambda grid, field: wall.field(name.split('_')[0], grid, field)
