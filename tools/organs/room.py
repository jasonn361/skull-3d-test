"""Step 3: room for what lies against the heart.

The source heart (the BodyParts3D wall, Z-Anatomy's chambers) is about 1 cm too deep from front to back for the
body it sits in: the oesophagus and the descending aorta, which pass behind the left atrium (Gray's Anatomy,
"The heart": the base "is separated from the vertebral column by the oesophagus, aorta and thoracic duct";
TeachMeAnatomy, "The oesophagus": its thoracic part lies behind the left atrium), run through the atrium's back
wall and cavity in both source models; the left main bronchus, which passes above and behind the left atrium
(TeachMeAnatomy, "The heart": the tracheal bifurcation and the bronchi lie behind the base), dips 3.5 mm into
the atrium's upper left corner where the left pulmonary veins enter.

Four fits, each leaving room for the pericardium between the heart and its neighbour:

1. The heart's back wall is moved forward until the oesophagus and the aorta lie ROOM behind it. The move is one
   field for everything in the heart (chambers, valves, coronary vessels: Fit.warp): full at the back wall, fading
   to nothing REACH further forward, so the wall keeps its thickness and nothing at the front of the heart moves.
   It runs along the front-to-back line only, so the heart seen from the front or the back keeps its outline.
2. away(): where the heart's wall is still nearer than AIR_ROOM to the trachea or a bronchus (this body's real
   airway, which is not bent), it is moved straight off the airway's surface. That move too is one field for
   everything in the heart: full within FLAT of the place (which so keeps its shape), fading to nothing over
   FADE beyond, so the wall keeps its thickness.
3. away() again, off the diaphragm: the ventricles' lower surface with the vessels on it, which dips up to
   1.6 mm into the diaphragm in the source models, is lifted to DIA_ROOM above it (the heart rests on the central tendon with the
   pericardium between: Gray's Anatomy, "The pericardium"). The stump of the inferior vena cava on the right
   atrium is left alone: it passes through the diaphragm.
4. away() once more, off the front chest wall (sternum, costal cartilages, ribs, the muscles on their inner
   face). In the source models the right ventricle's outflow part (the conus) lies 0.8 mm from the transversus
   thoracis behind the third space and the fourth cartilage, 2 to 4 cm left of the midline: no room for the
   pericardium, let alone for what lies in front of it there. Down to the fourth cartilage the left lung's thin
   front border and the pleura cover the heart (Gray's Anatomy, "The lungs": the anterior border of the left lung
   leaves the sternal line at the fourth cartilage; Vo Truong Toan lecture, "Doi chieu cua phoi va mang phoi":
   the same); only below that does the pericardium lie bare against the chest wall. So the heart's wall and the
   pulmonary trunk are moved to FRONT_ROOM behind the chest wall (the sac's FIT, and FRONT_GAP in front of the
   sac: pericardium.py), and a coronary vessel on the wall to VESSEL_ROOM.

Run: /tmp/bvenv/bin/python -I tools/organs/room.py [WORK]
Out: WORK/heart_fit.npz (the pieces of heart.npz, fitted), WORK/room.npz (the fields), WORK/room_report.json"""
import sys, os, json
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sources import WORK as WORK_DEFAULT, load_src, load_bp, BP, HEART_VESSELS  # noqa: E402

CELL = 0.0005         # the fields' step across (x) and up (y)
ROOM = 0.0024         # how far behind the heart's wall the oesophagus and aorta end up (the sac lies between)
PLATEAU = 0.008       # depth in front of the back wall that moves in full (the wall itself)
REACH = 0.026         # ... and the further depth over which the move fades out
BEHIND = ('Oesophagus', 'Thoracic aorta')
AIR_ROOM = 0.0024     # how far the heart's wall ends up from the trachea and the bronchi
DIA_ROOM = 0.0020     # ... and the ventricles' lower surface above the diaphragm
FRONT_GAP = 0.0030    # what lies between the sac and the front chest wall: the lung's thin front border and the pleura
FRONT_ROOM = 0.0055   # how far the heart's wall ends up behind the front chest wall (the sac's fit of 2.5 mm and FRONT_GAP)
VESSEL_ROOM = 0.0035  # ... and a coronary vessel on it (the sac lies right on such a vessel)
WALL = [('models/thorax/thorax_full.glb', ('manubrium', 'sternum_body', 'cartilage.costal_', 'rib_')),
        ('models/thorax_muscles/muscles_full.glb', ('muscle.transversus_thoracis', 'muscle.internal_intercostals', 'muscle.innermost_intercostals'))]
