"""The heart's own vessels: the coronary arteries and the cardiac veins, as tubes on the fitted heart, and the room the heart
makes for them.

Parts, after the Võ Trường Toản lecture, 7.2.1.5 (book pages 163 to 166): the right and the left coronary artery, each
with its branches; the great cardiac vein, the coronary sinus, the anterior, the middle and the small cardiac vein, the
posterior vein of the left ventricle, the oblique vein of the left atrium. (The smallest cardiac veins run inside the
wall: they are only openings on its inner side.)

Courses: Z-Anatomy's curves, moved with the heart they lie on (room.py). What had to be decided, piece by piece:
- The coronary sinus is the vein's last SINUS before the right atrium (both books: it is the widened end of the great
  cardiac vein, about 2.5 cm long on the outside); Z-Anatomy draws 74 mm of the vein under that name. The rest belongs to
  the great cardiac vein, and so does the left marginal vein, which joins it (Y Hà Nội 20: the two make up the great
  cardiac vein; Z-Anatomy calls it another inferior vein of the left ventricle).
- An object Z-Anatomy leaves unnamed ('????????') holds the small cardiac vein (from the right border, with the right
  marginal artery, back and down in the coronary sulcus to the coronary sinus) and the veins in front of the right
  ventricle, tied together by a vein in the front of the sulcus. The books let the front ones open into the right
  atrium by themselves: each is led on over the right coronary artery to the atrium's wall, the tie is left out.
- Branches Z-Anatomy lacks and BodyParts3D has (the same body; middle lines of its tubes, limbs): the posterior interventricular
  branch with its twigs and septal branches, tied to the right coronary artery at the crux (FMA3840, FMA71669); of the
  anterior interventricular branch the first lateral ("diagonal") branch over the left ventricle and the twigs to the conus
  arteriosus and near the apex (FMA3862).
- Z-Anatomy's circumflex line runs on over the left ventricle's border: from where it leaves the coronary sulcus it is the
  left marginal branch. Two veins have a named first stretch, cut off in their lines only (one tube each): the anterior
  interventricular vein (the great cardiac vein up to its highest point, where it turns into the coronary sulcus) and the right
  marginal vein (the small cardiac vein as far as it runs with the right marginal branch).
- Built here, because no source has them: a branch to the right atrium (the sinuatrial nodal branch, from the first
  stretch of the right coronary artery up behind the auricle to the node at the root of the superior vena cava) and the
  oblique vein of the left atrium (down the back of the atrium, past the left pulmonary veins, to the coronary sinus).
- Widths: Z-Anatomy's for the arteries (the right one 4.0 mm at its start and 3.1 further on, the left trunk 4.0, the
  anterior interventricular branch 3.6 to 1.9, the circumflex 3.6 to 2.3: they agree with what is measured, PMC8322926
  and PMC5560873) and the measured ones along the great cardiac vein and the sinus (VEIN_WIDTH).

Placing (settle): all lines are laid on the heart together, each drawn back to its own course as far as it can.
- A tube lies in the wall with at most SUNK of its radius (SUNK_MOST at the most), but for the septal branches, which run
  inside the septum. A branch starts in its stem, on the side it leaves by. No bend is sharper than about 30 degrees in 2 mm.
- The veins keep clear of the arteries and of each other: beside them where they run together, over them where they cross.
- Under the left auricle there is no room for them between it and the ventricles: they are pushed out of the filled left
  atrium as far as the ventricles let them (so the left coronary artery passes round the auricle and not through it), and
  the auricle's underside gets a groove (Room.groove, cut by tidy.py).
- Where a vessel would come nearer than SAC_GAP to the pericardium, the heart's wall gives way with the vessels on it
  (Room.warp: every piece of the heart moves with it, the valves too).
- The coronary sinus and the two veins that join it inside the wall of the right atrium end in the middle of that wall.

Run: /tmp/bvenv/bin/python -I tools/organs/heart_vessels.py [WORK]     (after pericardium.py, before build_raw.py)
Out: WORK/heart_room.npz (what the heart gives way: Room), and for the vessel layer (tools/vessels, the same form)
/tmp/heart_vessels_build/raw.npz (<part>__v, <part>__f: closed tubes that overlap), raw_report.json (per part: its pieces, in
vertex order), lines.json (part -> piece -> [polyline [x, y, z, radius]])"""
import sys, os, json
import numpy as np
from scipy import ndimage, sparse
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import csgraph
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sdf  # noqa: E402
from meshops import cut, decimate, tube_mesh  # noqa: E402
from room import Fit, Shift, away, tube_samples  # noqa: E402
from sources import WORK as WORK_DEFAULT, load_bp  # noqa: E402

OUT = '/tmp/heart_vessels_build'
MM = 0.001
CHAMBERS = ('right_atrium', 'left_atrium', 'right_ventricle', 'left_ventricle')
OPENING = 0.0128          # along the line of the great cardiac vein and the sinus: the middle of the right atrium's wall, its opening there
SINUS = OPENING + 0.027   # up to here the vein is the coronary sinus (about 2.5 cm of it on the outside)
MIDDLE_JOINS, SMALL_JOINS = OPENING + 0.007, OPENING + 0.003      # where they reach the sinus (measured: the middle one 7 mm from the opening)
STEP = 0.0005             # points along a line
MIN_W = 0.0007            # the thinnest twig drawn (its width)
GAP = 0.00015             # two vessels keep this far apart
SUNK, SUNK_MOST = 0.65, 0.0010    # a tube lies in the heart's wall with this share of its radius, but no deeper than that
SAC_GAP = 0.00025         # ... and stays this far under the pericardium
SKIN = 0.0007             # this much of the left auricle's wall stays over the vessels under it
SLIDE = 0.004             # a branch may leave its stem this far from where the source has it
# widths (mm) along the coronary sinus and the great cardiac vein, by the length (mm) from the opening. Measured: the sinus
# 8.1 at its end, 8.5 where the middle cardiac vein joins, 6.7 at its beginning (90 hearts, Int J Anat Radiol Surg 2023); the great
# cardiac vein 6.0 near its end (40 hearts, PMC4800504), 2.8 in front, where it leaves the coronary sulcus (52 hearts, PMC8948444)
VEIN_WIDTH = [(0, 8.2), (7, 8.4), (27, 6.7), (32, 6.0), (48, 5.2), (72, 4.0), (93, 2.9), (105, 2.6)]
RANK = {'artery.right_coronary': 0, 'artery.left_coronary': 0, 'vein.great_cardiac': 1, 'vein.middle_cardiac': 2, 'vein.small_cardiac': 2,
        'vein.posterior_of_left_ventricle': 3, 'vein.anterior_cardiac': 3, 'vein.oblique_of_left_atrium': 3}     # (the lower gives no way)
