"""Quadratus lumborum, drawn on the app's own bones.

The Z-Anatomy part lay behind the transverse processes of the lumbar vertebrae, 13 to 20 mm too far towards the midline, with
its top beside T12 and its lower end 70 mm below the iliac crest, between hip bone and sacrum. Here it keeps its textbook
place (VTT p. 65 and fig. 3.19; Gray; Y Ha Noi 2.3.2):

  below     the iliolumbar ligament, from beside the fifth transverse process to the iliac crest
  above     the lower border of the twelfth rib, its inner half
  inside    four small tendons to the tips of the transverse processes of L1 to L4
  outside   a free border, where transversus abdominis begins (the lumbar fascia's side seam)

It lies beside the tips of the transverse processes, not behind them: the middle layer of the lumbar fascia, which holds to
those tips, to the twelfth rib and to the lumbocostal ligament, passes behind it (Gray; Elsevier Complete Anatomy), psoas
major lies in front of its inner part, and the diaphragm's lateral arcuate ligament crosses its top.

The iliolumbar ligament has two bands in the model. The muscle is seated on the lower one, which comes from L5 ("superior to
it the quadratus lumborum", Gray); the upper one, from L4, passes in front of the muscle's lowest part (the base of the muscle
lies between a front and a hind part of the ligament: Surg Radiol Anat 2022, "Anatomy and morphology of iliolumbar ligament").

Every border is measured on the models (Loin): the tips of the transverse processes, the lower border of rib XII, the two
bands of the iliolumbar ligament, the hind edge of transversus abdominis. The muscle is a sheet between those four borders,
thickest (THICK) beside L3 and L4, thin where it is fastened; wherever a neighbour is nearer than CLEAR, it gives way. The
lighter models are the close-up one at fewer places. The left side is the right one mirrored.

In the living the muscle reaches some 2 cm further to the side at the crest. Here transversus abdominis begins 26 mm beside
the transverse processes (tools/trunk_muscles/belly_wall.py), and the muscle fills the room up to it.

    python3 tools/trunk_muscles/quadratus.py            the muscle into the three model files and the manifest
    python3 tools/trunk_muscles/quadratus.py --check    measures the stored muscle against its neighbours; exit 1 on a fault

Afterwards, in this order: tools/trunk_muscles/lumbar_part.py (the diaphragm's arches cross this muscle),
tools/tendons/apply.py thorax_muscles --only quadratus_lumborum (the line of its tendon is manual.QUADRATUS_BASE there), the
painted ends (tools/soft_landmarks/build.py thorax_muscles --only ...), tools/nerves (subcostal, iliohypogastric and
ilio-inguinal nerve run on its front) and the Plays (tools/motions)."""
import os, sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import chest_wall as CW  # noqa: E402
import intersections as IX  # noqa: E402

unit = CW.unit
PART = 'quadratus_lumborum'
THICK = 14.0          # mm, beside L3 and L4 (10 to 20 mm in the living; the room between psoas major and the erector spinae here)
RIM = 1.8             # mm, its thickness at a border
HOLD = 1.0            # mm, how far from the tip of a transverse process the muscle's edge holds it
SEAT = 0.4            # mm, how deep its lower border sits in the iliolumbar ligament
CLEAR = 0.6           # mm, the least room to a neighbour it is not fastened to
RECESS = 2.0          # mm, how far the inner border stands back between two transverse processes
GRID = {'full': (2.5, 12), 'medium': (7.0, 6), 'low': (16.0, 3)}       # mm between two rows, quads across each face
FINE = 0.85           # mm: the room to a neighbour is measured on a grid no wider than this
# how thick the muscle is along its length (share of the way from the crest to the rib, share of THICK): aponeurotic below,
# fullest beside L3 and L4, thin where it reaches the rib (Gray: "broader below than above")
ALONG = ((0.0, 0.24), (0.08, 0.6), (0.2, 0.92), (0.34, 1.0), (0.52, 0.88), (0.7, 0.62), (0.85, 0.4), (0.95, 0.26), (1.0, 0.2))
# what it must not run into, and what it is fastened to (there it may lie in the other), by the names of the right side
BESIDE = ('muscle.psoas_major_r', 'muscle.psoas_minor_r', 'muscle.transversus_abdominis_r', 'muscle.internal_oblique_r', 'muscle.iliocostalis_r', 'muscle.longissimus_r',
          'muscle.intertransversarii_r', 'muscle.multifidus_r', 'muscle.iliacus_r', 'lig.intertransverse_r', 'lig.lumbocostal_r', 'vertebra_l5', 'rib_11_r')