FLAT = 0.006          # everything this near a place that has to move moves with it in full (it keeps its shape)
FADE = 0.020          # ... and the further distance over which the move fades out
AWAY_CELL = 0.001     # the step of those moves' fields


def samples(v, f, step):
    """points on a triangle mesh, about `step` apart"""
    v = np.asarray(v, dtype=np.float64); a, b, c = v[f[:, 0]], v[f[:, 1]], v[f[:, 2]]
    n = np.maximum(np.ceil(np.maximum(np.linalg.norm(b - a, axis=1), np.linalg.norm(c - a, axis=1)) / step).astype(int), 1)
    out = [v]
    for k in np.unique(n):
        m = n == k
        i, j = np.meshgrid(np.arange(k + 1), np.arange(k + 1), indexing='ij')
        ok = i + j <= k
        u, w = i[ok] / k, j[ok] / k
        out.append((a[m][:, None] + u[None, :, None] * (b[m] - a[m])[:, None] + w[None, :, None] * (c[m] - a[m])[:, None]).reshape(-1, 3))
    return np.concatenate(out)


def tube_samples(line, step):
    """points on the tube round a line [[x, y, z, diameter], ...]"""
    a = np.asarray(line, dtype=np.float64)
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(a[:, :3], axis=0), axis=1))])
    u = np.arange(0, s[-1], step)
    p = np.stack([np.interp(u, s, a[:, k]) for k in range(4)], 1)
    t = np.gradient(p[:, :3], axis=0); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-12)[:, None]
    e1 = np.cross(t, [1.0, 0, 0]); e1 /= np.maximum(np.linalg.norm(e1, axis=1), 1e-12)[:, None]
    e2 = np.cross(t, e1)
    ang = np.linspace(0, 2 * np.pi, int(np.ceil(np.pi * a[:, 3].max() / step)), endpoint=False)
    ring = np.cos(ang)[None, :, None] * e1[:, None] + np.sin(ang)[None, :, None] * e2[:, None]
    return (p[:, None, :3] + (p[:, 3] / 2)[:, None, None] * ring).reshape(-1, 3)


class Map:
    """a field over (x, y) cells"""

    def __init__(self, lo, hi, cell=CELL):
        self.lo = np.asarray(lo, dtype=np.float64); self.cell = cell
        self.n = np.ceil((np.asarray(hi) - self.lo) / cell).astype(int) + 1

    def index(self, p):
        return np.clip(np.round((p[:, :2] - self.lo) / self.cell).astype(int), 0, self.n - 1)

    def most(self, p, sign):
        """per cell the largest (sign +1) or smallest (-1) z of the points; nan where none"""
        ij = self.index(p)
        out = np.full(self.n, -np.inf)
        np.maximum.at(out, (ij[:, 0], ij[:, 1]), sign * p[:, 2])
        out[~np.isfinite(out)] = np.nan
        # (a cell with no point between cells that have one: its neighbours' value)
        hole = np.isnan(out)
        near = ndimage.grey_dilation(np.where(hole, -np.inf, out), size=3)
        fill = hole & np.isfinite(near) & (ndimage.uniform_filter((~hole).astype(float), 3) > 0.5)
        out[fill] = near[fill]
        return sign * out

    def at(self, field, p):
        c = ((p[:, :2] - self.lo) / self.cell).T
        return ndimage.map_coordinates(field, c, order=1, mode='nearest')


def envelope(need, sigma, passes=40, sign=1):
    """a smooth field that is nowhere below `need` (sign +1) or nowhere above it (-1)"""
    need = sign * need
    e = need.copy()
    for _ in range(passes):
        e = np.maximum(need, ndimage.gaussian_filter(e, sigma))
    return sign * e