AURICLE = np.array([0.026, 1.302, 0.002])                                     # left of, above and in front of this lies the left auricle
# what is built here (mm): the branch to the sinuatrial node and the oblique vein, over the atria's outer faces; the last stretch of the
# middle and the small cardiac vein, from their sulcus back to the sinus (their own ends lie inside the atrium)
NODAL = [(4, 1332, 44), (-4, 1336, 32), (-17, 1337, 31), (-28, 1333, 24)]
OBLIQUE = [(24, 1267.5, -9), (31, 1278, -20), (38, 1286, -20), (43, 1290, -14), (41, 1303, -6)]
MIDDLE_LEAD, SMALL_LEAD = [(8.5, 1257.5, 11), (6.6, 1255.2, 16)], [(4.5, 1257.5, 10.5), (2.6, 1254.3, 14.5), (2.2, 1253.7, 19)]


# ------------------------------------------------------------------ lines: arrays [[x, y, z, width], ...]
def arc(a):
    return np.r_[0, np.cumsum(np.linalg.norm(np.diff(a[:, :3], axis=0), axis=1))]


def even(a, step=STEP, soft=1.5):
    """the line with points `step` apart, its bends rounded a little (over `soft` mm)"""
    a = np.asarray(a, dtype=np.float64); s = arc(a); keep = np.r_[True, np.diff(s) > 1e-7]; a, s = a[keep], s[keep]
    t = np.linspace(0, s[-1], max(int(round(s[-1] / step)) + 1, 4))
    b = np.stack([np.interp(t, s, a[:, k]) for k in range(a.shape[1])], 1)
    c = gaussian_filter1d(b, soft * MM / step, axis=0, mode='nearest'); c[0], c[-1] = b[0], b[-1]
    return c


def part_of(a, start=0.0, end=None):
    """the stretch of a line between two lengths along it"""
    s = arc(a); end = s[-1] if end is None else end
    t = np.r_[start, s[(s > start) & (s < end)], end]
    return np.stack([np.interp(t, s, a[:, k]) for k in range(a.shape[1])], 1)


def nearest(a, p):
    """(the length along the line at its point nearest to p, how far off it is)"""
    d = np.linalg.norm(a[:, :3] - np.asarray(p)[:3], axis=1); k = int(d.argmin())
    return float(arc(a)[k]), float(d[k])


def joined(*lines):
    return np.concatenate([np.asarray(l, dtype=np.float64) for l in lines])


def through(points, width, step=0.001):
    """a smooth line through the points (metres); width: (at its start, at its end)"""
    P = np.asarray(points, dtype=np.float64); P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]]); out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1:i + 3]; n = max(2, int(np.linalg.norm(p2 - p1) / step))
        t = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t ** 2 + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    a = np.vstack(out + [P[-2][None]]); s = arc(a) / arc(a)[-1]
    return np.c_[a, width[0] + (width[1] - width[0]) * s]


# ------------------------------------------------------------------ the heart the vessels lie on
class Field:
    """a surface's distance on a grid (below 0 inside, right up to FAR on both sides), to be asked at any point: (distance, the
    direction away from the surface)"""
    FAR = 0.010

    def __init__(self, v, f, lo, hi, h=0.0008):
        self.grid = sdf.Grid(lo, hi, h)
        d, _ = sdf.solid_field(self.grid, v, f, far=self.FAR, r=int(self.FAR / h))
        self.d = ndimage.gaussian_filter(np.clip(d, -self.FAR, self.FAR), 0.5); self.g = np.stack(np.gradient(self.d, h))

    def dist(self, P):
        return ndimage.map_coordinates(self.d, ((np.asarray(P, dtype=np.float64) - self.grid.lo) / self.grid.h).T, order=1, mode='nearest').astype(np.float64)

    def __call__(self, P):
        c = ((np.asarray(P, dtype=np.float64) - self.grid.lo) / self.grid.h).T
        n = np.stack([ndimage.map_coordinates(g, c, order=1, mode='nearest') for g in self.g], 1)
        return self.dist(P), n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]


class Body(Field):
    """the same for a hollow chamber taken as filled: below 0 in its wall and in its cavity, so the way out never leads into the cavity.
    A place is in the cavity where the chamber's wall is met in most directions from it (MOST)"""
    MOST, ACROSS = 0.72, 0.0016

    def __init__(self, v, f, wall):
        import trimesh
        self.grid = wall.grid; h = self.grid.h; k = int(round(self.ACROSS / h)); inside = wall.d < 0
        rough = np.zeros(self.grid.n, dtype=bool); rough[::k, ::k, ::k] = True
        rough &= ~inside & self.grid.box(v.min(0), v.max(0)); flat = np.flatnonzero(rough.ravel()); P = self.grid.points(flat)
        n = 64; z = 1 - (2 * np.arange(n) + 1) / n; a = np.pi * (1 + 5 ** 0.5) * np.arange(n)
        W = np.stack([np.sqrt(1 - z ** 2) * np.cos(a), np.sqrt(1 - z ** 2) * np.sin(a), z], 1)
        met = trimesh.Trimesh(v, f, process=False).ray.intersects_any(np.repeat(P, n, 0), np.tile(W, (len(P), 1))).reshape(-1, n).mean(1)
        cavity = np.zeros(self.grid.n, dtype=bool); cavity.reshape(-1)[flat[met > self.MOST]] = True
        cavity = ndimage.maximum_filter(cavity, size=k + 1) & ~inside
        full = ndimage.binary_closing(inside | cavity, iterations=1) | inside
        d = np.where(full, -np.maximum(ndimage.distance_transform_edt(full) - 0.5, 0) * h, np.where(inside, 0, wall.d))
        self.d = ndimage.gaussian_filter(np.clip(d, -self.FAR * 2, self.FAR), 0.8).astype(np.float32); self.g = np.stack(np.gradient(self.d, h))


