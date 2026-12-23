# Cut views of single flat and irregular bones, from the app's own models: the shoulder blade (models/upper_limb), with the labrum of
# its glenoid cavity (models/upper_limb_ligaments) and the joint cartilage in it (its border from models/upper_limb_joint_cartilages).
# Two cuts through the bone, of each of which one side is shown, and a slice of one of them, enlarged.
# What the models do not hold (the compact and the spongy bone inside, the periosteum) and how thick the cartilage is comes from
# published measurements where there are any: facts_research_15.json, block "measures". Everything in metres.
import json
import os

import numpy as np
import shapely
from scipy.spatial import cKDTree
from shapely.geometry import LineString, box
from shapely.ops import unary_union

from cut_face import DEEP, _area
from femur_cut import read_part, section, smooth_outline
from geom import polys_of, translate
from joint_surface import dots
from rib_cut import SKIN, spongy
from spine_cut import GAP, ROOT, Frame, lined_in, surface
from thorax_cut import FINE, HAIR, MM, Laid, cut, faced, ramp, slab, thin, unit

FINER = 0.78              # the struts of the spongy bone, against those in the bigger bones of the chest: there is little room for them
FILES = {'upper_limb': 'upper_limb_full.glb', 'upper_limb_ligaments': 'ligaments_full.glb', 'upper_limb_joint_cartilages': 'cartilages_full.glb'}


def model(layer, name, h=0.0):
    """A part of one of the app's layers, a closed surface."""
    return surface(os.path.join(ROOT, 'models', layer, FILES[layer]), name, h)


def marked(layer, mark):
    """The points of a bone that a landmark painted on it covers."""
    with open(os.path.join(ROOT, 'models', layer, 'landmark_regions.json'), encoding='utf-8') as f:
        m = json.load(f)['marks'][mark]['full']
    P, I = read_part(os.path.join(ROOT, 'models', layer, FILES[layer]), mark.split('.')[0] + '_r')
    at, tri = -1, []
    for skip, many in zip(m['t'][::2], m['t'][1::2]):                 # (triangles in runs: how many are left out, how many follow the first)
        at += skip + 1
        tri += range(at, at + many + 1)
        at += many
    return P[np.unique(I[tri])]


class Sheet:
    """Joint cartilage on a bone: where it ends, from the app's own cartilage; thick(d): how thick it is so far inside its border."""

    def __init__(self, bone, own, thick):
        self.bone, self.thick, self.done = bone, thick, {}
        (P, I), d = model(*bone), cKDTree(dots(*model(*own), 0.2 * MM)[0])
        q = dots(P, I[np.isfinite(d.query(P[I], distance_upper_bound=12 * MM)[0]).any(1)], 0.25 * MM)[0]
        on = d.query(q, distance_upper_bound=0.4 * MM)[0] < 0.3 * MM  # (its underside lies 0.15 mm over the bone)
        self.yes, self.no = cKDTree(q[on]), cKDTree(q[~on])

    def far(self, X):
        """How far inside its border points on the bone lie (below 0: outside of it)."""
        yes, no = (t.query(X)[0] for t in (self.yes, self.no))
        return np.where(yes < no, no, -yes)

    def laid(self, h=FINE, astray=0.0, seam=0.8 * MM):
        """The sheet on the bone's surface, as fine as a level of detail draws that."""
        if (h, astray, seam) not in self.done:
            P, I = model(*self.bone, h)
            self.done[h, astray, seam] = Laid(*(thin(P, I, astray) if astray else (P, I)), self.far, lambda d: np.maximum(self.thick(d), 0.03 * MM + 0.3 * astray), seam)
        return self.done[h, astray, seam]