def spread(field):
    """a field with its empty (nan) cells given the value of the nearest filled cell"""
    idx = ndimage.distance_transform_edt(np.isnan(field), return_distances=False, return_indices=True)
    return field[tuple(idx)]


class Fit:
    """the heart's fit to what lies against it: warp(points) moves points of the heart (forward off the
    oesophagus and aorta, then off the airway, then off the diaphragm, then off the front chest wall)"""

    def __init__(self, path):
        d = np.load(path)
        self.map = Map(d['lo'], d['lo'] + (np.asarray(d['move'].shape) - 1) * float(d['cell']), float(d['cell']))
        self.move, self.back = d['move'], d['back']
        self.plateau, self.reach = float(d['plateau']), float(d['reach'])
        self.off = []
        while f'away{len(self.off)}' in d.files:
            k = len(self.off)
            self.off.append(Shift(d[f'away{k}_lo'], float(d[f'away{k}_cell']), d[f'away{k}']))

    def forward(self, p):
        p = np.asarray(p, dtype=np.float64)
        e = self.map.at(self.move, p)
        t = np.clip((p[:, 2] - self.map.at(self.back, p) - self.plateau) / self.reach, 0, 1)
        out = p.copy()
        out[:, 2] += e * (1 - t * t * (3 - 2 * t))
        return out

    def warp(self, p):
        p = self.forward(p)
        for off in self.off:
            p = p + off.at(p)
        return p

    def warp_line(self, line):
        """a line [[x, y, z, diameter], ...]"""
        a = np.asarray(line, dtype=np.float64).copy()
        a[:, :3] = self.warp(a[:, :3])
        return a


class Shift:
    """a move (dx, dy, dz) over the (x, y, z) cells of a box; nothing moves outside the box"""

    def __init__(self, lo, cell, field):
        self.lo = np.asarray(lo, dtype=np.float64); self.cell = float(cell); self.field = np.asarray(field, dtype=np.float64)

    def at(self, p):
        c = ((np.asarray(p, dtype=np.float64) - self.lo) / self.cell).T
        return np.stack([ndimage.map_coordinates(self.field[..., k], c, order=1, mode='constant', cval=0.0) for k in range(3)], 1)


def away(points, dist, room, flat=FLAT, reach=FADE, cell=AWAY_CELL, passes=8, done=0.00003):
    """The move that takes the points nearer than `room` (one value, or one per point) to an obstacle straight off it. dist(P) -> (signed
    distance to the obstacle, the unit direction away from it). Each such place moves by what it lacks, and so
    does everything within `flat` of it (the place moves as one piece, so its shape is kept); beyond that the
    move fades to nothing over `reach`. The direction is the blend of the directions over the place. Returns
    (Shift or None, report)."""
    points = np.asarray(points, dtype=np.float64)
    room = np.broadcast_to(np.asarray(room, dtype=np.float64), (len(points),))       # (one room for all, or one per point)
    S, N = dist(points)
    bad = room - S > done
    rep = {'points_too_near': int(bad.sum()), 'nearest_before_mm': round(float(S.min()) * 1000, 2), 'most_lacking_mm': round(float((room - S).max()) * 1000, 2)}
    if not bad.any():
        return None, rep
    pad = flat + reach + 3 * cell
    lo = points[bad].min(0) - pad
    n = np.ceil((points[bad].max(0) + pad - lo) / cell).astype(int) + 1
    box = ((points > lo) & (points < lo + (n - 1) * cell)).all(1)
    P = points[box]; room = room[box]
    shift = Shift(lo, cell, np.zeros((*n, 3)))
    R = int(round((flat + reach) / cell)); g = np.arange(-R, R + 1) * cell
    d = np.sqrt(g[:, None, None] ** 2 + g[None, :, None] ** 2 + g[None, None, :] ** 2)
    fade = np.clip(1 - (np.clip(d - flat, 0, None) / reach) ** 2, 0, None) ** 2
    for k in range(passes):
        S, N = dist(P + shift.at(P))
        need = room - S
        bad = need > done
        if not bad.any():
            break
        ijk = tuple(np.round((P[bad] - lo) / cell).astype(int).T)
        most = np.zeros(n); np.maximum.at(most, ijk, need[bad])
        way = np.zeros((*n, 3)); np.add.at(way, ijk, need[bad][:, None] * N[bad])
        size = np.zeros(n)
        for i, j, l in np.argwhere(most > 0):
            sub = size[i - R:i + R + 1, j - R:j + R + 1, l - R:l + R + 1]
            np.maximum(sub, most[i, j, l] * fade, out=sub)
        way = np.stack([ndimage.gaussian_filter(way[..., c], flat / cell) for c in range(3)], -1)
        way /= np.maximum(np.linalg.norm(way, axis=-1), 1e-12)[..., None]
        shift.field += size[..., None] * way
    S, _ = dist(P + shift.at(P))
    size = np.linalg.norm(shift.field, axis=-1)
    rep.update({'passes': k + 1, 'nearest_after_mm': round(float(S.min()) * 1000, 2), 'most_lacking_after_mm': round(float((room - S).max()) * 1000, 2),
                'most_moved_mm': round(float(size.max()) * 1000, 2),
                'steepest_fade': round(float(np.abs(np.stack(np.gradient(size, cell))).max()), 2)})
    return shift, rep