class Heart:
    """the four chambers' walls (heart_fit.npz: the fitted heart, before it makes room for its vessels) and the pericardium"""

    def __init__(self, work):
        d = np.load(os.path.join(work, 'heart_fit.npz'))
        self.shape = {k: decimate(d[k + '__v'].astype(np.float64), d[k + '__f'].astype(np.int64), 40000) for k in CHAMBERS}
        allv = np.concatenate([v for v, _ in self.shape.values()]); lo, hi = allv.min(0) - 0.012, allv.max(0) + 0.012
        self.wall = {k: Field(*self.shape[k], lo, hi) for k in CHAMBERS}
        self.auricle = Body(*self.shape['left_atrium'], self.wall['left_atrium'])
        d = np.load(os.path.join(work, 'pericardium.npz'))
        self.sac = sdf.signed_closest(d['pericardium__v'].astype(np.float64), d['pericardium__f'].astype(np.int64))

    def under(self, P):
        """0 for what lies under the left auricle, which gives way to the vessels there (groove), 1 elsewhere, evenly in between"""
        return 1 - np.clip(((P - AURICLE) / 0.004).min(1), 0, 1)

    def heed(self, line, k):
        """how much a line heeds the wall of chamber k along its way: not that of the left atrium under its auricle, nor that of the right
        one where it opens into it"""
        return self.under(line.p) if k == 'left_atrium' else line.opens if k == 'right_atrium' else 1.0

    def dist(self, line):
        """at a line's points: the distance from the nearest wall, below 0 inside it"""
        return np.min([self.wall[k].dist(line.p) + (1 - self.heed(line, k)) * 0.010 for k in CHAMBERS], axis=0)

    def out(self, line):
        """... and the direction out of the heart: away from all walls near, each the more the nearer it is"""
        n = np.zeros((len(line.p), 3))
        for k in CHAMBERS:
            d, g = self.wall[k](line.p); n += g * (np.exp(-np.maximum(d, 0) / 0.002) * self.heed(line, k))[:, None]
        n = gaussian_filter1d(n, 0.003 / STEP, axis=0, mode='nearest')
        return n / np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]


# ------------------------------------------------------------------ the courses
class Line:
    """one vessel's middle line: its own course plus a smooth move. tie: (the line it begins on, the length along that one); held: its
    beginning stays where it is; opens: over this length from its beginning it passes the wall of the right atrium"""

    def __init__(self, a, tie=None, rank=0, inside=False, held=False, opens=0.0):
        self.a, self.r, self.s = a, a[:, 3] / 2, arc(a); self.opens = np.clip((self.s - opens) / 0.004, 0, 1) if opens else np.ones(len(a))
        self.u = np.zeros((len(a), 3)); self.tie, self.rank, self.inside, self.held = tie, rank, inside, held; self.first = tie[1] if tie else 0.0
        self.sunk = np.minimum(SUNK * self.r, SUNK_MOST); self.join = 0.0          # join: how much of it lies in what it leaves
        d = self.s[:, None] - self.s[None]                                          # (how far a move carries the line with it)
        self.wide = {w: np.exp(-(d / np.maximum(least, x * self.r)) ** 2 / 2) for w, least, x in (('wall', 0.0025, 1.6), ('other', 0.004, 2.5))}

    @property
    def p(self):
        return self.a[:, :3] + self.u

    def point(self, s):
        return np.array([np.interp(s, self.s, self.p[:, k]) for k in range(3)])

    def move(self, need, way, width):
        """moves the line by `need` along `way` where it lacks room, the neighbouring stretches (over `width`) with it"""
        if need.max() <= 0:
            return
        K = self.wide[width]; size = (K * need[None]).max(1); d = K @ (way * need[:, None])
        self.u += size[:, None] * d / np.maximum(np.linalg.norm(d, axis=1), 1e-12)[:, None]

    def root(self, lines):
        """where a branch begins: in the vessel it leaves, but not on that one's middle line: towards the side it leaves by, as
        far as its first ring stays inside"""
        o = lines[self.tie[0]]; s = self.tie[1]; at, r = o.point(s), float(np.interp(s, o.s, o.r))
        t = o.point(s + 0.001) - o.point(s - 0.001); t /= max(np.linalg.norm(t), 1e-12)
        w = self.point(min(1.5 * r + 0.003, self.s[-1])) - at; w -= (w @ t) * t
        return at + w / max(np.linalg.norm(w), 1e-12) * min(0.6 * r, 0.8 * np.sqrt(max(r ** 2 - self.r[0] ** 2, 0)))

    def slide(self, need, way, lines):
        """a branch that is in another vessel's way right where it begins (its first 6 mm) begins further up or down its stem, by at most SLIDE"""
        i = int(need[:int(0.006 / STEP)].argmax())
        if self.tie and need[i] > 0.00002:
            q, s = self.tie; o = lines[q]; t = o.point(s + 0.001) - o.point(s - 0.001); t /= max(np.linalg.norm(t), 1e-12)
            self.tie = (q, float(np.clip(s + need[i] * (way[i] @ t), max(self.first - SLIDE, 0.0), min(self.first + SLIDE, o.s[-1]))))

    def round_off(self, most=26, over=18):
        """opens a bend that turns more than `most` degrees over 2 mm (`over`: how much more it takes to open it at the full rate)"""
        p = self.p; t = np.gradient(p, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-12)[:, None]; b = np.zeros(len(p))
        b[2:-2] = np.degrees(np.arccos(np.clip((t[4:] * t[:-4]).sum(1), -1, 1))) if len(p) > 4 else 0
        w = np.clip((b - most) / over, 0, 1)
        if w.max() > 0:
            w = gaussian_filter1d(ndimage.maximum_filter1d(w, 9), 3, mode='nearest') * np.clip(np.minimum(self.s, self.s[-1] - self.s) / 0.002, 0, 1)
            self.u += (0.5 * w)[:, None] * (gaussian_filter1d(p, 0.0015 / STEP, axis=0, mode='nearest') - p)

    def fix(self, lines):
        """puts the line's beginning back where it belongs, the shift fading out along it"""
        if self.tie:
            shift = self.root(lines) - self.p[0]
        elif self.held:
            shift = self.a[0, :3] - self.p[0]
        else:
            return
        t = np.clip(self.s / max(0.006, 5 * np.linalg.norm(shift)), 0, 1)
        self.u += shift * (0.5 + 0.5 * np.cos(np.pi * t))[:, None]

    def free(self, other, lines):
        """how much each point heeds another line: not where the two join"""
        t = self.tie
        if t and lines[t[0]] is other:
            r = np.interp(t[1], other.s, other.r)
            return np.clip((self.s - r - self.r[0] - 0.0015) / 0.004, 0, 1)
        if t and other.tie and t[0] == other.tie[0] and abs(t[1] - other.tie[1]) < 0.006:
            return np.clip((self.s - 0.005) / 0.004, 0, 1)
        return np.ones(len(self.s))