HOLDS = ('vertebra_l1', 'vertebra_l2', 'vertebra_l3', 'vertebra_l4', 'rib_12_r', 'hip_bone_r', 'lig.iliolumbar_r')


def smooth_step(x):
    x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)


class Loin:
    """what the muscle lies between, in mm, under the names of the right side; side 'l': the left side seen in a mirror"""
    PACKS = ('vertebral_column', 'thorax', 'pelvis', 'pelvis_ligaments', 'thorax_ligaments', 'vertebral_column_ligaments', 'thorax_muscles', 'back_muscles', 'lower_limb_muscles')

    def __init__(self, level='full', side='r'):
        self.side, self.raw, self.kept = side, {}, {}
        for name in self.PACKS:
            d = os.path.join(ROOT, 'models', name); self.raw.update(IX.parts_of(*IX.read_glb(os.path.join(d, next(f for f in sorted(os.listdir(d)) if f.endswith(f'_{level}.glb'))))))

    def mesh(self, pid):
        if pid not in self.kept:
            other = pid[:-1] + 'l'; own = other if self.side == 'l' and pid.endswith('_r') and other in self.raw else pid; d = self.raw[own]
            v = np.asarray(d['POSITION'], float) * 1000; f = np.asarray(d['indices']).reshape(-1, 3)
            if self.side == 'l' and (own != pid or not pid.endswith('_r')):          # (a left part, or one of the midline; the leg's muscles are stored once)
                v, f = v * [-1, 1, 1], f[:, ::-1]
            self.kept[pid] = trimesh.Trimesh(v, f, process=True)
        return self.kept[pid]

    def near(self, names):
        return [self.mesh(p) for p in names if p in self.raw]

    def tip(self, n):
        """the tip of the transverse process of lumbar vertebra n"""
        v = self.mesh(f'vertebra_l{n}').vertices; return v[np.argmin(v[:, 0])]

    def tips(self):
        """where the muscle holds the transverse processes of L4, L3, L2 and L1: the middle of each process's end, HOLD from its tip"""
        out = []
        for n in (4, 3, 2, 1):
            far = self.tip(n); cut = self.mesh(f'vertebra_l{n}').section(plane_origin=far + [HOLD, 0, 0], plane_normal=[1, 0, 0])
            p = np.concatenate([d for d in cut.discrete if np.linalg.norm(d - far, axis=1).min() < 3 * HOLD]); out.append((p.min(0) + p.max(0)) / 2)
        return np.array(out)

    def rib_border(self):
        """the lower border of rib XII on its front, one point per mm from the rib's neck to its tip, and how far along the rib
        (0 to 1) each lies"""
        m = self.mesh('rib_12_r'); P = CW.middle(m, CW.head_of(m)); s = CW.way_along(P); Q = CW.soft(CW.at(P, s, np.arange(0, s[-1], 1.0)), 4.0); t = unit(np.gradient(Q, axis=0)); out = []
        for q, w in zip(Q, t):
            low = unit(np.cross([0, 0, 1.0], w)); low = low if low[1] < 0 else -low; front = unit(np.array([0, 0, 1.0]) - w * w[2])      # down and towards the spine; forwards
            cut = m.section(plane_origin=q, plane_normal=w)
            if cut is None:
                out.append(q); continue
            p = np.asarray(cut.vertices); p = p[np.linalg.norm(p - q, axis=1) < 20]; out.append(p[np.argmax((p - q) @ unit(low + 0.45 * front))])
        return CW.soft(np.array(out), 3.0), np.arange(len(Q)) / (len(Q) - 1)

    def seam(self):
        """the hind edge of transversus abdominis between the iliac crest and the twelfth rib (the side seam of the lumbar
        fascia): its points from below upwards, one per 2 mm of height"""
        v = self.mesh('muscle.transversus_abdominis_r').vertices; v = v[v[:, 2] < -30]; out = []
        for y in np.arange(v[:, 1].min() + 1, 1100, 2.0):
            k = np.abs(v[:, 1] - y) < 2.5
            if k.sum() > 2 and v[k, 0].max() > -75:
                out.append(v[k][np.argmax(v[k, 0])])
        out = np.array(out); return np.c_[CW.soft(out[:, 0], 3.0), out[:, 1], CW.soft(out[:, 2], 3.0)]

    def bands(self):
        """the two bands of the iliolumbar ligament: the upper one, from the transverse process of L4, and the lower one, from L5"""
        two = sorted(self.mesh('lig.iliolumbar_r').split(only_watertight=False), key=lambda p: -len(p.vertices))[:2]; return sorted(two, key=lambda p: -p.vertices[:, 1].max())

    def ridge(self, band):
        """the highest line of a band, one point per mm from the spine outwards"""
        v = band.vertices; out = []
        for x in np.arange(v[:, 0].max() - 0.5, v[:, 0].min(), -1.0):
            cut = band.section(plane_origin=[x, 0, 0], plane_normal=[1, 0, 0])
            if cut is not None:
                q = np.asarray(cut.vertices); out.append(q[np.argmax(q[:, 1])])
        return CW.soft(np.array(out), 1.5)