if __name__ == '__main__':
    import igl
    import sdf
    WORK = sys.argv[1] if len(sys.argv) > 1 else WORK_DEFAULT
    heart = np.load(os.path.join(WORK, 'heart.npz'))
    curves = json.load(open(os.path.join(WORK, 'src', '_curves.json')))
    names = sorted({k[:-3] for k in heart.files if k.endswith('__v')})
    chambers = [k for k in names if 'atrium' in k or 'ventricle' in k]
    hv = np.concatenate([heart[k + '__v'] for k in chambers]).astype(np.float64)
    ov, of_, _ = load_src('Oesophagus', WORK)
    behind = np.concatenate([samples(ov, of_, CELL / 2)] + [tube_samples(l, CELL / 2) for l in curves['Thoracic aorta']['lines']])
    m = Map(hv[:, :2].min(0) - 0.02, hv[:, :2].max(0) + 0.02)
    back = m.most(hv, -1)                       # the heart's back surface
    front = m.most(behind, 1)                   # the front of what lies behind it
    need = np.where(~np.isnan(back) & ~np.isnan(front), np.maximum(front + ROOM - back, 0), 0.0)
    move = envelope(need, sigma=0.0025 / CELL)
    back_s = envelope(spread(back), sigma=0.002 / CELL, sign=-1)
    field = dict(lo=m.lo, cell=CELL, move=move.astype(np.float32), back=back_s.astype(np.float32), plateau=PLATEAU, reach=REACH)
    np.savez_compressed(os.path.join(WORK, 'room.npz'), **field)
    fit = Fit(os.path.join(WORK, 'room.npz'))

    # 2. off the airway (BodyParts3D's solid tree, the surface the airway pieces are built on), 3. off the diaphragm
    def nearest_of(solids):
        ats = [sdf.signed_closest(v, f) for v, f in solids]

        def at(P):
            S = np.full(len(P), np.inf); N = np.zeros((len(P), 3))
            for one in ats:
                s_, n_ = one(P)
                near = s_ < S
                S[near] = s_[near]; N[near] = n_[near]
            return S, N
        return at
    import trimesh
    dia = trimesh.load(os.path.join(HERE, '..', '..', 'models', 'thorax_muscles', 'muscles_full.glb'), process=False).geometry['muscle.diaphragm']
    ventricles = np.concatenate([heart[k + '__v'] for k in chambers if 'ventricle' in k]).astype(np.float64)
    coronary = [l for n in HEART_VESSELS for l in curves[n]['lines']]          # (they lie on the wall and move with it)
    wall = []                                                                  # the front chest wall, as one mesh
    box_lo, box_hi = hv.min(0) - 0.03, hv.max(0) + 0.03
    for path, starts in WALL:
        for n_, g in trimesh.load(os.path.join(HERE, '..', '..', path), process=False).geometry.items():
            v_ = np.asarray(g.vertices, dtype=np.float64)
            if n_.startswith(starts) and (v_.max(0) > box_lo).all() and (v_.min(0) < box_hi).all():
                wall.append((v_, np.asarray(g.faces, dtype=np.int64)))
    off_ = np.cumsum([0] + [len(v_) for v_, f_ in wall])[:-1]
    wall = [(np.concatenate([v_ for v_, f_ in wall]), np.concatenate([f_ + o for (v_, f_), o in zip(wall, off_)]))]
    pt_v = np.asarray(load_src('Pulmonary trunk', WORK)[0], dtype=np.float64)
    away_rep = {}
    for label, pts, solids, least, least_vessel in (('airway', hv, sdf.bodies(*load_bp(BP['trachea'])) + sdf.bodies(*load_bp(BP['bronchus'])), AIR_ROOM, AIR_ROOM),
                                                    ('diaphragm', ventricles, [(np.asarray(dia.vertices, dtype=np.float64), np.asarray(dia.faces, dtype=np.int64))], DIA_ROOM, DIA_ROOM),
                                                    ('chest wall', np.concatenate([hv, pt_v]), wall, FRONT_ROOM, VESSEL_ROOM)):
        body = fit.warp(pts)
        tubes = np.concatenate([tube_samples(fit.warp_line(l), 0.0005) for l in coronary])
        shift, rep = away(np.concatenate([body, tubes]), nearest_of(solids), np.concatenate([np.full(len(body), least), np.full(len(tubes), least_vessel)]))
        away_rep[label] = {'room_mm': least * 1000, 'room_for_a_coronary_vessel_mm': least_vessel * 1000, **rep}
        print(label, json.dumps(away_rep[label]), flush=True)
        if shift is not None:
            k = len(fit.off)
            field.update({f'away{k}_lo': shift.lo, f'away{k}_cell': shift.cell, f'away{k}': shift.field.astype(np.float32)})
            np.savez_compressed(os.path.join(WORK, 'room.npz'), **field)
            fit = Fit(os.path.join(WORK, 'room.npz'))
    out = {}
    for k in names:
        out[k + '__v'] = fit.warp(heart[k + '__v']); out[k + '__f'] = heart[k + '__f']
    np.savez_compressed(os.path.join(WORK, 'heart_fit.npz'), **out)

    # how it sits now
    rep = {'room_mm': ROOM * 1000, 'plateau_mm': PLATEAU * 1000, 'reach_mm': REACH * 1000,
           'most_moved_mm': round(float(move.max()) * 1000, 2), 'area_moved_cm2': round(float((need > 0).sum()) * CELL * CELL * 1e4, 1),
           'steepest_fade': round(float(move.max()) * 1.5 / REACH, 2), 'flat_mm': FLAT * 1000, 'fade_mm': FADE * 1000, 'off': away_rep,
           'pieces': {}, 'behind': {}}
    for k in names:
        d = np.linalg.norm(out[k + '__v'] - heart[k + '__v'], axis=1)
        rep['pieces'][k] = {'most_moved_mm': round(float(d.max()) * 1000, 2), 'points_moved': int((d > 1e-5).sum())}
    for name, pts in (('Oesophagus', samples(ov, of_, 0.001)), ('Thoracic aorta', np.concatenate([tube_samples(l, 0.001) for l in curves['Thoracic aorta']['lines']]))):
        pts = np.ascontiguousarray(pts[(pts[:, 1] > hv[:, 1].min() - 0.01) & (pts[:, 1] < hv[:, 1].max() + 0.01)])
        row = {}
        for label, src in (('before', heart), ('after', out)):
            near = []
            inside = 0
            for k in chambers:
                cv, cf = np.ascontiguousarray(src[k + '__v'], dtype=np.float64), np.ascontiguousarray(src[k + '__f'], dtype=np.int64)
                near.append(float(np.sqrt(igl.point_mesh_squared_distance(pts, cv, cf)[0].min())))
                inside += int((sdf.winding(cv, cf)(pts) > 0.5).sum())
            row[label] = {'nearest_mm': round(min(near) * 1000, 2), 'points_inside_a_wall': inside}
        rep['behind'][name] = row
    json.dump(rep, open(os.path.join(WORK, 'room_report.json'), 'w'), indent=1)
    print(json.dumps(rep, indent=1))