def settle(lines, heart, log, rounds=140):
    """lays all lines on the heart at once. In every round each line is drawn back a little towards its own course, then moved off
    the vessels that go before it (aside where it runs along them, out over them where it crosses), then out of the wall, and its
    beginning put back on the vessel it leaves. The last rounds go without the drawing back"""
    before = {}
    for k, l in lines.items():
        t = cKDTree(l.a[:, :3])
        before[k] = [q for q, o in lines.items() if q != k and not o.inside and not l.inside and (o.rank, -o.r.max()) < (l.rank, -l.r.max())
                     and t.query(o.a[:, :3], distance_upper_bound=0.012)[0].min() < 0.012]
    order = sorted(lines, key=lambda k: (lines[k].rank, -lines[k].r.max())); tree = {}                    # (the others' points, as they lie now)
    for i in range(rounds):
        worst = {'wall': (0, ''), 'others': (0, '')}
        for k in order:
            l = lines[k]
            if i < 0.7 * rounds:
                l.u *= 0.95
            l.fix(lines)
            if l.inside:
                continue
            l.round_off()
            p = l.p; up = heart.out(l); t = np.gradient(p, axis=0); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-12)[:, None]
            need, way = np.zeros(len(p)), np.zeros((len(p), 3))
            for q in before[k]:
                o = lines[q]; d, j = tree[q].query(p)
                n = np.maximum((l.r + o.r[j]) + GAP - d, 0) * l.free(o, lines)
                if n.max() <= 0:
                    continue
                w = p - o.p[j]; w -= (w * t).sum(1)[:, None] * t; into = np.minimum((w * up).sum(1), 0)[:, None]
                w = w - into * up + (0.35 * np.linalg.norm(w, axis=1)[:, None] + 1e-6) * up
                m = n > need; need[m] = n[m]; way[m] = (w / np.linalg.norm(w, axis=1)[:, None])[m]
            if need.max() > worst['others'][0]:
                worst['others'] = (need.max(), k)
            l.slide(need, way, lines); l.move(0.7 * need, way, 'other')
            ramp = np.clip((l.s - l.join) / 0.004, 0, 1) if l.tie or l.held else 1
            give = 1 - heart.under(l.p)                                             # (under the left auricle: out of it as far as the ventricles let it)
            if give.max() > 0:
                d, n = heart.auricle(l.p); l.move(np.maximum(l.r + GAP - d, 0) * give * ramp * 0.35 * np.clip((0.9 * rounds - i) / 10, 0, 1), n, 'wall')
            need = np.maximum(l.r - l.sunk - heart.dist(l), 0) * ramp
            if need.max() > worst['wall'][0]:
                worst['wall'] = (need.max(), k)
            l.move(0.7 * need, up, 'wall'); tree[k] = cKDTree(l.p)
        if i % 20 == 19:
            log('  round', i + 1, {w: (round(float(x) * 1000, 2), n) for w, (x, n) in worst.items()})
    for l in lines.values():
        l.u = gaussian_filter1d(l.u, 0.001 / STEP, axis=0, mode='nearest'); l.fix(lines)


def walk(heart, chamber, stops, width):
    """the shortest way over a chamber's outer face through the stops (mm), as a smooth line resting on it; width (mm): at its
    start, at its end"""
    v, f = heart.shape[chamber]
    outer = heart.sac(v)[0] > -0.011                                             # (the cavity's lining lies deeper, away from the pericardium)
    n = np.zeros_like(v); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3):
        np.add.at(n, f[:, k], fn)
    outer &= (n * heart.sac(v)[1]).sum(1) > 0                                    # (and faces away from it)
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0); e = e[outer[e].all(1)]
    d = np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1); G = sparse.coo_matrix((d, (e[:, 0], e[:, 1])), shape=(len(v), len(v))).tocsr()
    use = np.flatnonzero(csgraph.connected_components(G, directed=False)[1] == np.bincount(csgraph.connected_components(G, directed=False)[1][outer]).argmax())
    at = [int(use[np.linalg.norm(v[use] - np.asarray(p) * MM, axis=1).argmin()]) for p in stops]; way = []
    for a, b in zip(at[:-1], at[1:]):
        _, back = csgraph.dijkstra(G, directed=False, indices=a, return_predecessors=True); k, leg = b, [b]
        while k != a:
            k = int(back[k]); leg.append(k)
        way += leg[::-1][1 if way else 0:]
    p = v[way]; s = arc(p); t = np.linspace(0, s[-1], int(s[-1] / STEP) + 1); p = np.stack([np.interp(t, s, p[:, k]) for k in range(3)], 1)
    w = np.linspace(width[0], width[1], len(p)) * MM
    for _ in range(30):                                                          # (evened out, and back onto the wall, by turns)
        q = gaussian_filter1d(p, 0.004 / STEP, axis=0, mode='nearest'); q[0], q[-1] = p[0], p[-1]
        d, m = heart.wall[chamber](q); p = q + m * ((1 - SUNK) * w / 2 - d)[:, None]
    return even(np.c_[p, w])