# ---------------------------------------------------------------- the sheet between its four borders
def gives_way(P, things, way, room, far=6.0):
    """how far each point of P has to go along `way` to stand `room` clear of the things that reach it from the other side"""
    m = trimesh.util.concatenate(things); start = P + way * far; loc, ray, _ = m.ray.intersects_location(start, np.tile(-way, (len(P), 1)), multiple_hits=False)
    out = np.zeros(len(P)); out[ray] = (far + room - np.linalg.norm(loc - start[ray], axis=1)).clip(0); return out


def past(P, band, room, front):
    """the points P, moved to the front of a thin band (or behind it) wherever they come nearer to it than room"""
    v = band.vertices; n = np.linalg.svd(v - v.mean(0))[2][2]; n = n if (n[2] > 0) == front else -n; q, d, _ = trimesh.proximity.closest_point(band, P)
    return P + n * ((room - (P - q) @ n).clip(0) * smooth_step(2 - d / room))[:, None]


def curve(P, n):
    """n + 1 points evenly along the line of points P"""
    s = CW.way_along(P); return CW.at(P, s, np.linspace(0, s[-1], n + 1))


def borders(L):
    """the four borders of the muscle's middle sheet, each a line of points: below (from the spine outwards), above (the same
    way), inside and outside (from below upwards)"""
    T = L.tips(); R, u = L.rib_border(); seam = L.seam(); upper, lower = L.bands(); cord = L.mesh('lig.lumbocostal_r'); beside = RIM / 2 + CLEAR
    # above: the rib's lower border from where it passes over the tip of L1 to the middle of the rib. The lumbocostal ligament holds
    # the same border from the tip of L1 upwards: the muscle begins beside it and passes in front of it
    a = int(np.argmin(np.abs(R[:, 0] - T[3, 0]) + 1e3 * ((u < 0.15) | (u > 0.45)))); a += int(np.argmax(trimesh.proximity.closest_point(cord, R[a:])[1] > beside)); above = R[a:int(np.searchsorted(u, 0.5)) + 1]
    # below: seated on the lower band of the iliolumbar ligament, from beside the tip of the fifth transverse process to the iliac
    # crest, where transversus abdominis ends behind; in the crest it lies deeper
    ridge = L.ridge(lower); x = np.linspace(L.tip(5)[0] - HOLD, seam[0, 0] + 1.5, 30); on = np.stack([x, np.interp(-x, -ridge[:, 0], ridge[:, 1]), np.interp(-x, -ridge[:, 0], ridge[:, 2])], 1)
    q, _, t = trimesh.proximity.closest_point(lower, on); below = CW.soft(q - lower.face_normals[t] * SEAT, 2.0)
    # inside: from the ligament up past the four tips to the rib; between two tips the border stands back. It passes behind the
    # upper band of the iliolumbar ligament and in front of the lumbocostal ligament, and stands clear of what lies between the
    # transverse processes, except where it holds a tip
    stops = np.concatenate([below[:1], T, above[:1]]); way = unit(np.array([-0.83, 0, -0.55])); inside = [stops[:1]]
    for i, (p, q) in enumerate(zip(stops[:-1], stops[1:])):
        f = np.linspace(0, 1, max(2, int(np.linalg.norm(q - p))))[1:, None]; inside.append(p + (q - p) * f + way * RECESS * np.sin(np.pi * f) ** 2 * (0 < i < 4))
    inside = past(past(np.concatenate(inside), cord, beside, True), upper, beside, False)
    free = smooth_step(np.linalg.norm(inside[:, None] - stops[None], axis=2).min(1) / 3.0)
    inside = inside + way * (CW.soft(gives_way(inside, L.near(BESIDE), way, beside), 1.5) * free)[:, None]
    s = CW.way_along(inside); inside = inside + (stops[0] - inside[0]) * (1 - smooth_step(s / 4))[:, None] + (stops[-1] - inside[-1]) * (1 - smooth_step((s[-1] - s) / 4))[:, None]
    # outside: from the crest up beside the hind edge of transversus abdominis, then straight to the rib
    top = seam[seam[:, 1] < 1066]; top = top[top[:, 1] > below[-1, 1] + 12] + [1.8, 0, -0.5]; outside = np.concatenate([below[-1:], top, above[-1:]])
    return below, above, CW.soft(curve(inside, 120), 1.2), CW.soft(curve(outside, 120), 6.0)