class Cut:
    """A plane cut through a bone. frame: of the cut, the side with w <= 0 is shown; bone: (layer, part); soft: what lies on the bone
    there, {the part here: (layer, part)}, and sheets: its joint cartilage, {the part here: Sheet}; wall(breadth, q, G): how thick
    its compact bone is at points q of the outline, where the bone is so broad, G: the shapes on the cut."""

    def __init__(self, frame, bone, soft, sheets, wall):
        self.frame, self.bone, self.soft, self.sheets, self.thick = frame, bone, soft, sheets, wall

    def shapes(self):
        """The bone and what lies on it, as the cut meets them."""
        if not hasattr(self, '_shapes'):
            g = _area(cut(*model(*self.bone, FINE), self.frame)[1])
            G = {'bone': _area(unary_union([smooth_outline(q, 0.3 * MM) for q in polys_of(g) if q.area > 4 * MM * MM]))}
            on = {**{k: cut(*model(*part), self.frame)[1] for k, part in self.soft.items()}, **{k: q.laid().behind(self.frame)[1] for k, q in self.sheets.items()}}
            for k, g in on.items():
                G[k] = _area(g.buffer(0.05 * MM).difference(unary_union(list(G.values()))))
            self._shapes = G
        return self._shapes

    def inside(self):
        """What the wall leaves free."""
        if not hasattr(self, '_inside'):
            G = self.shapes()
            self._inside = _area(unary_union([lined_in(q, lambda o, p, q=q: self.thick(breadth(q, o, p), p, G)) for q in polys_of(G['bone'])]))
        return self._inside

    def half(self, lv, rng):
        """The side of the cut that is shown, with the layers of the cut face."""
        P, I = thin(*model(*self.bone, lv['h']), lv['astray'])
        m, g = cut(P, I, self.frame)
        behind, true, soft = [('bc_compact_bone', m)], [g], []
        G = self.shapes()
        rooms, spaces = spongy(self.inside().intersection(section(self.frame(P), I, 2, -DEEP).buffer(-0.15 * MM)), FINER * lv['sp'], FINER * lv['st'], rng)
        layers = {'spaces': spaces, 'struts': rooms.difference(spaces), 'wall': G['bone'].difference(rooms)}
        on = {**{k: cut(*model(*part), self.frame, HAIR) for k, part in self.soft.items()}, **{k: q.laid(lv['h'], lv['astray'], lv['seam']).behind(self.frame) for k, q in self.sheets.items()}}
        for k, (m, g) in on.items():
            behind.append((k, m))
            soft.append((k, g))
            layers[k] = G[k]
        return faced(self.frame, lv, layers, {}, rooms, behind, true, soft)

    def slice(self, lv, rng, window, times):
        """What a window (a rectangle on the cut) holds of it, enlarged, with the membrane on the bone."""
        G = self.shapes()
        rooms, spaces = spongy(self.inside().intersection(window), 0.5 * lv['sp'], 0.33 * lv['st'], rng)
        layers = {'spaces': spaces, 'struts': rooms.difference(spaces), 'wall': G['bone'].difference(rooms), **{k: g for k, g in G.items() if k != 'bone'},
                  'bc_periosteum': _area(G['bone'].buffer(SKIN).difference(unary_union(list(G.values()))))}
        return slab({k: _area(g.intersection(window)) for k, g in layers.items()}, {}, rooms, window, lv, rng, times=times)

    def bounds(self):
        """How far what is shown reaches on the picture."""
        q = [cut(*model(*part), self.frame) for part in (self.bone, *self.soft.values())] + [q.laid().behind(self.frame) for q in self.sheets.values()]
        q = np.vstack([m.pos[:, :2] for m, _ in q if len(m.tri)])
        return np.array([q.min(0), q.max(0)])


def breadth(g, out, q):
    """How broad a shape is at points of its outline, straight inward from it (out: the outward directions there)."""
    a, b = q - 0.05 * MM * out, q - 60 * MM * out
    rays = shapely.linestrings(np.stack([a, b], 1))
    first = shapely.intersection(rays, g)
    first = np.array([min(getattr(f, 'geoms', [f]), key=lambda s, p=p: np.hypot(*(np.array(s.coords[0]) - p))) if not f.is_empty else LineString([p, p]) for f, p in zip(first, a)], dtype=object)
    return shapely.length(first)