def limbs(v, f, start, step=0.0012, least=0.009):
    """the middle lines [[x, y, z, width], ...] of a branching tube, grown over its skin from the end nearest to `start`: the longest way
    first, then every further limb of at least `least`, from the line it leaves"""
    e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), 1), axis=0)
    G = sparse.coo_matrix((np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1), (e[:, 0], e[:, 1])), shape=(len(v), len(v))).tocsr()
    d = np.linalg.norm(v - start, axis=1); g = csgraph.dijkstra(G, directed=False, indices=np.flatnonzero(d < d.min() + 0.0008), min_only=True)
    k = np.where(np.isfinite(g), np.floor(np.where(np.isfinite(g), g, 0) / step), -1).astype(int); same = k[e[:, 0]] == k[e[:, 1]]
    n, c = csgraph.connected_components(sparse.coo_matrix((np.ones(same.sum()), (e[same, 0], e[same, 1])), shape=(len(v), len(v))), directed=False)
    size = np.bincount(c, minlength=n); mid = np.stack([np.bincount(c, v[:, i], n) for i in range(3)], 1) / size[:, None]        # (one node per ring of the skin)
    level = np.zeros(n, int); level[c] = k; votes = [{} for _ in range(n)]; up = np.full(n, -1)
    for a, b in c[e[~same]]:
        a, b = (a, b) if level[a] < level[b] else (b, a); votes[b][a] = votes[b].get(a, 0) + 1
    for y in range(n):
        if votes[y]:
            up[y] = max(votes[y], key=lambda x: (level[x], votes[y][x]))
    far, next_, kids = np.zeros(n), np.full(n, -1), [[] for _ in range(n)]
    for y in np.argsort(-level):
        if up[y] >= 0:
            t = far[y] + np.linalg.norm(mid[y] - mid[up[y]]); kids[up[y]].append((t, y))
            if t > far[up[y]]:
                far[up[y]], next_[up[y]] = t, y
    ahead = mid[np.where(next_ >= 0, next_, np.arange(n))] - mid[np.where(up >= 0, up, np.arange(n))]
    ahead /= np.maximum(np.linalg.norm(ahead, axis=1), 1e-12)[:, None]; w = v - mid[c]; w -= (w * ahead[c]).sum(1)[:, None] * ahead[c]
    width = 2 * np.bincount(c, np.linalg.norm(w, axis=1), n) / size
    out, todo = [], [(far[y], y, []) for y in np.flatnonzero((up < 0) & (level == 0))]
    while todo:
        todo.sort(key=lambda r: -r[0]); t, y, way = todo.pop(0)
        while y >= 0:
            way = way + [y]; todo += [(s, z, [y]) for s, z in kids[y] if z != next_[y] and s > least]; y = next_[y]
        if t > least:
            out.append(np.c_[mid[way], width[way]])
    return out


