# Cross-sections of the limbs (the textbooks' "thiết đồ cắt ngang"): the limb cut straight across at one level, from the app's
# own models of every layer there (bones, muscles, ligaments, nerves, vessels), seen from below like the figure of the leg's
# middle third in the Võ Trường Toản lecture (13.21) and like a scan: front on top, the right limb's inner side on the right.
# What the models do not hold is drawn round them: the deep fascia, the walls between the groups of muscles, the tissue
# under the skin and the skin. Beside the section lies a piece of muscle, enlarged, with one bundle and one fibre pulled out.
#
# The outlines are the models' own. Where two models overlap or leave a gap, the cut settles it: a bone keeps its place
# against everything, a vessel or nerve against a muscle, and two muscles meet in the middle of what they share or leave free.
import json
import math
import os
import re
import struct

import numpy as np
import shapely
import shapely.affinity
import shapely.ops
from scipy.interpolate import splev, splprep
from scipy.spatial import cKDTree
from shapely.geometry import LineString, MultiPolygon, Point, Polygon
from shapely.ops import unary_union

from cut_face import _area, _filled, fitted
from femur_cut import section
from geom import Mesh, polys_of, prism, translate
from long_cut import SPECS
from spine_cut import ROOT, Parts, largest

MM = 0.001
LAYERS = {'lower_limb': (('bone', 'lower_limb', 'lower_limb_full.glb'), ('muscle', 'lower_limb_muscles', 'muscles_full.glb'),
                         ('ligament', 'lower_limb_ligaments', 'ligaments_full.glb'), ('nerve', 'lower_limb_nerves', 'nerves_full.glb'),
                         ('vessel', 'lower_limb_vessels', 'vessels_full.glb'))}
# the levels. groups: the groups of muscles as the textbooks divide the limb there, each with the vessels and nerves that run in
# it; under: what lies between the deep fascia and the skin (a nerve named in both has branches in both: each lies where the
# model has it); walls: the walls between two groups, by the textbooks' names; bands: parts of the muscle layer that are a
# thickened band of the deep fascia; canal: a passage or room between the muscles that the textbooks name, with what runs in
# it (True: a room that also takes the loose tissue which the muscles leave free beside it); roof: the sheet of fascia that
# closes the canal, and the muscle under which it lies; beyond: what the models have at this height outside the limb (the
# vessels and the nerve of the scrotum, which hangs before the top of the thigh): not part of the slice. lines: the walls
# that lie on the muscles of one group and not midway between two (the thin sheet behind adductor magnus; the layer of the
# gluteal fascia under gluteus maximus). covers: a wall that is one sheet with the deep fascia over the muscles of its group
# (the gluteal fascia, which holds gluteus maximus between its two layers): there the deep fascia is that part. A wall that
# bears the name of the fascia is a layer of it and one part with it. open: a vessel or nerve of a group that runs in a
# groove between two muscles right under the fascia (the nerve between the two heads of the calf muscle): its loose tissue
# reaches the fascia, and no muscle is drawn over it
VIEWS = {
    'cut_thigh_upper': {
        'limb': 'lower_limb', 'y': 0.77,
        'groups': {
            'anterior': ('muscle.rectus_femoris', 'muscle.vastus_lateralis', 'muscle.vastus_intermedius', 'muscle.vastus_medialis', 'muscle.sartorius',
                         'artery.femoral', 'vein.femoral', 'nerve.saphenous', 'nerve.femoral', 'artery.lateral_circumflex_femoral'),
            'medial': ('muscle.pectineus', 'muscle.adductor_longus', 'muscle.adductor_brevis', 'muscle.adductor_magnus', 'muscle.gracilis',
                       'nerve.obturator', 'artery.deep_femoral', 'vein.deep_femoral'),
            'posterior': ('muscle.biceps_femoris', 'muscle.semitendinosus', 'muscle.semimembranosus', 'nerve.sciatic', 'nerve.posterior_femoral_cutaneous'),
            'gluteal': ('muscle.gluteus_maximus',)},
        'under': ('vein.great_saphenous', 'nerve.lateral_femoral_cutaneous', 'nerve.femoral'),
        'beyond': ('artery.superficial_external_pudendal', 'vein.external_pudendal', 'nerve.genitofemoral'),
        'bands': ('muscle.iliotibial_tract',),
        'canal': ('bc_femoral_triangle', ('artery.femoral', 'vein.femoral', 'nerve.saphenous'), True),
        'walls': {'bc_medial_intermuscular_septum_thigh': [('anterior', 'medial')],
                  'bc_posterior_intermuscular_septum_thigh': [('medial', 'posterior'), ('medial', 'gluteal')],
                  'bc_gluteal_fascia': [('gluteal', 'anterior'), ('gluteal', 'medial'), ('gluteal', 'posterior')]},
        'lines': {'bc_posterior_intermuscular_septum_thigh': 'medial', 'bc_gluteal_fascia': 'gluteal'},
        'covers': {'bc_gluteal_fascia': 'gluteal'},
        'bones': {'femur': 'femur'}, 'fascia': 'bc_fascia_lata',
        'piece': ('muscle.rectus_femoris', (0.0, 1.0))},
    'cut_thigh_mid': {
        'limb': 'lower_limb', 'y': 0.657,
        'groups': {
            'anterior': ('muscle.rectus_femoris', 'muscle.vastus_lateralis', 'muscle.vastus_intermedius', 'muscle.vastus_medialis', 'muscle.sartorius',
                         'artery.femoral', 'vein.femoral', 'nerve.saphenous', 'nerve.femoral', 'artery.lateral_circumflex_femoral'),
            'medial': ('muscle.adductor_longus', 'muscle.adductor_magnus', 'muscle.gracilis', 'nerve.obturator', 'artery.deep_femoral', 'vein.deep_femoral'),
            'posterior': ('muscle.biceps_femoris', 'muscle.short_head_of_biceps_femoris', 'muscle.semitendinosus', 'muscle.semimembranosus',
                          'nerve.sciatic', 'nerve.posterior_femoral_cutaneous')},
        'under': ('vein.great_saphenous', 'nerve.lateral_femoral_cutaneous', 'nerve.femoral'),
        'bands': ('muscle.iliotibial_tract',),
        'canal': ('bc_adductor_canal', ('artery.femoral', 'vein.femoral', 'nerve.saphenous')), 'roof': ('bc_anteromedial_intermuscular_septum', 'muscle.sartorius'),
        'walls': {'bc_lateral_intermuscular_septum_thigh': [('anterior', 'posterior')],
                  'bc_medial_intermuscular_septum_thigh': [('anterior', 'medial')],
                  'bc_posterior_intermuscular_septum_thigh': [('medial', 'posterior')]},
        'lines': {'bc_posterior_intermuscular_septum_thigh': 'medial'},
        'bones': {'femur': 'femur'}, 'fascia': 'bc_fascia_lata',
        'piece': ('muscle.rectus_femoris', (0.0, 1.0))},
    'cut_leg_upper': {
        'limb': 'lower_limb', 'y': 0.33,
        'groups': {
            'anterior': ('muscle.tibialis_anterior', 'muscle.extensor_digitorum_longus', 'artery.anterior_tibial', 'vein.anterior_tibial', 'nerve.deep_fibular'),
            'lateral': ('muscle.fibularis_longus', 'nerve.superficial_fibular'),
            'posterior_superficial': ('muscle.gastrocnemius', 'muscle.soleus', 'muscle.plantaris', 'nerve.medial_sural_cutaneous'),
            'posterior_deep': ('muscle.tibialis_posterior', 'muscle.flexor_digitorum_longus',
                               'artery.posterior_tibial', 'vein.posterior_tibial', 'nerve.tibial', 'artery.fibular', 'vein.fibular')},
        'under': ('vein.great_saphenous', 'vein.small_saphenous', 'nerve.saphenous', 'nerve.lateral_sural_cutaneous', 'nerve.common_fibular'),
        'open': ('nerve.medial_sural_cutaneous',),
        'walls': {'bc_anterior_intermuscular_septum_leg': [('anterior', 'lateral')],
                  'bc_posterior_intermuscular_septum_leg': [('lateral', 'posterior_superficial'), ('lateral', 'posterior_deep')],
                  'bc_transverse_intermuscular_septum_leg': [('posterior_superficial', 'posterior_deep')]},
        'bones': {'tibia': 'tibia', 'fibula': 'fibula'}, 'fascia': 'bc_crural_fascia',
        'piece': ('muscle.tibialis_anterior', (0.0, 1.0))},
    'cut_leg_mid': {
        'limb': 'lower_limb', 'y': 0.25,
        'groups': {
            'anterior': ('muscle.tibialis_anterior', 'muscle.extensor_digitorum_longus', 'muscle.extensor_hallucis_longus', 'muscle.fibularis_tertius',
                         'artery.anterior_tibial', 'vein.anterior_tibial', 'nerve.deep_fibular'),
            'lateral': ('muscle.fibularis_longus', 'muscle.fibularis_brevis', 'nerve.superficial_fibular'),
            'posterior_superficial': ('muscle.gastrocnemius', 'muscle.soleus', 'muscle.plantaris'),
            'posterior_deep': ('muscle.tibialis_posterior', 'muscle.flexor_digitorum_longus', 'muscle.flexor_hallucis_longus', 'muscle.popliteus',
                               'artery.posterior_tibial', 'vein.posterior_tibial', 'nerve.tibial', 'artery.fibular', 'vein.fibular')},
        'under': ('vein.great_saphenous', 'vein.small_saphenous', 'nerve.saphenous', 'nerve.sural'),
        'walls': {'bc_anterior_intermuscular_septum_leg': [('anterior', 'lateral')],
                  'bc_posterior_intermuscular_septum_leg': [('lateral', 'posterior_superficial'), ('lateral', 'posterior_deep')],
                  'bc_transverse_intermuscular_septum_leg': [('posterior_superficial', 'posterior_deep')]},
        'bones': {'tibia': 'tibia', 'fibula': 'fibula'}, 'fascia': 'bc_crural_fascia',
        'piece': ('muscle.tibialis_anterior', (0.0, 1.0))},              # the muscle whose edge is shown enlarged, and toward where that edge lies
    'cut_leg_lower': {
        'limb': 'lower_limb', 'y': 0.18,
        'groups': {
            'anterior': ('muscle.tibialis_anterior', 'muscle.extensor_digitorum_longus', 'muscle.extensor_hallucis_longus',
                         'artery.anterior_tibial', 'vein.anterior_tibial', 'nerve.deep_fibular'),
            'lateral': ('muscle.fibularis_longus', 'muscle.fibularis_brevis'),
            'posterior_superficial': ('muscle.soleus', 'muscle.calcaneal_tendon', 'muscle.plantaris'),
            'posterior_deep': ('muscle.tibialis_posterior', 'muscle.flexor_digitorum_longus', 'muscle.flexor_hallucis_longus',
                               'artery.posterior_tibial', 'vein.posterior_tibial', 'nerve.tibial', 'artery.fibular', 'vein.fibular')},
        # (the superficial fibular nerve has come out through the fascia where the lower third of the leg begins: under the skin)
        'under': ('vein.great_saphenous', 'vein.small_saphenous', 'nerve.saphenous', 'nerve.sural', 'nerve.superficial_fibular'),
        'walls': {'bc_anterior_intermuscular_septum_leg': [('anterior', 'lateral')],
                  'bc_posterior_intermuscular_septum_leg': [('lateral', 'posterior_superficial'), ('lateral', 'posterior_deep')],
                  'bc_transverse_intermuscular_septum_leg': [('posterior_superficial', 'posterior_deep')]},
        'bones': {'tibia': 'tibia', 'fibula': 'fibula'}, 'fascia': 'bc_crural_fascia',
        'piece': ('muscle.tibialis_anterior', (0.0, 1.0))},
}
GROW = 4.0 * MM            # how far a muscle may reach into room that the models leave free (so a gap of twice that closes)
SHEATH = 0.8 * MM          # the loose tissue left round a vessel or nerve that runs between muscles
FASCIA = 1.0 * MM          # the deep fascia as it is drawn
WALL = 0.5 * MM            # a wall between two groups of muscles, and a membrane between two bones, as they are drawn
TAUT = 5.0 * MM            # how taut a wall lies over a vessel or nerve that runs beside it (the radius of the hollow it leaves on each side)
SKIN = 1.6 * MM            # the skin as it is drawn
UNDER = 4.0 * MM           # the least tissue under the skin
THIN = 2.0 * MM            # and where the bone lies right under the fascia (the shin)
OVER = 1.2 * MM            # the least of it over a vein or nerve that runs in it
SWELL = 18.0 * MM          # how gently the skin swells over one (the radius of the swelling)
PUSH = 3.0 * MM            # how far a vein or nerve of the skin may be moved outward when the model has it in or under the fascia
BESIDE = 0.4 * MM          # the least of the tissue between two veins or nerves of the skin that run side by side
SLIT = 0.20 * MM           # room between two parts that is narrower than this is not drawn as loose tissue: it goes to one of the two
RIM = 0.20 * MM            # the sheath of a muscle (epimysium) as it is drawn round its cut face
STEP = 0.3 * MM            # how close the points lie from which the middle between two parts is worked out
# the shaft of each bone and how thick its compact bone is there, as in the bone's own view. The femur's (femur_cut.py) draws
# 7.0 mm on the inner and 6.5 mm on the outer side of the middle of the shaft, and the outer side thinner toward the greater
# trochanter: by up to 15 %, from 0.55 of the bone's length to the upper end of the shaft
BONES = {**SPECS, 'femur': {'shaft': (0.19, 0.81), 'wall': (7.0 * MM, 6.5 * MM), 'thins': (0.55, 0.15)}}