def sheet(L, n, k):
    """the muscle's middle sheet: (n + 1) rows from below upwards, (k + 1) points in each from the spine outwards (a Coons patch)"""
    below, above, inside, outside = borders(L); A, B, C, D = curve(below, k), curve(above, k), curve(inside, n), curve(outside, n)
    s = np.linspace(0, 1, n + 1)[:, None, None]; t = np.linspace(0, 1, k + 1)[None, :, None]
    return (1 - t) * C[:, None] + t * D[:, None] + (1 - s) * (A[None] - (1 - t) * A[:1][None] - t * A[-1:][None]) + s * (B[None] - (1 - t) * B[:1][None] - t * B[-1:][None])


# ---------------------------------------------------------------- its two faces
def sampled(G, i, j):
    """the grid G at the rows i and the columns j (which may lie between its own)"""
    a = np.floor(i).astype(int).clip(0, G.shape[0] - 2); b = np.floor(j).astype(int).clip(0, G.shape[1] - 2); u = (i - a)[:, None, None]; v = (j - b)[None, :, None]; A, B = np.ix_(a, b); A1, B1 = np.ix_(a + 1, b + 1)
    return (1 - u) * (1 - v) * G[A, B] + u * (1 - v) * G[A1, B] + (1 - u) * v * G[A, B1] + u * v * G[A1, B1]


def finer(G, f):
    """the grid G with f - 1 points more between every two of its points"""
    n, k = G.shape[:2]; return sampled(G, np.linspace(0, n - 1, (n - 1) * f + 1), np.linspace(0, k - 1, (k - 1) * f + 1))


def reach(things, P, way, far, f):
    """how far along `way` from each point of the grid P the first surface of `things` lies (`far` where there is none): the least
    of what a grid f times as fine finds round the point"""
    Q = finer(P, f); W = unit(finer(way, f)); out = np.full(Q.shape[0] * Q.shape[1], far)
    loc, ray, _ = trimesh.util.concatenate(things).ray.intersects_location(Q.reshape(-1, 3), W.reshape(-1, 3), multiple_hits=False)
    if len(ray):
        out[ray] = np.minimum(np.linalg.norm(loc - Q.reshape(-1, 3)[ray], axis=1), far)
    out = np.pad(out.reshape(Q.shape[:2]), f - 1, constant_values=far); n, k = P.shape[:2]
    return np.min([out[i:i + (n - 1) * f + 1:f, j:j + (k - 1) * f + 1:f] for i in range(2 * f - 1) for j in range(2 * f - 1)], axis=0)


def even(h, floor, rounds=10):
    """h drawn in to no more than floor, without a step: what has to go is taken off a little way round about, too"""
    need = (h - floor).clip(0); off = need
    for _ in range(rounds):
        a = np.pad(off, 1, mode='edge'); off = np.maximum(need, 0.5 * off + 0.125 * (a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:]))
    return np.minimum(h - off, floor)


def faces(L):
    """the grids of its front and its hind face for the close-up model, rows from below upwards, columns from the spine outwards; and
    the rows in which it holds the four transverse processes"""
    step, k = GRID['full']; below, above, inside, outside = borders(L); n = int(round(max(CW.way_along(inside)[-1], CW.way_along(outside)[-1]) / step)); M = sheet(L, n, k)
    N = CW.grid_normals(M); N *= np.sign(N[..., 2:3])                                             # towards the belly
    s = np.linspace(0, 1, n + 1); t = np.linspace(0, 1, k + 1); along = np.interp(s, *np.array(ALONG).T) * THICK
    half = (RIM + (along[:, None] - RIM).clip(0) * (1 - (2 * t[None] - 1) ** 2) ** 0.6) / 2
    # room: to the neighbours all over, to what holds it away from its fastened borders
    fixed = np.zeros((n + 1, k + 1), bool); fixed[[0, -1]] = True; fixed[:, 0] = True; f = max(3, int(np.ceil(step / FINE))); out = []
    for sign in (1, -1):
        room = np.minimum(reach(L.near(BESIDE), M, sign * N, 40.0, f), np.where(fixed, 40.0, reach(L.near(HOLDS), M, sign * N, 40.0, f))) - CLEAR
        out.append(M + sign * N * even(half, np.maximum(room, 0.3))[..., None])
    return out[0], out[1], [int(np.argmin(np.linalg.norm(M[:, 0] - tip, axis=1))) for tip in L.tips()]