# ------------------------------------------------------------------ the shoulder blade
THIN, THICK = 1.25 * MM, 2.0 * MM        # its compact bone where the bone is thin, and in its thick parts: the spine, the borders, the neck (mean of the whole bone 2.0)
SOCKET = 1.0 * MM                        # and under the cartilage of the glenoid cavity
CARTILAGE = 1.65 * MM, 2.3 * MM          # that cartilage in the middle of the cavity, and toward its border,
EDGE = 3.5 * MM                          # over so much of which it runs out (approximate)
BELOW = 5 * MM                           # it is cut across so far below the middle of the glenoid cavity, just below its spine,
PLACE = 0.5                              # and lengthwise halfway between its inner border and the glenoid cavity
TIMES = 3                                # how many times larger than real the slice is
_VIEWS = {}


def scapula():
    """Its two cuts and the window of its slice."""
    bone, own, on = ('upper_limb', 'scapula_r'), ('upper_limb_joint_cartilages', 'cart.glenoid_cavity_r'), {'lig.glenoid_labrum': ('upper_limb_ligaments', 'lig.glenoid_labrum_r')}
    P = model(*bone)[0]
    cavity = model(*own)[0].mean(0)
    spine = marked('upper_limb', 'scapula.spine')
    root = spine[spine[:, 0].argmax()]                                # (where the spine begins at the inner border)
    out = unit((cavity - root)[None])[0]                              # along the blade, from the inner border to the glenoid cavity
    front = unit(np.cross(P[P[:, 1].argmin()] - root, out)[None])[0]  # (the blade's plane also runs through the lower angle)
    front *= np.sign(front[2])
    up = np.cross(out, front)

    def wall(broad, q, G):
        t = THIN + (THICK - THIN) * ramp(broad, 4 * MM, 9 * MM)
        return np.where(shapely.distance(shapely.points(q), G['bc_articular_cartilage']) < 0.15 * MM, SOCKET, t)
    a, b = CARTILAGE
    sheet = {'bc_articular_cartilage': Sheet(bone, own, lambda d: (b + (a - b) * ramp(d, 4 * MM, 11 * MM)) * np.sqrt(1 - (1 - np.clip(d / EDGE, 0, 1)) ** 2))}
    across = Cut(Frame([out, front, up], cavity - BELOW * up), bone, on, sheet, wall)
    half = Cut(Frame([-front, up, -out], root + PLACE * np.linalg.norm(cavity - root) * out), bone, on, sheet, wall)
    return {'half': half, 'across': across}


def window():
    """What of the cut across the slice shows: the glenoid cavity with its rim, and the neck."""
    g = view()['across'].shapes()
    near = g['bone'].intersection(box(-14 * MM, -1, 1, 1)).bounds
    return box(-25 * MM, near[1] - 2 * MM, unary_union(list(g.values())).bounds[2] + 1 * MM, near[3] + 2 * MM)


def view():
    if 'scapula' not in _VIEWS:
        _VIEWS['scapula'] = scapula()
    return _VIEWS['scapula']


PIECES = 'half', 'across', 'joint'
_LAYOUT = {}


def layout():
    """Where the pieces stand: the lengthwise cut at the left, at its right the cut across and under it the slice. The same at every
    level of detail."""
    if not _LAYOUT:
        V = view()
        a, b, w = V['half'].bounds(), V['across'].bounds(), np.reshape(window().bounds, (2, 2)) * TIMES
        gap = 1.4 * GAP
        wide = (a[1] - a[0])[0], max((b[1] - b[0])[0], (w[1] - w[0])[0])
        tall = (b[1] - b[0])[1] + gap + (w[1] - w[0])[1]
        left = -(sum(wide) + gap) / 2
        x = left + wide[0] + gap + wide[1] / 2
        _LAYOUT.update(half=translate(left - a[0, 0], -a[:, 1].mean(), 0.0), across=translate(x - b[:, 0].mean(), tall / 2 - b[1, 1], 0.0),
                       joint=translate(x - w[:, 0].mean(), -tall / 2 - w[0, 1], 0.0))
    return _LAYOUT


def scapula_view(lv, rng, piece):
    """One piece of the view, where it stands."""
    V = view()
    parts = V['across'].slice(lv, rng, window(), TIMES) if piece == 'joint' else V[piece].half(lv, rng)
    return {k: m.transformed(layout()[piece]) for k, m in parts.items()}


# the view of each region (its pieces one by one), what its pieces are called, and how many times larger than real the slice is
VIEWS = {'cut_scapula': (scapula_view, PIECES, TIMES)}