def courses(work, heart, log):
    """all lines, {(part, piece): Line}, and where the combined ones are cut: {(part, piece): [(part, piece, from, to), ...]}. A piece "x#n" is
    a twig of the branch x"""
    fit = Fit(os.path.join(work, 'room.npz'))
    raw = json.load(open(os.path.join(work, 'src', '_curves.json')))
    find = lambda k: next(n for n in raw if n == k or n.startswith(k + ' ('))                     # noqa: E731
    src = lambda k, i: even(fit.warp_line(raw[k if k in raw else find(k)]['lines'][i]))           # noqa: E731
    count = lambda k: len(raw[k]['lines'])                                                       # noqa: E731
    RCA, LCA, AIV, CX, SEP = ('Right coronary artery', 'Left coronary artery', 'Anterior interventricular artery', 'Circumflex artery of heart',
                              next(n for n in raw if n.startswith('Septal branches of anterior')))
    INF = next(n for n in raw if n.startswith('Right inferolateral branch')); POST = next(n for n in raw if n.startswith('Inferior vein of left ventricle ('))
    LMV, GCV, MCV, CS, UNNAMED = 'Inferior vein of left ventricle', 'Great cardiac vein', 'Middle cardiac vein', 'Coronary sinus', '????????'
    L, cut = {}, {}

    def add(part, piece, a, tie=None, **kw):
        a = a.copy(); a[:, 3] = np.maximum(a[:, 3], MIN_W)
        if tie:                                                                    # (a branch is never as wide as what it leaves)
            o = L[tie[0]]; most = 1.8 * float(np.interp(tie[1], o.s, o.r)); t = np.clip(arc(a) / 0.004, 0, 1)
            a[:, 3] = np.minimum(a[:, 3], most + (a[:, 3] - most) * t)
        L[(part, piece)] = Line(a, tie, RANK[part], **kw)
        if tie:
            L[(part, piece)].join = float(np.interp(tie[1], L[tie[0]].s, L[tie[0]].r))

    def new(rows, stems, apart):
        """of these lines the vessels that are not there yet: a line that keeps nearer than `apart` to one of the stems (its further part, on
        average) is that one again, drawn a little differently"""
        have = np.concatenate([L[k].a[:, :3] for k in stems]); kept = []
        for a in rows:
            q = a[int(0.4 * len(a)):, :3]; own = np.concatenate([have[:1] + 1] + [b[:, :3] for b in kept])
            if cKDTree(have).query(q)[0].mean() > apart and cKDTree(own).query(q)[0].mean() > 0.0025:
                kept.append(a)
        return kept

    def branches(part, rows, stems, most=0.004, **kw):
        """the source's branches, the long ones first: each is tied to the line its beginning (or its end) lies nearest to"""
        for piece, a in sorted(rows, key=lambda r: -arc(r[1])[-1]):
            for turn, e in ((0, a[0]), (1, a[-1])):
                near = {k: nearest(L[k].a, e) for k in stems}
                best = min((d, turn, k) for k, (at, d) in near.items() if at > 0.001 or L[k].tie is None)     # (what begins at the same place is no stem)
                if best[0] < most:
                    break
            else:
                log('NOT JOINED', part, piece, 'nearest', best[2][1], round(best[0] * 1000, 1), 'mm'); continue
            if best[0] > 0.0015 or turn:
                log('joined', part, piece, 'to', best[2][1], 'over', round(best[0] * 1000, 1), 'mm', 'by its end' if turn else '')
            a = a[::-1] if best[1] else a
            add(part, piece, a, (best[2], nearest(L[best[2]].a, a[0])[0]), **kw); stems.append((part, piece))

    # ---- the right coronary artery
    part = 'artery.right_coronary'; rca = src(RCA, 0); add(part, 'trunk', rca, held=True); top = (part, 'trunk')
    second = lambda fma, start: [even(fit.warp_line(a.tolist())) for a in limbs(*[np.asarray(x) for x in load_bp(fma)[:2]], np.array(start) * MM)]       # noqa: E731
    piv, *twigs = second('FMA3840nsn', (0, 1253.5, 24.5)); s, off = nearest(rca, piv[0])
    log('posterior interventricular branch', round(arc(piv)[-1] * 1000, 1), 'mm, leaves the artery', round(s * 1000, 1), 'mm from its start,', round(off * 1000, 1), 'mm away')
    root = part_of(rca, max(s - 0.001, 0), s)[-1]
    piv[:, 3] = np.interp(arc(piv), [0, arc(piv)[-1]], [0.0020, 0.0009]); root[3] = 0.0020        # (BodyParts3D: about 2 mm at its start, 1 mm at its end)
    behind = (part, 'posterior_interventricular'); add(*behind, even(joined(root[None], piv)), (top, s))
    add(part, 'sinuatrial_nodal', walk(heart, 'right_atrium', NODAL, (1.3, 0.8)), (top, 0.0125))
    rows = [('marginal', src(RCA, 1)), ('marginal#2', src(RCA, 2)), ('marginal#3', src(RCA, 3))]
    rows += [(f'right_ventricular#{i}', src(RCA, i)) for i in range(4, count(RCA))] + [(f'left_ventricular#{i}', src(INF, i)) for i in range(count(INF))]
    branches(part, rows, [top])
    branches(part, [(f'posterior_interventricular#{i}', a) for i, a in enumerate(new(twigs, [behind], 0.0025))], [behind])
    branches(part, [(f'septal#{i}', a) for i, start in enumerate(((14, 1246, 29.4), (24.4, 1241.8, 34.5))) for a in second('FMA71669', start)[:1]], [behind], inside=True)

    # ---- the left coronary artery: its trunk and the anterior interventricular branch as one line
    part = 'artery.left_coronary'; trunk = src(LCA, 0); fork = arc(trunk)[-1]; top = (part, 'trunk')
    add(part, 'trunk', even(joined(trunk, src(AIV, 0))), held=True); cut[top] = [(*top, 0, fork), (part, 'anterior_interventricular', fork, None)]
    cx = src(CX, 0); round_ = (part, 'circumflex'); add(*round_, cx, (top, fork))
    leaves = arc(cx)[np.flatnonzero(cKDTree(src(GCV, 0)[:, :3]).query(cx[:, :3])[0] < 0.008).max()]            # (there it leaves the sulcus and the vein in it)
    log('the circumflex branch leaves the coronary sulcus', round(leaves * 1000, 1), 'mm from its start: the left marginal branch from there on')
    cut[round_] = [(*round_, 0, leaves), (part, 'left_marginal', leaves, None)]

    def side(a):
        """a branch of the anterior interventricular one: to the left ventricle (lateral, "diagonal") or to the right one"""
        return 'lateral' if a[-1, 0] > L[top].point(nearest(L[top].a, a[-1])[0])[0] else 'anterior_interventricular'
    branches(part, [(f'{side(a)}#{i}', a) for i, a in ((i, src(AIV, i)) for i in range(1, count(AIV)))], [top])
    have = [k for k in L if k[0] == part]
    branches(part, [(f'{side(a)}#{10 + i}', a) for i, a in enumerate(new(second('FMA3862nsn', (33, 1326, 31)), have, 0.0055))], have)
    branches(part, [(f'left_marginal#{i}', src(CX, i)) for i in range(1, count(CX))], [round_])
    branches(part, [(f'septal#{i}', src(SEP, i)) for i in range(count(SEP))], [k for k in L if k[0] == part and k[1].startswith('anterior')] + [top], inside=True)

    # ---- the coronary sinus and the great cardiac vein as one line, from the opening in the right atrium
    cs = src(CS, 0); d = heart.wall['right_atrium'](cs[:, :3])[0]
    opening = arc(cs)[np.flatnonzero(d < 0).min()]; way = part_of(cs, opening); stem = ('vein.great_cardiac', 'trunk')
    log('coronary sinus: the opening', round(opening * 1000, 1), 'mm from the start of its line; out of the wall', round((arc(cs)[np.flatnonzero(d < 0).max()] - opening) * 1000, 1), 'mm on')
    a = even(joined(way, src(GCV, 0))); s = (arc(a) - OPENING) / MM
    k = s < VEIN_WIDTH[-1][0]; a[k, 3] = np.interp(s[k], *np.array(VEIN_WIDTH).T) * MM
    a[~k, 3] = np.minimum(a[~k, 3], VEIN_WIDTH[-1][1] * MM); add(*stem, a, opens=(arc(cs)[np.flatnonzero(d < 0).max()] - opening))
    high = arc(a)[a[:, 1].argmax()]
    log('the great cardiac vein turns from the anterior interventricular into the coronary sulcus', round((arc(a)[-1] - high) * 1000, 1), 'mm from its beginning')
    cut[stem] = [('vein.coronary_sinus', 'trunk', 0, SINUS), (*stem, SINUS, high), (stem[0], 'anterior_interventricular', high, None)]
    branches(stem[0], [(f'branch#{i}', src(GCV, i)) for i in range(1, count(GCV))] + [(f'left_marginal#{i}', src(LMV, i)) for i in (2, 0, 3)], [stem])

    def led(on, stops, own, width):
        """the way from the sinus through the stops to the vein's own course"""
        return through(np.vstack([L[stem].point(on), np.array(stops) * MM, own[0, :3], own[8, :3]]), (width, own[0, 3]))

    def joins(part, a, on=None):
        """a vein that opens into the coronary sinus: where its own line meets it, or `on` its line"""
        add(part, 'trunk', a, (stem, nearest(L[stem].a, a[0])[0] if on is None else on))
        log(part, 'joins', round((L[(part, 'trunk')].tie[1] - OPENING) * 1000, 1), 'mm from the opening')
    mcv = part_of(src(MCV, 0), 0.016)
    joins('vein.middle_cardiac', even(joined(led(MIDDLE_JOINS, MIDDLE_LEAD, mcv, 0.0032), mcv[9:])), MIDDLE_JOINS)
    branches('vein.middle_cardiac', [(f'branch#{i}', src(MCV, i)) for i in range(1, count(MCV))], [('vein.middle_cardiac', 'trunk')])
    joins('vein.posterior_of_left_ventricle', src(POST, 0))
    branches('vein.posterior_of_left_ventricle', [(f'branch#{i}', src(POST, i)) for i in range(1, count(POST))] + [('branch#8', src(LMV, 1))], [('vein.posterior_of_left_ventricle', 'trunk')])

    # ---- the unnamed object: the small cardiac vein, and the veins in front of the right ventricle
    u0, u2 = src(UNNAMED, 0), src(UNNAMED, 2); s, _ = nearest(u0, u2[0]); own = part_of(u0, 0.016, s)
    small = even(joined(led(SMALL_JOINS, SMALL_LEAD, own, 0.0026), own[9:], u2)); joins('vein.small_cardiac', small, SMALL_JOINS)
    beside = cKDTree(L[('artery.right_coronary', 'marginal')].a[:, :3]).query(small[:, :3])[0] < cKDTree(rca[:, :3]).query(small[:, :3])[0]
    turn = arc(small)[np.flatnonzero(~beside).max()]; k = ('vein.small_cardiac', 'trunk')
    log('the small cardiac vein runs beside the right marginal branch for', round((arc(small)[-1] - turn) * 1000, 1), 'mm')
    cut[k] = [(*k, 0, turn), (k[0], 'right_marginal', turn, None)]
    part = 'vein.anterior_cardiac'; high = nearest(u0, [0.003, 1.3055, 0.066])[0]
    for name, line in (('trunk#0', part_of(u0, high)), ('trunk#1', src(UNNAMED, 3))):                  # (from the sulcus onto the ventricle)
        add(part, name, into_atrium(heart, line, rca), held=True)
    branches(part, [('branch#1', src(UNNAMED, 1)), ('branch#4', src(UNNAMED, 4)), ('branch#5', src(UNNAMED, 5))], [(part, 'trunk#0'), (part, 'trunk#1')])

    # ---- built here
    joins('vein.oblique_of_left_atrium', walk(heart, 'left_atrium', OBLIQUE, (1.8, 0.9)), SINUS - 0.001)
    return L, cut