class Glb:
    """One of the app's model files, read once."""
    _open = {}

    def __new__(cls, path):
        if path not in cls._open:
            self = cls._open[path] = super().__new__(cls)
            b = open(path, 'rb').read()
            n = struct.unpack('<I', b[12:16])[0]
            self.j, self.bin = json.loads(b[20:20 + n]), b[20 + n + 8:]
            self.nodes = {x.get('name'): x for x in self.j['nodes']}
        return cls._open[path]

    def _acc(self, i):
        a = self.j['accessors'][i]
        v = self.j['bufferViews'][a['bufferView']]
        dt = {5126: np.float32, 5123: np.uint16, 5125: np.uint32, 5121: np.uint8}[a['componentType']]
        nc = {'SCALAR': 1, 'VEC3': 3, 'VEC4': 4}[a['type']]
        step = v.get('byteStride') or np.dtype(dt).itemsize * nc
        raw = np.frombuffer(self.bin, np.uint8, a['count'] * step, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(a['count'], step)
        out = raw[:, :np.dtype(dt).itemsize * nc].copy().view(dt).reshape(a['count'], nc)
        return out / np.iinfo(dt).max if a.get('normalized') else out

    def part(self, name):
        """Its points, its triangles, and for a muscle how much of a belly each point is (1; 0: tendon or aponeurosis)."""
        prim = self.j['meshes'][self.nodes[name]['mesh']]['primitives'][0]
        at = prim['attributes']
        belly = self._acc(at['COLOR_0'])[:, 3].astype(float) if 'COLOR_0' in at else None
        return self._acc(at['POSITION']).astype(float), self._acc(prim['indices']).reshape(-1, 3).astype(np.int64), belly


def unit(v):
    return v / (np.linalg.norm(v) + 1e-12)


def rings_of(g):
    for q in polys_of(g):
        yield q.exterior
        yield from q.interiors


def smoothed(g, give=0.1 * MM, step=0.4 * MM):
    """An outline that the model gives as straight sides from point to point, as the curve through those points (give: how far
    it may pass beside one). Holes are kept."""
    out = []
    for q in polys_of(g):
        def curve(ring):
            p = np.asarray(ring.coords)[:-1]
            p = p[np.r_[True, np.linalg.norm(np.diff(p, axis=0), axis=1) > 1e-6]]
            if len(p) < 6:
                return ring
            tck, _ = splprep([*np.vstack([p, p[:1]]).T], per=True, s=len(p) * give ** 2, k=3)
            n = max(24, int(ring.length / step))
            return np.column_stack(splev(np.linspace(0, 1, n, endpoint=False), tck))
        s = Polygon(curve(q.exterior), [curve(h) for h in q.interiors]).buffer(0)
        out.append(largest(s) if s.area > 0.5 * q.area else q)
    return _area(unary_union(out))


def oval(g, most=2.4):
    """A vessel or nerve cut across: the oval with its place, size and lie (drawn no longer than most times its width)."""
    out = []
    for q in polys_of(g):
        c = np.asarray(q.exterior.coords)[:-1]
        o = np.array(q.centroid.coords[0])
        w, v = np.linalg.eigh(np.cov((c - o).T))
        k = min(math.sqrt(max(w[1], 1e-18) / max(w[0], 1e-18)), most)
        b = math.sqrt(q.area / math.pi / k)
        t = np.linspace(0, 2 * math.pi, 40, endpoint=False)
        out.append(Polygon(o + np.outer(np.cos(t), v[:, 1]) * b * k + np.outer(np.sin(t), v[:, 0]) * b))
    return _area(unary_union(out))


def _spaced(q, least=0.01 * MM):
    """The points of a line without those that follow the one kept before them at less than `least`. (Where two muscles lie
    side by side their outlines have points a thousandth of a millimetre apart; the cells between such points have edges of no
    length, and such cells cannot be joined into one shape.)"""
    keep = [0]
    for i in range(1, len(q)):
        if np.hypot(*(q[i] - q[keep[-1]])) >= least:
            keep.append(i)
    return q[keep]


def nearest(shapes, room, step=STEP, inset=0.12 * MM):
    """The plane divided among shapes ({name: shape}): for each name, what of the room lies nearer to it than to any other."""
    pts, lab = [], []
    names = list(shapes)
    for i, k in enumerate(names):
        g = shapes[k].buffer(-inset)
        g = shapes[k] if g.is_empty or g.area < 0.3 * shapes[k].area else g
        for ring in rings_of(g):
            q = _spaced(shapely.get_coordinates(shapely.segmentize(ring, step))[:-1])
            pts.append(q)
            lab += [i] * len(q)
    P, at = np.unique(np.round(np.vstack(pts), 7), axis=0, return_index=True)
    lab = np.array(lab)[at]
    x0, y0, x1, y1 = room.bounds
    cells = shapely.get_parts(shapely.voronoi_polygons(shapely.multipoints(P), extend_to=shapely.box(x0 - 0.01, y0 - 0.01, x1 + 0.01, y1 + 0.01)))
    tree = shapely.STRtree(cells)
    pi, ci = tree.query(shapely.points(P), predicate='within')
    of = np.full(len(cells), -1)
    of[ci] = lab[pi]
    out = {}
    for i, k in enumerate(names):
        own = cells[of == i]
        out[k] = _area(shapely.coverage_union_all(own).intersection(room)) if len(own) else Polygon()
    return out


def shared(a, b, reach=0.05 * MM):
    """The line along which two shapes that touch meet."""
    line = a.boundary.intersection(b.buffer(reach))
    return shapely.line_merge(unary_union([q for q in getattr(line, 'geoms', [line]) if q.geom_type in ('LineString', 'MultiLineString') and q.length > 4 * reach] or [LineString()]))


def evened(line, tubes=(), clear=0.0, reach=3.0 * MM, step=0.3 * MM):
    """The border between two groups of muscles as a wall follows it: without the small steps of the partition, its ends where
    they are. The line is drawn taut a little at a time and held off the vessels and nerves beside it (by `clear`), so that it
    stays on its own side of each of them."""
    n = max(4, int(line.length / step))
    P = np.array([line.interpolate(t, normalized=True).coords[0] for t in np.linspace(0, 1, n + 1)])
    mid = [np.array(t.centroid.coords[0]) for t in tubes]

    def held():
        for t, c in zip(tubes, mid):
            d = shapely.distance(shapely.points(P), t)
            near = np.nonzero(d < clear)[0]
            near = near[(near > 0) & (near < n)]
            if len(near):
                way = P[near] - c
                P[near] += way / np.maximum(np.linalg.norm(way, axis=1), 1e-9)[:, None] * (clear - d[near])[:, None]

    for _ in range(int(np.ceil((reach / (line.length / n)) ** 2 / 1.5))):          # (as many small steps as even it over +- reach)
        P[1:-1] += 0.5 * (0.5 * (P[:-2] + P[2:]) - P[1:-1])
        held()
    for _ in range(8):
        held()
    return LineString(P)


def cores(muscles):
    """Of each muscle, what no other muscle's model claims as well (a thin one that lies in another keeps its place)."""
    out = {}
    for k, g in muscles.items():
        others = unary_union([q for j, q in muscles.items() if j != k and not (g.intersection(q).area > 0.5 * q.area)] or [Polygon()])
        c = _area(g.difference(others))
        out[k] = c if c.area > 0.25 * g.area else g
    return out


def pushed(g, wall, room, most, into=None):
    """A vessel or nerve (g) that the model has inside something it runs beside (wall), moved straight out of it until it
    is room away (into: the side on which it belongs, where its middle is brought first). Returns it with how far it was moved."""
    moved = 0.0
    if into is not None and g.distance(wall) < room and not into.contains(g.centroid):
        c = np.array(g.centroid.coords[0])
        way = np.array(shapely.ops.nearest_points(into, g.centroid)[0].coords[0]) - c
        moved = float(np.linalg.norm(way)) + 0.02 * MM
        g = shapely.affinity.translate(g, *(way / (np.linalg.norm(way) + 1e-12) * moved))
    for _ in range(8):
        d = g.distance(wall)
        if d >= room - 1e-9:
            break
        c = g.centroid
        n = shapely.ops.nearest_points(wall.boundary, c)[0]
        way = np.array(c.coords[0]) - np.array(n.coords[0])
        way = way / (np.linalg.norm(way) + 1e-12) * (-1.0 if wall.contains(c) else 1.0)
        deep = (g.intersection(wall).area / max(g.area, 1e-18)) ** 0.5 * math.sqrt(g.area / math.pi) * 2 if d == 0 else 0.0
        step = max(room - d, 0.05 * MM) + deep
        g = shapely.affinity.translate(g, *(way * step))
        moved += step
    assert moved <= most and g.distance(wall) >= room - 1e-9, ('a vessel or nerve lies too deep to be moved out', moved / MM)
    return g, moved


def apart(parts, wall, room, most, gap=BESIDE):
    """Veins and nerves of the skin ({name: [(shape, how far it was moved)]}) that the model has against each other, a nerve on
    the vein it runs with: they lie side by side with a little of the tissue between them. The smaller of two is moved along
    the fascia (wall), away from the larger, and stays as far outside the fascia (room) as it was."""
    order = sorted(((k, i) for k, qs in parts.items() for i in range(len(qs))), key=lambda t: -parts[t[0]][t[1]][0].area)
    for n, (ka, ia) in enumerate(order):
        for kb, ib in order[n + 1:]:
            a, (b, m) = parts[ka][ia][0], parts[kb][ib]
            if ka == kb or a.distance(b) >= gap - 1e-9:
                continue
            for _ in range(12):
                c = np.array(b.centroid.coords[0])
                out = unit(c - np.array(shapely.ops.nearest_points(wall.boundary, b.centroid)[0].coords[0]))
                along = np.array([-out[1], out[0]])
                along = along if along @ (c - np.array(a.centroid.coords[0])) >= 0 else -along
                step = gap - a.distance(b) + (math.sqrt(a.intersection(b).area) if a.intersects(b) else 0.0) + 0.02 * MM
                b, more = pushed(shapely.affinity.translate(b, *(along * step)), wall, room, most)
                m += step + more
                if a.distance(b) >= gap - 1e-9:
                    break
            assert a.distance(b) >= gap - 1e-9 and m <= most, ('two vessels or nerves of the skin lie in each other', ka, kb, m / MM)
            parts[kb][ib] = (b, m)
    flat = [(k, q) for k, qs in parts.items() for q, _ in qs]
    assert all(q.distance(p) >= gap - 1e-9 for i, (k, q) in enumerate(flat) for j, p in flat[i + 1:] if j != k), 'two vessels or nerves of the skin lie against each other'
    return parts


def sheet(g, bones, thick=WALL, reach=4 * MM):
    """A membrane cut across, as it is drawn: a band of even thickness along its middle line, carried on to the bones that it
    ends near (the model's membrane stops a little short of a bone here and there)."""
    out = []
    hard = unary_union(list(bones))
    for q in polys_of(g):
        c = np.asarray(q.minimum_rotated_rectangle.exterior.coords)[:4]
        a, b = c[1] - c[0], c[2] - c[1]
        u = a if np.linalg.norm(a) >= np.linalg.norm(b) else b
        half, u, o = np.linalg.norm(u) / 2, u / np.linalg.norm(u), c.mean(0)
        n = np.array([-u[1], u[0]])
        line = []
        for t in np.linspace(-half, half, max(8, int(2 * half / (0.5 * MM)))):
            cut = LineString([o + u * t - n * 0.05, o + u * t + n * 0.05]).intersection(q)
            if not cut.is_empty:
                line.append(np.array(cut.centroid.coords[0]))
        for end in (0, -1):
            near = shapely.ops.nearest_points(hard, Point(line[end]))[0]
            if 0 < near.distance(Point(line[end])) < reach:
                tip = np.array(near.coords[0])
                keep = [q for q in line if np.linalg.norm(q - line[end]) > 3 * MM or q is line[-1 - end]]      # (it bends to the bone, without a corner)
                way = tip - keep[0 if end == 0 else -1]
                tip = tip + way / (np.linalg.norm(way) + 1e-12) * 0.3 * MM        # (a little into the bone: no slit between them)
                line = [tip, *keep] if end == 0 else [*keep, tip]
        line = np.array(line)
        if len(line) > 3:
            tck, _ = splprep([*line.T], s=len(line) * (0.05 * MM) ** 2, k=3)
            line = np.column_stack(splev(np.linspace(0, 1, max(12, int(LineString(line).length / (0.4 * MM)))), tck))
        out.append(LineString(line).buffer(max(thick, q.area / (2 * half)) / 2, cap_style=2, join_style=1))
    return _area(unary_union(out))


def cavity(g, spec, share):
    """The marrow cavity of a shaft cut across at one height (share of the bone's length): the bone's outline moved inward by
    the thickness of its compact bone. Where the bone's own view draws the side toward the body's midline (+x: the views
    show the right limb) and the far side unlike, the wall goes evenly from the one to the other round the bone."""
    if not isinstance(spec['wall'], tuple):
        return _area(g.buffer(-spec['wall'], join_style=1))
    inner, outer = spec['wall']
    if 'thins' in spec:
        e0, most = spec['thins']
        t = min(1.0, max(0.0, (share - e0) / (spec['shaft'][1] - e0)))
        outer = outer * (1 - most * t * t * (3 - 2 * t))
    if abs(inner - outer) < 1e-9:
        return _area(g.buffer(-inner, join_style=1))
    # (the wall is t = outer + (inner - outer) (1 + cos a) / 2 at the angle a from the direction of the midline: the cavity is
    # what lies at least t deep, put together from the bone narrowed step by step, each step for the directions it holds for)
    o, far = np.array(g.centroid.coords[0]), 2 * max(np.ptp(np.array(g.bounds).reshape(2, 2), axis=0))
    out, n = [], 32
    for i in range(n):
        a0, a1 = math.pi * i / n, math.pi * (i + 1) / n
        t = outer + (inner - outer) * (1 + math.cos(a0)) / 2          # (the thickest of this step's directions: nothing is drawn too thin)
        arc = np.linspace(a0, a1 + 1e-3, 6)
        for sign in (1, -1):
            wedge = Polygon([o, *(o + far * np.array([math.cos(a), sign * math.sin(a)]) for a in arc)])
            out.append(g.buffer(-t, join_style=1).intersection(wedge))
    return _area(largest(unary_union(out).buffer(0.3 * MM, join_style=1).buffer(-0.6 * MM, join_style=1).buffer(0.3 * MM, join_style=1)))


_LEVELS = {}


def level(key):
    if key not in _LEVELS:
        _LEVELS[key] = Level(key)
    return _LEVELS[key]


class Level:
    """What one level of a limb shows, each part as a shape in the plane of the cut (x toward the body's left, y forward, in m)."""

    def __init__(self, key):
        v = self.v = VIEWS[key]
        y = v['y']
        raw = {}
        for kind, folder, glb in LAYERS[v['limb']]:
            G = Glb(os.path.join(ROOT, 'models', folder, glb))
            for p in json.load(open(os.path.join(ROOT, 'models', folder, 'manifest.json')))['parts']:
                b = p.get('bbox')
                if not p['id'].endswith('_r') or (b and not b['min'][1] < y < b['max'][1]):
                    continue
                P, I, belly = G.part(p['id'])
                if not P[:, 1].min() < y < P[:, 1].max():
                    continue
                g = section(P, I, 1, y)
                g = Polygon() if g is None else _area(unary_union([q for q in polys_of(g.buffer(0)) if q.area > 0.2 * MM ** 2]))
                if g.is_empty:
                    continue
                k = p['id'][:-2]
                raw[k] = {'kind': k.split('.')[0] if kind == 'vessel' else kind, 'shape': g, 'P': P, 'belly': belly, 'row': p, 'folder': folder}
        self.beyond = {k: raw.pop(k)['shape'] for k in v.get('beyond', ()) if k in raw}
        self.raw = raw
        of = {k: q['kind'] for k, q in raw.items()}
        tubes = {k: oval(q['shape']) for k, q in raw.items() if of[k] in ('nerve', 'artery', 'vein')}
        bones = {k: smoothed(q['shape'], 0.05 * MM) for k, q in raw.items() if of[k] == 'bone'}
        ligs = {k: sheet(q['shape'], bones.values()).difference(unary_union(list(bones.values()))) for k, q in raw.items() if of[k] == 'ligament'}
        sheets = {k: smoothed(raw[k]['shape']) for k in v.get('bands', ()) if k in raw}
        muscles = {k: smoothed(q['shape']) for k, q in raw.items() if of[k] == 'muscle' and k not in sheets}
        group = {k: g for g, ks in v['groups'].items() for k in ks}
        lost = [k for k in (*muscles, *tubes) if k not in group and k not in v['under']]
        assert not lost, ('no group is named for', lost)
        hard = unary_union([*bones.values(), *ligs.values()])
        self.moved = {}

        def put(k, parts):
            if max(m for _, m in parts) > 0:
                self.moved[k] = max(self.moved.get(k, 0.0), max(m for _, m in parts))
            return _area(unary_union([q for q, _ in parts]))
        # ---- which pieces of a vessel or nerve lie among the muscles and which under the skin: as the view names it, and for
        # one named in both, each piece where the model has it (among the muscles: well inside their outline)
        body = _filled(unary_union([hard, *muscles.values(), *sheets.values()]).buffer(6 * MM, join_style=1).buffer(-6 * MM, join_style=1)).buffer(-1.5 * MM)
        deep, over = {}, {}
        for k, g in tubes.items():
            for q in polys_of(g):
                (over if k in v['under'] and not (k in group and body.contains(q.centroid)) else deep).setdefault(k, []).append(q)
        # ---- a vessel or nerve that the model has in a bone or a membrane lies beside it
        deep = {k: put(k, [pushed(q, hard, 0.15 * MM, PUSH) for q in qs]) for k, qs in deep.items()}
        # ---- the deep fascia: drawn round everything that lies under it, as taut as the veins and nerves of the skin allow
        # (one that the model has in or under the fascia is moved outward, but no farther than PUSH; two that the model has
        # against each other are moved apart along the fascia; a vessel that lies outermost among the muscles keeps its loose
        # tissue under the fascia)
        solid = unary_union([hard, *muscles.values(), *sheets.values(), *[g.buffer(SHEATH) for g in deep.values()]])
        for r in (10, 8, 6, 5, 4, 3):
            inside = largest(_filled(solid.buffer(r * MM, join_style=1).buffer(-r * MM, join_style=1)))
            try:
                out = {k: [pushed(q, inside, FASCIA + 0.3 * MM, PUSH) for q in qs] for k, qs in over.items()}
                break
            except AssertionError:
                if r == 3:
                    raise
        self.closing = r
        over = {k: put(k, parts) for k, parts in apart(out, inside, FASCIA + 0.3 * MM, PUSH).items()}
        outer = [over[k] for k in v['under'] if k in over]
        tubes = {k: _area(unary_union([deep[k], over[k]])) if k in deep and k in over else deep.get(k, over.get(k)) for k in tubes}
        # (a band of the fascia is one sheet with it: it takes the fascia's place where it lies, and nothing lies in it)
        ring = inside.buffer(FASCIA, join_style=1).difference(inside)
        sheets = {k: _area(unary_union([g, ring.intersection(g.buffer(FASCIA + 0.4 * MM, join_style=1))]).buffer(1.0 * MM, join_style=1).buffer(-1.0 * MM, join_style=1)
                           .intersection(inside.buffer(FASCIA, join_style=1))) for k, g in sheets.items()}
        if sheets:
            hard = unary_union([hard, *[g.intersection(inside) for g in sheets.values()]])
        # ---- vessels and nerves keep their place among the muscles, in a pocket of loose tissue; a bone keeps its place against all
        sheath = unary_union([g.buffer(SHEATH) for g in deep.values()]) if deep else Polygon()
        sheath = sheath.buffer(1.2 * MM, join_style=1).buffer(-1.2 * MM, join_style=1)                 # (one pocket for an artery with its veins and nerve)
        for k in [k for k in v.get('open', ()) if k in deep]:         # (one that lies in a groove right under the fascia: its pocket reaches the fascia, no muscle closes over it)
            for q in polys_of(deep[k]):
                way = LineString([q.centroid, shapely.ops.nearest_points(inside.exterior, q.centroid)[0]])
                sheath = unary_union([sheath, way.buffer(math.sqrt(q.area / math.pi) + SHEATH, cap_style=2).intersection(inside)])
        free = _area(inside.difference(hard))
        room = _area(free.difference(sheath))
        canal = {}
        if v.get('canal'):                                            # (a passage that the textbooks name: the pocket of what runs in it)
            name, holds = v['canal'][:2]
            canal[name] = _area(unary_union([q for q in polys_of(sheath) if any(q.intersects(deep[k]) for k in holds if k in deep)]).intersection(free))
            assert not canal[name].is_empty and all(canal[name].contains(deep[k]) for k in holds if k in deep), 'the canal does not hold what runs in it'
        muscles = {k: _area(g.intersection(room)) for k, g in muscles.items()}
        # ---- the walls between the groups of muscles: where one group ends and the next begins, from the bone or the membrane
        # to the fascia. A vessel or nerve that runs where two groups meet stays on the side of its own group: the wall
        # passes over it like a taut sheet, without winding round it
        sets = {}
        for k, g in {**cores(muscles), **{k: g.buffer(0.6 * SHEATH) for k, g in deep.items()}}.items():
            sets.setdefault(group[k], []).append(g)
        land = nearest({k: unary_union(q) for k, q in sets.items()}, free)
        for pairs in v['walls'].values():
            for a, b in [q for a, b in pairs if a in land and b in land for q in ((a, b), (b, a))]:
                mine = [g for k, g in deep.items() if group[k] == a and g.distance(land[b]) < 2 * MM]
                if not mine:
                    continue
                theirs = unary_union([g.buffer(0.6 * SHEATH) for k, g in deep.items() if group[k] == b] or [Polygon()])
                more = land[a].buffer(TAUT, join_style=1).buffer(-TAUT, join_style=1).intersection(land[b]).intersection(unary_union(mine).buffer(TAUT + 3 * MM)).difference(theirs)
                land[a], land[b] = _area(unary_union([land[a], more])), _area(land[b].difference(more))
        # (a wall is held off each bundle of vessels and nerves as a whole, the hull round those of one group that lie together,
        # so that it passes a bundle in one curve and not in a bump for each vessel)
        knots = [q.convex_hull for k in sorted(set(group[t] for t in deep))
                 for q in polys_of(unary_union([g.buffer(0.6 * SHEATH) for t, g in deep.items() if group[t] == k]).buffer(1.2 * MM, join_style=1).buffer(-1.2 * MM, join_style=1))]
        bands = {}
        for name, pairs in v['walls'].items():
            lines = [q for a, b in pairs if a in land and b in land for q in getattr(shared(land[a], land[b]), 'geoms', [shared(land[a], land[b])]) if not q.is_empty]
            bands[name] = unary_union([evened(q, knots, WALL / 2 + 0.1 * MM).buffer(WALL / 2, cap_style=1) for q in lines] or [Polygon()])
        every = unary_union(list(bands.values()))
        assert all(g.distance(every) > 0.05 * MM for g in deep.values()), {k: round(g.distance(every) / MM, 2) for k, g in deep.items()}
        # (the bones, the membrane and the walls divide the limb into its compartments: each muscle stays in its own)
        own = {}
        for q in polys_of(free.difference(every.buffer(0.02 * MM))):
            best = max(land, key=lambda g: land[g].intersection(q).area)
            assert q.area < 0.5 * MM ** 2 or land[best].intersection(q).area > 0.9 * q.area, ('a wall is not closed', best, q.area / MM ** 2)
            own.setdefault(best, []).append(q)
        own = {k: unary_union(q) for k, q in own.items()}
        assert all(own[k].intersection(g).area > 0.9 * g.area for k, g in land.items())
        assert all(own[group[k]].contains(g) for k, g in deep.items()), 'a vessel or nerve lies outside the compartment of its group'
        muscles = {k: _area(g.intersection(own[group[k]])) for k, g in muscles.items()}
        # ---- two muscles meet in the middle of what they share and of what the models leave free between them
        core = cores(muscles)
        mine = nearest(core, room)
        reach = {k: muscles[k].buffer(GROW, join_style=1).intersection(own[group[k]]) for k in muscles}
        grown = {k: _area(mine[k].intersection(reach[k]).intersection(room)) for k in muscles}
        grown = {k: _area(unary_union([q for q in polys_of(g) if q.intersects(core[k])])) for k, g in grown.items()}   # (no islands)
        for _ in range(3):                                            # what stays free beside a muscle, behind a membrane or a pocket, goes to the muscles that touch it
            free = [q for q in polys_of(room.difference(unary_union(list(grown.values())))) if q.area > 0.02 * MM ** 2]
            more = {}
            for q in free:
                touch = {k: g for k, g in grown.items() if g.distance(q) < 0.02 * MM}
                for k, g in (nearest(touch, q) if len(touch) > 1 else {k: q for k in touch}).items():
                    g = g.intersection(reach[k])
                    more.setdefault(k, []).extend(p for p in polys_of(g) if p.distance(grown[k]) < 0.02 * MM)
            if not more:
                break
            grown = {k: _area(unary_union([g, *more.get(k, [])]).buffer(0.01 * MM).buffer(-0.01 * MM).buffer(0)) for k, g in grown.items()}      # (the last step: an outline may cross itself after the two before it)
        grown = {k: _area(g.buffer(-0.2 * MM, join_style=1).buffer(0.2 * MM, join_style=1)) for k, g in grown.items()}      # (no hair-thin tongues)
        grown = {k: _area(unary_union([q for q in polys_of(g) if q.area > 0.02 * max(p.area for p in polys_of(g))])) for k, g in grown.items()}
        # ---- a muscle whose model is cut in two pieces here (its two heads, or two parts of it) shows both: they meet along
        # the line midway between the two, and there each has its sheath
        self.seams = {}
        for k, g in grown.items():
            heads = {i: q for i, q in enumerate(smoothed(piece).intersection(g) for piece in polys_of(raw[k]['shape'])) if q.area > 1.0 * MM ** 2}
            lots = nearest(heads, g) if len(heads) > 1 else {}
            lines = [evened(q, reach=1.0 * MM) for i in lots for j in lots if i < j for q in getattr(shared(lots[i], lots[j]), 'geoms', [shared(lots[i], lots[j])]) if q.length > 1.0 * MM]
            if lines:                                                 # (each carried on a little at both ends: through the sheath round the muscle)
                self.seams[k] = unary_union([LineString([np.array(c[0]) + 0.4 * MM * unit(np.array(c[0]) - np.array(c[1])), *c, np.array(c[-1]) + 0.4 * MM * unit(np.array(c[-1]) - np.array(c[-2]))])
                                             for c in (list(q.coords) for q in lines)])
        walls = {name: _area(band.intersection(inside).difference(hard)) for name, band in bands.items()}
        for name, a in v.get('lines', {}).items():                    # (a sheet that lies on the muscles of one group: what they leave free on their side of the border lies beyond it)
            on = unary_union([g for k, g in grown.items() if group[k] == a])
            gap = [q for q in polys_of(own[a].difference(unary_union([on, sheath]))) if q.distance(walls[name]) < 0.05 * MM]
            bed = unary_union([walls[name], *gap]).buffer(0.03 * MM, join_style=1)
            on = unary_union([on, on.buffer(1.5 * MM, join_style=1).buffer(-1.5 * MM, join_style=1).intersection(bed)])       # (it does not follow a sharp notch between two of the muscles to its end)
            line = on.buffer(WALL, join_style=1).difference(on).intersection(bed).buffer(0.05 * MM, join_style=1).buffer(-0.05 * MM, join_style=1)
            walls[name] = _area(unary_union([q for q in polys_of(line) if q.area > 0.05 * MM ** 2]))
        if len(v.get('canal', ())) > 2:                               # (a room between the muscles: with the loose tissue left free beside its vessels)
            name = v['canal'][0]
            left = room.difference(unary_union([*grown.values(), *walls.values(), every.intersection(inside)]))
            left = _area(unary_union([q for q in polys_of(left) if q.distance(canal[name]) < 0.02 * MM] or [Polygon()]))
            left = left.intersection(left.buffer(-0.4 * MM, join_style=1).buffer(0.85 * MM, join_style=1))                 # (no hair-thin tongues)
            canal[name] = _area(unary_union([canal[name], *[q for q in polys_of(left) if q.distance(canal[name]) < 0.02 * MM]]).buffer(0.02 * MM, join_style=1).buffer(-0.02 * MM, join_style=1))
        if v.get('roof'):                                             # (the sheet that closes the canal lines the deep face of the muscle over it)
            name, over_it = v['roof']
            lining = [q for g in canal.values() for q in polys_of(g.buffer(WALL, join_style=1).difference(g).intersection(grown[over_it].buffer(0.05 * MM)))]
            assert lining, 'the canal does not lie under its roof'
            walls[name] = _area(max(lining, key=lambda q: q.area))
        self.groups = {k: _area(g) for k, g in own.items()}
        # ---- the fascia round it all, the tissue under the skin with its veins and nerves, the skin
        fascia = _area(unary_union([ring, walls.pop(v['fascia'], Polygon())]))
        for name, a in v.get('covers', {}).items():                   # (a sheet that is the deep fascia over the muscles of its group: from where they lie against it)
            on = unary_union([g for k, g in grown.items() if group[k] == a])
            along = inside.exterior.intersection(on.buffer(0.3 * MM, join_style=1))
            cover = ring.intersection(along.buffer(FASCIA + 0.05 * MM, cap_style=2)).difference(unary_union(list(sheets.values()) or [Polygon()]))
            cover = unary_union([q for q in polys_of(cover) if q.area > 0.5 * MM ** 2])
            assert not cover.is_empty, (name, 'the muscles of its group do not lie under the fascia')
            # (a stretch of the fascia between this sheet and a band of the fascia that is too short to be drawn apart goes with the sheet)
            short = [q for q in polys_of(ring.difference(unary_union([cover, *sheets.values()]))) if q.area < 12 * MM ** 2 and q.distance(cover) < 0.05 * MM]
            walls[name] = _area(unary_union([walls[name], cover, *short]).buffer(0.05 * MM, join_style=1).buffer(-0.05 * MM, join_style=1))
            fascia = fascia.difference(unary_union([walls[name], *sheets.values()]))
            fascia = _area(unary_union([q for q in polys_of(fascia) if q.area > 0.05 * MM ** 2]))
        shell = inside.buffer(FASCIA, join_style=1)
        bare = unary_union([g.buffer(1.5 * MM) for g in bones.values()]).intersection(inside.exterior)        # where a bone lies right under the fascia
        fat = shell.buffer(UNDER, join_style=1)
        if not bare.is_empty:
            fat = fat.difference(bare.buffer(FASCIA + UNDER + 1.0 * MM, join_style=1).difference(shell.buffer(THIN, join_style=1)))
        covers = []                                                   # (the skin swells gently over a vein or nerve, with no pimple)
        for g in [q for g in outer for q in polys_of(g)]:
            c = np.array(g.centroid.coords[0])
            n = c - np.array(shapely.ops.nearest_points(shell.exterior, g.centroid)[0].coords[0])
            n = n / (np.linalg.norm(n) + 1e-12)
            far = max(float((np.array(q) - c) @ n) for q in g.exterior.coords)
            covers.append(Point(c + n * (far + OVER - SWELL)).buffer(SWELL, quad_segs=48))
        fat = unary_union([fat, shell.buffer(THIN, join_style=1), *covers])
        fat = largest(_filled(fat.buffer(25 * MM, join_style=1).buffer(-25 * MM, join_style=1)))             # (the skin lies smooth over the grooves and the veins)
        assert all(fat.contains(g.buffer(0.7 * OVER)) for g in outer) and fat.contains(shell.buffer(0.9 * THIN))
        skin = _area(fat.buffer(SKIN, join_style=1).difference(fat))
        assert all(not fat.buffer(SKIN).intersects(g) for g in self.beyond.values()), 'what is named as beyond the limb lies in it'
        # ---- the bones: the wall of compact bone round the marrow cavity, as thick as in the bone's own view
        marrow = {}
        for k, g in bones.items():
            spec = BONES[v['bones'][k]]
            q = self.raw[k]['P'][:, 1]
            share = (y - q.min()) / (q.max() - q.min())
            assert spec['shaft'][0] < share < spec['shaft'][1], (k, 'the level lies outside the shaft', share)
            marrow[k] = cavity(g, spec, share)
        # ---- the loose tissue: what the parts leave free under the fascia. A slit between two of them, too narrow to be seen,
        # is none: it goes to the muscle or the wall that it lies along
        left = _area(inside.difference(unary_union([hard, *tubes.values(), *walls.values(), fascia, *canal.values(), *grown.values()])))
        loose = _area(left.buffer(-SLIT / 2, join_style=1).buffer(SLIT / 2, join_style=1).intersection(left))
        more = {}
        for q in polys_of(left.difference(loose)):
            beside = {k: q.buffer(0.01 * MM).intersection(g.boundary).length for k, g in {**grown, **walls}.items() if g.distance(q) < 0.01 * MM}
            if beside:
                more.setdefault(max(beside, key=beside.get), []).append(q)
        close = lambda g, qs: _area(unary_union([g, *(q.buffer(0.01 * MM) for q in qs)]).difference(unary_union([hard, loose, *tubes.values()])))
        grown = {k: close(g, more[k]) if k in more else g for k, g in grown.items()}
        walls = {k: close(g, more[k]) if k in more else g for k, g in walls.items()}
        self.layers = {**tubes, **{'marrow:' + k: g for k, g in marrow.items()}, **bones, **ligs, **sheets, **walls, v['fascia']: fascia, **canal,
                       **grown, 'bc_loose_connective_tissue': loose, 'bc_subcutaneous_tissue': _area(fat.difference(inside)), 'bc_skin': skin}
        self.kind = {**of, **{k: 'wall' for k in walls}, **{'marrow:' + k: 'marrow' for k in marrow}, **{k: 'band' for k in sheets}}
        self.muscles, self.tubes, self.bones = list(grown), list(tubes), list(bones)
        self.middle = np.array(fat.centroid.coords[0])
        self._drawn = {}

    def drawn(self, tol):
        """The layers fitted to each other, as they are drawn at one level of detail."""
        if tol not in self._drawn:
            self._drawn[tol] = fitted(self.layers, tol, slit=0.4 * MM)
        return self._drawn[tol]

    def mark(self, k, piece):
        """How much of a piece of a muscle's cut face is belly, by the marks of the muscle's own model (1 belly, 0 tendon or
        aponeurosis; the model goes from one to the other over a few centimetres at each end of the muscle)."""
        P, belly = self.raw[k]['P'], self.raw[k]['belly']
        near = np.abs(P[:, 1] - self.v['y']) < 12 * MM
        near = near if near.sum() > 10 else np.ones(len(P), bool)
        d, i = cKDTree(P[near][:, [0, 2]]).query(shapely.get_coordinates(shapely.segmentize(piece.exterior, 0.5 * MM)), k=4)
        w = 1 / (d + 1e-5)
        return float(((belly[near][i] * w).sum(1) / w.sum(1)).mean())

    def tendon(self, k, piece):
        """Whether a piece of a muscle's cut face is tendon or aponeurosis there: where the app draws the muscle pale."""
        return self.mark(k, piece) < 0.5


# ------------------------------------------------------------------ the slice as a solid
THICK = 8.0 * MM           # how thick the slice is
HAIR = 0.05 * MM           # what is drawn behind a cut face to show between the bundles
MARROW = 'bc_yellow_marrow'
VESSEL_WALL = {'artery': 0.35 * MM, 'vein': 0.18 * MM, 'nerve': 0.15 * MM}     # the wall of a vessel and the sheath of a nerve, as they are drawn


def within(L, k, g, tol):
    """The cut face of a muscle inside its sheath (g: the face as it is drawn, about the slice's middle). A muscle that the
    model has in two pieces at this level has a sheath round each: the line along which the two meet is as wide as both."""
    core = g.buffer(-RIM, join_style=1)
    if k in L.seams:
        seam = shapely.affinity.translate(L.seams[k], *-L.middle).simplify(tol)
        core = _area(unary_union([q for q in polys_of(core.difference(seam.buffer(RIM, cap_style=2))) if q.area > (4 * RIM) ** 2]))
    return core


def flat(g, z=0.0, **how):
    m = prism(g, z, z, bottom=False, walls=False)
    return Mesh(m.pos, m.nrm, m.tri, **how) if how else m


def cells(shape, size, seed):
    """A shape divided into cells of about one size, no two alike (the bundles of a muscle, the lobules of fat)."""
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = shape.bounds
    dx, dy = size, size * math.sqrt(3) / 2
    ii, jj = np.meshgrid(np.arange(-1, int((x1 - x0) / dx) + 3), np.arange(-1, int((y1 - y0) / dy) + 3))
    pts = np.column_stack([x0 + (ii.ravel() + 0.5 * (jj.ravel() % 2)) * dx, y0 + jj.ravel() * dy])
    pts = pts + rng.uniform(-0.3, 0.3, pts.shape) * size
    pts = pts[shapely.dwithin(shapely.points(pts), shape, 1.5 * size)]
    box = shapely.box(x0 - 3 * size, y0 - 3 * size, x1 + 3 * size, y1 + 3 * size)
    vor = shapely.get_parts(shapely.voronoi_polygons(shapely.multipoints(pts), extend_to=box))
    vor = vor[shapely.intersects(vor, shape)]
    out = [q for g in shapely.intersection(vor, shape) for q in polys_of(g) if q.area > 0]
    # a crumb at the edge joins the neighbour with which it shares the longest side
    least = 0.3 * dx * dy
    tree, owner = shapely.STRtree(out), list(range(len(out)))
    for i in sorted((i for i, q in enumerate(out) if q.area < least), key=lambda i: out[i].area):
        near = {owner[j] for j in tree.query(out[i], predicate='intersects') if owner[j] != owner[i]}
        best = max(near, key=lambda j: out[owner[i]].intersection(out[j]).length, default=None)
        if best is not None and out[owner[i]].intersection(out[best]).length > 0:
            out[best] = out[best].union(out[owner[i]])
            gone = owner[i]
            owner = [best if o == gone else o for o in owner]
    return [largest(out[i]) for i in sorted(set(owner))]


def bundles(shape, size, seed, big=4.0):
    """A shape divided into bundles, and these gathered into larger ones: [(bundle, the larger bundle it belongs to)]."""
    own, lot = cells(shape, size, seed), cells(shape, big * size, seed + 1)
    at = shapely.STRtree(lot).nearest(shapely.point_on_surface(np.array(own, dtype=object)))
    whole = {i: unary_union([q for q, j in zip(own, at) if j == i]) for i in set(at.tolist())}
    return [(q, whole[i]) for q, i in zip(own, at.tolist())]


def faces(pairs, line, wide=2.0):
    """The cut faces of bundles: each drawn a little smaller than it is, so that the ground shows between two of them
    (line: half the breadth of that), and wider between two larger bundles."""
    inner, out = {}, []
    for q, g in pairs:
        if id(g) not in inner:
            inner[id(g)] = g.buffer(-wide * line, join_style=2, mitre_limit=2.0)
        f = q.buffer(-line, join_style=2, mitre_limit=2.0).intersection(inner[id(g)])
        out.append(_area(unary_union([p for p in polys_of(f) if p.area > (2 * line) ** 2] or [Polygon()])))
    return out


def seed_of(name):
    import zlib
    return zlib.crc32(name.encode())


DETAIL = {'low': dict(tol=0.25 * MM, bundle=3.0 * MM, lobule=0.0), 'medium': dict(tol=0.15 * MM, bundle=2.0 * MM, lobule=4.5 * MM),
          'full': dict(tol=0.08 * MM, bundle=1.3 * MM, lobule=3.2 * MM)}       # how fine a view is drawn at each level of detail
PEN = {'muscle': 0.05 * MM, 'fat': 0.06 * MM}                         # half the breadth of the ground between two bundles, two lobules
_BUNDLES = {}


def bundles_of(key, k, lv):
    """The bundles of one layer of a view at one level of detail: [(piece of its cut face, tendon or not, its bundles)]."""
    at = key, k, lv['tol'], lv['bundle']
    if at not in _BUNDLES:
        L = level(key)
        g = shapely.affinity.translate(L.drawn(lv['tol'])[k], *-L.middle)
        if L.kind.get(k) == 'muscle':
            rows = [(q, L.tendon(k, shapely.affinity.translate(q, *L.middle))) for q in polys_of(within(L, k, g, lv['tol']))]
            _BUNDLES[at] = [(q, pale, bundles(q, lv['bundle'], seed_of(k)) if lv['bundle'] and not pale else None) for q, pale in rows]
        else:
            _BUNDLES[at] = [(q, False, bundles(q, lv['lobule'], seed_of(k), big=3.0) if lv['lobule'] else None) for q in polys_of(g)]
    return _BUNDLES[at]


def slab(key, lv):
    """The slice of the limb: every layer a solid with the cut face in front (z = 0), seen from below."""
    L = level(key)
    o = L.middle
    drawn = {k: shapely.affinity.translate(g, *-o) for k, g in L.drawn(lv['tol']).items() if not g.is_empty}
    out = Parts()
    for k, g in drawn.items():
        kind = L.kind.get(k)
        if kind == 'muscle' or k == 'bc_subcutaneous_tissue':
            out.put(k, prism(g, -THICK, 0.0, top=False))
            if kind == 'muscle':
                out.put(k, flat(g.difference(within(L, k, g, lv['tol'])), pale=True))
            for q, pale, own in bundles_of(key, k, lv):
                if own:
                    out.put(k, flat(q, -HAIR, line=1.0), flat(unary_union(faces(own, PEN['muscle' if kind == 'muscle' else 'fat']))))
                else:
                    out.put(k, flat(q, pale=pale))
        elif kind in VESSEL_WALL:
            out.put(k, prism(g, -THICK, 0.0, top=False), flat(g, -HAIR, line=1.0), flat(g.buffer(-VESSEL_WALL[kind], join_style=1)))
        elif kind == 'band':                                          # (a band of the fascia is tendon all through: pale, as the app draws a tendon)
            m = prism(g, -THICK, 0.0)
            out.put(k, Mesh(m.pos, m.nrm, m.tri, pale=True))
        else:
            out.put(MARROW if kind == 'marrow' else k, prism(g, -THICK, 0.0))
    return out


# ------------------------------------------------------------------ a piece of muscle, enlarged
TIMES = 25                 # how many times larger than the slice
WINDOW = (3.8 * MM, 0.35 * MM, 2.6 * MM)      # the piece: its breadth, how far it reaches out past the muscle's edge, how deep into the muscle
BLOCK = 24.0 * MM          # how thick the enlarged piece is (as it is drawn)
PULL = (14.0 * MM, 10.0 * MM)                 # how far one bundle stands out of the piece, and one fibre out of that bundle
FIBRE = (0.42 * MM, 0.012 * MM, 0.055 * MM, 0.004 * MM)   # the smallest bundles and half the ground between two; a fibre and half the ground between two


def piece(key, lv):
    """The edge of one muscle under the deep fascia, enlarged: the same cut, with the bundles of the slice and what they are made of."""
    L = level(key)
    name, way = L.v['piece']
    fine = DETAIL['full']
    D = {k: shapely.affinity.translate(g, *-L.middle) for k, g in L.drawn(fine['tol']).items() if not g.is_empty}
    way = np.array(way, float) / np.linalg.norm(way)
    c = np.asarray(largest(D[name]).exterior.coords)
    at = c[np.argmax(c @ way)]
    turn = math.atan2(way[0], way[1])
    wide, outside, deep = WINDOW
    box = shapely.box(-wide / 2, -deep, wide / 2, outside)
    home = lambda g: shapely.affinity.translate(shapely.affinity.rotate(g, turn, origin=tuple(at), use_radians=True), *-at)
    big = lambda g: shapely.affinity.scale(g, TIMES, TIMES, origin=(0, 0))
    to = lambda g: big(_area(home(g).intersection(box)))
    out = Parts()
    here = {k: to(g) for k, g in D.items()}
    here = {k: g for k, g in here.items() if g.area > (0.02 * MM * TIMES) ** 2}
    assert set(here) <= {name, 'bc_subcutaneous_tissue', L.v['fascia'], 'bc_loose_connective_tissue'}, sorted(here)
    for k in (L.v['fascia'], 'bc_loose_connective_tissue'):
        if k in here:
            out.put(k, prism(here[k], -BLOCK, 0.0))
    k = 'bc_subcutaneous_tissue'
    if k in here:
        out.put(k, prism(here[k], -BLOCK, 0.0))
    # the muscle: its sheath, the ground between its bundles, the bundles and their fibres
    rim = to(D[name].difference(within(L, name, D[name], fine['tol'])))
    inner = to(within(L, name, D[name], fine['tol']))
    out.put('bc_epimysium', prism(rim, -BLOCK, 0.0))
    out.put('bc_perimysium', prism(inner, -BLOCK, -2 * HAIR))
    rows = [(q, f) for _q, pale, own in bundles_of(key, name, fine) if own for (q, _g), f in zip(own, faces(own, PEN['muscle']))
            if not f.is_empty and home(q).intersects(box)]
    whole = [i for i, (q, f) in enumerate(rows) if box.buffer(-0.05 * MM).contains(home(q))]
    assert whole, 'no bundle lies whole in the piece'
    best = min(whole, key=lambda i: home(rows[i][0]).centroid.distance(Point(0, -deep / 2)))
    size, line, fibre, gap = FIBRE
    for i, (q, f) in enumerate(rows):
        small = [p.buffer(-line, join_style=2, mitre_limit=2.0) for g in polys_of(f) for p in cells(g, size, seed_of(name) + 7 * i)]
        small = [p for g in small for p in polys_of(g) if p.area > (2 * line) ** 2 and home(p).intersects(box)]
        fibres = [[t for g in cells(p, fibre, seed_of(name) + 13 * i + j) for t in polys_of(g.buffer(-gap, join_style=2, mitre_limit=2.0))] for j, p in enumerate(small)]
        ground, tops = unary_union([to(p) for p in small]), [to(t) for own in fibres for t in own]
        tops = [t for t in tops if not t.is_empty]
        if i != best:
            out.put('bc_muscle_fascicle', flat(ground, -HAIR, line=1.0), flat(unary_union(tops)))
            continue
        # one bundle stands out of the piece in its sheath, and one of its fibres out of the bundle in its own
        up, more = PULL
        body, cell = to(f), to(q)
        out.put('bc_perimysium', prism(cell.difference(body), -2 * HAIR, 0.55 * up), flat(body, up - 2 * HAIR))
        out.put('bc_muscle_fibre', prism(body, 0.0, up - 2 * HAIR, top=False, bottom=False))
        out.put('bc_endomysium', flat(ground, up - HAIR))
        mid = min(range(len(tops)), key=lambda j: tops[j].centroid.distance(body.centroid) if tops[j].geom_type == 'MultiPolygon' and len(tops[j].geoms) == 1 else 1e9)
        out.put('bc_muscle_fibre', flat(unary_union([t for j, t in enumerate(tops) if j != mid]), up), prism(tops[mid], up, up + more))
        out.put('bc_endomysium', prism(tops[mid].buffer(gap * TIMES, join_style=1).difference(tops[mid]), up - HAIR, up + 0.5 * more))
    return out


_ROOM = {}
GAP = 12.0 * MM            # room between the two pieces of a view


def room(key):
    """Where the two pieces of the view stand: the slice on the left, the enlarged piece of muscle on the right (the same at every level of detail)."""
    if key not in _ROOM:
        L = level(key)
        a = np.array(shapely.affinity.translate(L.layers['bc_skin'], *-L.middle).bounds).reshape(2, 2)
        wide, outside, deep = WINDOW
        b = np.array([[-wide / 2, -deep], [wide / 2, outside]]) * TIMES
        full = np.ptp(a[:, 0]) + GAP + np.ptp(b[:, 0])
        _ROOM[key] = {'slice': (-full / 2 - a[0, 0], -a[:, 1].mean(), 0.0), 'piece': (full / 2 - b[1, 0], -b[:, 1].mean(), 0.0)}
    return _ROOM[key]


def limb_view(lv, rng, key, which):
    """One piece of the view, where it stands."""
    out = {'slice': slab, 'piece': piece}[which](key, lv)
    return {k: m.transformed(translate(*room(key)[which])) for k, m in out.items()}


def spots(key):
    """Where each vessel and nerve lies on the slice as it stands in the view: the box (x0, y0, x1, y1) round its cut face.
    A nerve of the skin is cut in several places, its branches far apart: the box holds those that lie together (within 20 mm
    of one another) and make up most of it, so that a view which frames the part shows them large enough to see."""
    L = level(key)
    by = np.array(room(key)['slice'][:2]) - L.middle
    out = {}
    for k in L.tubes:
        sets = []
        for q in polys_of(L.layers[k]):
            near = [c for c in sets if any(q.distance(o) < 20 * MM for o in c)]
            sets = [c for c in sets if not any(c is n for n in near)] + [[q, *(o for n in near for o in n)]]
        if sets:
            best = unary_union(max(sets, key=lambda c: sum(o.area for o in c)))
            out[k] = [round(float(v), 5) for v in (np.array(best.bounds).reshape(2, 2) + by).ravel()]
    return out


def cuts(key):
    """In how many places the slice meets a vessel or nerve, for those it meets more than once (the branches of a nerve of the skin)."""
    L = level(key)
    return {k: n for k in L.tubes for n in [len(polys_of(L.layers[k]))] if n > 1}


def pale(key):
    """The muscles of which the slice meets only tendon or aponeurosis: their cut face is drawn pale."""
    return [k for k in level(key).muscles if all(tendon for _q, tendon, _own in bundles_of(key, k, DETAIL['full']))]


def marks(key):
    """For the muscles whose cut face is drawn pale: the mean mark of the model there (0 tendon, under 0.5 drawn as tendon).
    Near 0 the slice meets the tendon for certain; nearer 0.5 it lies where the model goes over into the belly, and where
    that is in a real muscle no card may state (build_content.py)."""
    L = level(key)
    out = {}
    for k in pale(key):
        rows = [(q.area, L.mark(k, q)) for q in polys_of(L.layers[k])]
        out[k] = round(sum(a * m for a, m in rows) / sum(a for a, _ in rows), 2)
    return out


def heads(key):
    """The muscles whose cut face is in more than one piece, each in its own sheath, with how many (the two heads of a muscle,
    or two parts of it that the model has apart at this level): their cards say so (build_content.py)."""
    L = level(key)
    return {k: n for k in L.seams for n in [len(bundles_of(key, k, DETAIL['full']))] if n > 1}


def areas(key):
    """How large the cut face of each muscle, vessel and nerve is on the slice, in mm2 (a part that several levels cut opens
    the view of the level that shows most of it: build_content.py)."""
    L = level(key)
    return {k: round(L.layers[k].area / MM ** 2, 1) for k in (*L.muscles, *L.v.get('bands', ()), *L.tubes) if k in L.layers}


TISSUE = ['bc_epimysium', 'bc_perimysium', 'bc_muscle_fascicle', 'bc_muscle_fibre', 'bc_endomysium']       # what the enlarged piece adds


def order(key, parts):
    """The parts of a view in the order in which they are listed: from the bones outward, then the enlarged piece's own."""
    v = VIEWS[key]
    first = [*v['bones'], MARROW, *sorted(k for k in parts if k.startswith('lig.')), *(k for g in v['groups'].values() for k in g), *v.get('canal', ())[:1], *v.get('roof', ())[:1],
             *v['walls'], v['fascia'], *v.get('bands', ()), 'bc_loose_connective_tissue', *v['under'], 'bc_subcutaneous_tissue', 'bc_skin', *TISSUE]
    assert not set(parts) - set(first), sorted(set(parts) - set(first))
    return [k for k in dict.fromkeys(first) if k in parts]