def lighter(G, level, keep):
    """a face of the close-up model for a lighter one: the same face at fewer places, so that it never reaches further out; the rows
    `keep` stay, each in place of the nearest of the even ones"""
    step, k = GRID[level]; n = int(round((G.shape[0] - 1) * GRID['full'][0] / step)); i = np.linspace(0, G.shape[0] - 1, n + 1)
    for row in keep:
        i[1 + np.argmin(np.abs(i[1:-1] - row))] = row
    return sampled(G, np.sort(i), np.linspace(0, G.shape[1] - 1, k + 1))


def body(shape, level):
    """points (mm), triangles and shape normals of the right muscle at a level of detail; shape: faces(...)"""
    front, hind, keep = shape; return CW.shell(front, hind) if level == 'full' else CW.shell(lighter(front, level, keep), lighter(hind, level, keep))


# ---------------------------------------------------------------- the stored muscle among its neighbours
DEEP = {'full': 0.3, 'medium': 0.6, 'low': 1.2}       # mm the muscle and a neighbour it is not fastened to may lie in one another
HELD = 3.0                                            # ... and one it is fastened to
LOOSE = {'full': 0.5, 'medium': 1.0, 'low': 1.5}      # mm it may end short of what it is fastened to


def spots(m):
    return np.concatenate([m.vertices, m.vertices[m.edges_unique].mean(1), m.triangles_center])


def depth(m, p, lies_in):
    """how deep in the mesh the deepest of the points lies (0: none is in it)"""
    p = p[((p > m.bounds[0]) & (p < m.bounds[1])).all(1)]; p = p[lies_in(m, p)] if len(p) else p
    return float(trimesh.proximity.closest_point(m, p)[1].max()) if len(p) else 0.0


def check():
    """the stored muscle of both sides against its neighbours as they are now, and the tendon's line against its lower border"""
    from lumbar_part import lies_in
    sys.path.insert(0, os.path.join(HERE, '..', 'tendons')); import manual
    bad = []
    for level in CW.LEVELS:
        for side in 'rl':
            L = Loin(level, side); m = L.mesh(f'muscle.{PART}_r'); p = spots(m); most, far = (0.0, ''), (0.0, '')
            for pid in BESIDE + HOLDS:
                if pid not in L.raw:
                    continue
                b = L.mesh(pid); deep = max(depth(b, p, lies_in), depth(m, spots(b), lies_in)); held = pid in HOLDS
                if deep > (HELD if held else DEEP[level]):
                    bad.append(f'{level} {side}: {deep:.1f} mm in {pid}')
                most = max(most, (deep, pid)) if not held else most
                if held:
                    gap = 0.0 if deep else float(trimesh.proximity.closest_point(b, m.vertices)[1].min()); far = max(far, (gap, pid))
                    if gap > LOOSE[level]:
                        bad.append(f'{level} {side}: ends {gap:.1f} mm short of {pid}')
            print(f'{level} {side}: deepest in a neighbour %.2f mm %s; furthest from what holds it %.2f mm %s' % (most[0], most[1] if most[0] else '', far[0], far[1] if far[0] else ''))
    line = borders(Loin())[0] / 1000; off = float((manual.QUADRATUS_APONEUROSIS - manual.quadratus_distance(line)).max())
    if off > 1.0:
        bad.append(f"the tendon's line (tools/tendons/manual.py QUADRATUS_BASE) lies {off:.1f} mm off the muscle's lower border")
    print('QUADRATUS LUMBORUM BETWEEN ITS NEIGHBOURS:', 'PASS' if not bad else 'FAIL (' + '; '.join(bad) + ')'); sys.exit(1 if bad else 0)


def main():
    if '--check' in sys.argv:
        check()
    shape = faces(Loin()); CW.write(lambda name, level: [body(shape, level)], [PART], lambda name: 'drawn on the app\'s bones (tools/trunk_muscles/quadratus.py)')


if __name__ == '__main__':
    main()