def into_atrium(heart, a, artery):
    """an anterior cardiac vein (from the sulcus onto the ventricle) led on over the right coronary artery and into the wall of the
    right atrium behind it"""
    t = cKDTree(artery[:, :3]); d, i = t.query(a[:, :3])
    clear = np.flatnonzero(d > (a[:, 3] + artery[i, 3]) / 2 + 0.0015)
    a = a[clear.min():] if clear.min() < len(a) - 10 else a                                        # (what runs beside the artery in the sulcus is left out)
    p = a[0, :3]; k = int(t.query(p)[1]); q = artery[k]
    r = (q[3] + a[0, 3]) / 2 + 0.0002
    top = q[:3] + heart.out(Line(np.repeat(q[None], 2, 0)))[0] * r
    v, _ = heart.shape['right_atrium']
    ahead = (q[:3] - p) / np.linalg.norm(q[:3] - p); s = (v - q[:3]) @ ahead
    ok = np.flatnonzero((s > r) & (s < 0.010) & (np.linalg.norm(np.cross(v - q[:3], ahead), axis=1) < 0.006))
    end = v[ok[np.linalg.norm(v[ok] - top, axis=1).argmin()]] if len(ok) else top + ahead * 0.004
    n = heart.wall['right_atrium'](end[None])[1][0]; m = min(12, len(a) - 1)
    lead = through(np.array([end - 0.0004 * n, (end + n * a[0, 3] / 2 + top) / 2, top, a[0, :3], a[m, :3]]), (a[0, 3], a[0, 3]))
    return even(joined(lead, a[m + 1:]))


# ------------------------------------------------------------------ the heart makes room
class Room:
    """what the heart gives way to its vessels (WORK/heart_room.npz)"""

    def __init__(self, path):
        d = np.load(path)
        self.press = Shift(d['press_lo'], float(d['press_cell']), d['press']); self.line = d['groove']; self.tree, self.skin = cKDTree(self.line[:, :3]), cKDTree(d['skin'])

    def warp(self, p):
        """the points of any piece of the heart, moved in where a vessel would come too near the pericardium"""
        return np.asarray(p, dtype=np.float64) + self.press.at(np.asarray(p, dtype=np.float64))

    def groove(self, p):
        """how far inside the groove for the vessels under the left auricle a point lies (below 0 outside it; after warp)"""
        d, i = self.tree.query(p, distance_upper_bound=0.004); far = ~np.isfinite(d)
        b = np.where(far, -0.002, self.line[np.where(far, 0, i), 3] - np.where(far, 0, d)); k = np.flatnonzero(b > -0.0010)
        b[k] = np.minimum(b[k], self.skin.query(np.asarray(p)[k], distance_upper_bound=0.004)[0] - SKIN)        # (the auricle's outer face stays whole, its free border too)
        return b


def grooves(lines, heart, shift):
    """the groove: points (x, y, z, how far round them the wall is taken away) along the vessels under the left auricle, and further
    out of the atrium from there, so no skin of its wall is left under them"""
    out = []
    for l in lines.values():
        g = 1 - heart.under(l.p)
        if l.inside or g.max() <= 0:
            continue
        n = gaussian_filter1d(heart.auricle(l.p)[1], 0.003 / STEP, axis=0, mode='nearest'); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-9)[:, None]
        a = np.c_[l.p + shift.at(l.p), l.r + GAP - 0.004 * (1 - g), n]; t = np.arange(0, l.s[-1], 0.0001)
        a = np.stack([np.interp(t, l.s, a[:, k]) for k in range(7)], 1); a = a[a[:, 3] > 0]
        out += [np.c_[a[:, :3] + k * 0.0008 * a[:, 4:], a[:, 3]] for k in range(4)]
    return np.concatenate(out)


def skin(work, heart, shift):
    """points of the left auricle's outer face, the one towards the pericardium"""
    d = np.load(os.path.join(work, 'heart_fit.npz')); v, f = d['left_atrium__v'].astype(np.float64), d['left_atrium__f'].astype(np.int64)
    n = np.zeros_like(v); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3):
        np.add.at(n, f[:, k], fn)
    near = np.flatnonzero(heart.under(v) < 1); v, n = v[near], n[near] / np.maximum(np.linalg.norm(n[near], axis=1), 1e-12)[:, None]
    s, out = heart.sac(v); v = v[((n * out).sum(1) > 0.4) & (s > -0.008)]
    return v + shift.at(v)


def press(lines, heart, log):
    """where a vessel would come too near the pericardium, the heart's wall gives way with the vessels on it: the move of both"""
    P = np.concatenate([tube_samples(np.c_[l.p, 2 * l.r], 0.0005) for l in lines.values() if not l.inside])

    def dist(Q):
        s, n = heart.sac(Q)
        return -s, -n
    shift, rep = away(P, dist, SAC_GAP, flat=0.003, reach=0.012, passes=20)
    log('pressed in under the pericardium', json.dumps(rep))
    return shift


def look(lines, heart, log):
    """what is wrong with it: vessels in the wall, in each other, out of the pericardium"""
    bad = 0
    for k, l in lines.items():
        if l.inside:
            continue
        r = {}; p = l.p; e = l.r - l.sunk - heart.dist(l); on = l.s > (l.join + 0.004 if l.tie or l.held else 0)
        if (e * on).max() > 0.0002:
            r['too deep in the wall by mm'] = round(float((e * on).max()) * 1000, 2)
        s = -heart.sac(p)[0] - l.r
        if s.min() < 0.0001:
            r['to the pericardium mm'] = [round(float(s.min()) * 1000, 2), 'at', (p[s.argmin()] * 1000).round(0).tolist()]
        for q, o in lines.items():
            if q == k or o.inside or (o.rank, -o.r.max()) >= (l.rank, -l.r.max()):
                continue
            dd, i = cKDTree(o.p).query(p); x = (l.r + o.r[i] - dd) * l.free(o, lines)
            if x.max() > 0.00005:
                r['in ' + ' '.join(q)] = [round(float(x.max()) * 1000, 2), 'mm, over', round(float((x > 0.00005).sum() * STEP * 1000), 1), 'at', (p[int(x.argmax())] * 1000).round(0).tolist()]
        moved = np.linalg.norm(l.u, axis=1).max() * 1000
        t = np.gradient(p, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
        bend = np.degrees(np.arccos(np.clip((t[4:] * t[:-4]).sum(1), -1, 1))) * on[4:]; turn = bend.max()
        if turn > 50:
            r['bends sharply'] = [round(float(turn)), 'degrees over 2 mm at', (p[int(bend.argmax()) + 2] * 1000).round(0).tolist()]
        log(f'{k[0]:33s} {k[1]:28s} {l.s[-1] * 1000:6.1f} mm, {l.r[0] * 2000:.1f} to {l.r[-1] * 2000:.1f} wide, moved {moved:.1f}', '| on ' + l.tie[0][1] if l.tie else '|', json.dumps(r) if r else '')
        bad += bool(r)
    log('lines with something to mend:', bad)


# ------------------------------------------------------------------ the tubes
def rings(a, cuts=()):
    """which of a line's points a tube takes a ring at: about its width apart, closer in a bend; always the last one and the ones nearest
    to `cuts` (lengths along the line)"""
    s = arc(a); t = np.gradient(a[:, :3], axis=0); t /= np.maximum(np.linalg.norm(t, axis=1), 1e-12)[:, None]
    must = sorted({int(np.abs(s - c).argmin()) for c in cuts} | {len(a) - 1}); keep = [0]
    for i in range(1, len(a)):
        far = s[i] - s[keep[-1]]
        if i in must:
            keep[len(keep) - int(len(keep) > 1 and far < 0.0006 and keep[-1] not in must):] = [i]
        elif far >= np.clip(2.2 * a[i, 3], 0.0012, 0.004) or far >= 0.0006 and t[i] @ t[keep[-1]] < 0.97:      # (0.97: 14 degrees)
            keep.append(i)
    return np.array(keep)


def in_the_wall(line, heart):
    """the middle of the right atrium's wall where the coronary sinus passes it: (the length along its line, the place, the way out of
    the atrium)"""
    inside = heart.wall['right_atrium'](line.p)[0] < 0; a = int(np.argmax(inside)); b = a + int(np.argmin(inside[a:])) - 1
    n = heart.wall['right_atrium'](line.p[b:b + 5])[1].mean(0)
    return 0.5 * (line.s[a] + line.s[b]), 0.5 * (line.p[a] + line.p[b]), n / np.linalg.norm(n)


def build(lines, cuts, heart, shift, stem, log):
    """-> (raw, report, lines) as the vessel layer's steps read them"""
    raw, report, out = {}, {}, {}; at, place, way = in_the_wall(lines[stem], heart)
    log('the sinus passes the wall of the right atrium', round((at - OPENING) * 1000, 1), 'mm from where it was expected, at', (place * 1000).round(1).tolist(), 'way out', way.round(2).tolist())
    pieces = {}                                                                     # {part: [(piece names, tube line, cut lengths)]}
    for k, l in lines.items():
        a = np.c_[l.p + shift.at(l.p), l.r]; rows = cuts.get(k, [(*k, 0.0, None)])
        for part in dict.fromkeys(r[0] for r in rows):                              # (what belongs to one part stays one tube)
            own = [r for r in rows if r[0] == part]
            pieces.setdefault(part, []).append(([r[1] for r in own], part_of(a, own[0][2], own[-1][3]), [r[2] - own[0][2] for r in own[1:]]))
    for part, tubes in pieces.items():
        vs, fs, info, off = [], [], [], 0; out[part] = {}
        for names, a, at_ in tubes:
            w = a[:, 3].max(); sides = 8 if w < 0.001 else 12 if w < 0.003 else 16; ring = rings(a, at_); s = arc(a)
            v, f = tube_mesh(a[ring] * [1, 1, 1, 2], sides); n = len(ring) * sides
            if part == 'vein.coronary_sinus':
                v, f = cut(v, f, place + shift.at(place[None])[0], -way); ends = [len(v)]
            else:                                                                   # (the middle of the first end comes first, so every piece's points stand together)
                v = np.r_[v[n:n + 1], v[:n], v[n + 1:]]; f = np.where(f < n, f + 1, np.where(f == n, 0, f))
                ends = [1 + sides * (int(np.abs(s[ring] - c).argmin()) + 1) for c in at_] + [len(v)]
            for name, x, y, i, j in zip(names, [0.0] + at_, at_ + [s[-1]], [0] + ends[:-1], ends):
                mine = ((f >= i) & (f < j)).any(1) & (f.max(1) < j)
                name = name.split('#')[0]                                          # (the twigs of a branch are the branch's)
                info.append({'object': name, 'vertices': int(j - i), 'triangles': int(mine.sum()), 'lines': 1}); out[part].setdefault(name, []).append(np.round(part_of(a, x, y), 6).tolist())
            vs.append(v); fs.append(f + off); off += len(v)
        raw[part + '__v'], raw[part + '__f'], report[part] = np.concatenate(vs), np.concatenate(fs).astype(np.int32), info
    return raw, report, out


if __name__ == '__main__':
    WORK = sys.argv[1] if len(sys.argv) > 1 else WORK_DEFAULT
    os.makedirs(OUT, exist_ok=True)
    heart = Heart(WORK)
    lines, cuts = courses(WORK, heart, print)
    settle(lines, heart, print)
    look(lines, heart, print)
    shift = press(lines, heart, print)
    np.savez(os.path.join(WORK, 'heart_room.npz'), press_lo=shift.lo, press_cell=shift.cell, press=shift.field.astype(np.float32),
             groove=grooves(lines, heart, shift).astype(np.float32), skin=skin(WORK, heart, shift).astype(np.float32))
    raw, report, out = build(lines, cuts, heart, shift, ('vein.great_cardiac', 'trunk'), print)
    np.savez_compressed(os.path.join(OUT, 'raw.npz'), **raw)
    json.dump(report, open(os.path.join(OUT, 'raw_report.json'), 'w'), indent=1); json.dump(out, open(os.path.join(OUT, 'lines.json'), 'w'))
    print('parts', len(report), 'triangles', sum(len(raw[k + '__f']) for k in report), '->', OUT)
