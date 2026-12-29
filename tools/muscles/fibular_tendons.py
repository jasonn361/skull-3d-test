"""The tendons of fibularis longus and brevis take their course at the ankle: behind the lateral malleolus, over the calcaneofibular ligament,
and on either side of the fibular trochlea (2026-12-28).

In the source the long tendon stood up to 2 mm deep in the fibula behind the malleolus, both ran on the wrong side of the calcaneofibular
ligament (in life it lies beneath them: Gray; Golano 2010, PMC2855022), and side by side over the upper slope of the trochlea, the ridge of the
calcaneus that parts them: the short one runs above it, the long one below it (the app's own card: Elsevier Complete Anatomy, QUT Lateral
calcaneus, Y Ha Noi; also Gray).

    python tools/muscles/fibular_tendons.py            lays them so, all three levels (tendons that lie well stay untouched: it can run at any time)
    python tools/muscles/fibular_tendons.py --check    -> FIBULAR TENDONS: PASS|FAIL

How: between two points of its old middle line (WAS, MEET) each tendon takes a new one (NOW). These are the smoothest lines that keep the
tendons off the bones, the ligament and each other and leave the ridge free; no bend is tighter than 15 mm. Where the two part, the long one gets
rounder: beside the short one it was pressed flat (WIDER, FLATTER). The lighter models have few points there: long triangles are cut (LONG),
and what is left of the way is put on the face of the full model first. Where a neighbour still stands in the long tendon its face lies on it
(`gives_way`). Painted ends stay, they lie elsewhere; landmark pins and shadows go along.
How they move with the foot (motions.json "ends", `evenly`): each goes evenly from the leg to the foot between two places of its way (EVEN). By the
nearest bone alone the stretch round the tip of the malleolus stayed there while the next one went with the heel: with the foot pointed both ran in a
wave, the short one with a knob.
After any rebuild of the leg's muscles or of that ligament, before apart.py and tools/tendons/even.py; then the two straps over the tendons, which
are laid over what is there (tools/sheets/build.py leg --only superior_fibular_retinaculum,inferior_fibular_retinaculum), the nerves and vessels
beside them (tools/vessels/planes.py) and tools/follow/afloat.py. Needs numpy, scipy, trimesh, embreex."""
import json
import os
import sys

import numpy as np
import trimesh
from scipy.interpolate import CubicSpline
from scipy.spatial import cKDTree

import apart as AP
import beside as BS

MM = BS.MM
REGION, ME, OTHER = 'lower_limb_muscles', 'muscle.fibularis_longus_r', 'muscle.fibularis_brevis_r'
# what they lie on
FIRM = ('calcaneus_r', 'fibula_r', 'tibia_r', 'lig.calcaneofibular_r', 'lig.posterior_talofibular_r', 'lig.posterior_tibiofibular_r')
ARISES = {(OTHER, 'fibula_r'): 88 * MM}                              # above this height the short one arises from it, and stands in it
# their middle lines in the source, a point every 4 mm; the two of them between which the tendon takes the other way; that way (mm)
WAS = {ME: [[-107.2, 131.0, -56.5], [-106.6, 127.1, -56.8], [-105.9, 123.1, -57.0], [-105.3, 119.2, -57.3], [-104.6, 115.2, -57.5], [-103.9, 111.3, -57.6],
            [-103.2, 107.4, -57.9], [-102.4, 103.5, -58.1], [-101.6, 99.5, -58.3], [-100.9, 95.6, -58.5], [-100.2, 91.7, -58.7], [-99.5, 87.8, -59.1],
            [-99.0, 83.8, -59.3], [-98.4, 79.9, -59.6], [-97.9, 75.9, -59.8], [-97.4, 71.9, -59.9], [-97.0, 67.9, -59.9], [-96.6, 64.0, -59.4],
            [-96.5, 60.1, -58.5], [-96.7, 56.4, -57.0], [-97.6, 53.2, -54.8], [-98.6, 50.2, -52.3], [-99.5, 47.5, -49.5], [-100.5, 44.9, -46.6],
            [-101.2, 42.5, -43.5], [-101.7, 40.4, -40.2], [-101.8, 38.3, -36.7], [-101.9, 36.5, -33.2], [-102.0, 34.9, -29.5], [-102.3, 33.5, -25.8],
            [-102.8, 32.7, -21.9]],
       OTHER: [[-101.2, 135.0, -56.5], [-100.6, 131.1, -56.8], [-100.1, 127.1, -57.2], [-99.5, 123.2, -57.4], [-98.9, 119.2, -57.4], [-98.3, 115.2, -57.5],
               [-97.7, 111.3, -57.7], [-96.8, 107.4, -58.0], [-96.2, 103.5, -58.5], [-95.5, 99.6, -59.0], [-94.8, 95.7, -59.4], [-94.3, 91.8, -60.1],
               [-94.0, 87.8, -60.8], [-93.8, 83.8, -61.1], [-93.6, 79.8, -61.3], [-93.5, 75.9, -61.1], [-93.4, 71.9, -60.4], [-93.5, 68.1, -59.3],
               [-93.8, 64.4, -57.9], [-94.4, 60.7, -56.3], [-95.3, 57.3, -54.5], [-96.4, 54.2, -52.2], [-97.6, 51.5, -49.5], [-99.0, 49.2, -46.6],
               [-100.4, 47.0, -43.6], [-101.6, 44.9, -40.4], [-102.6, 42.7, -37.2], [-103.7, 40.5, -34.0]]}
MEET = {ME: (2, 28), OTHER: (2, 26)}
NOW = {ME: [[-105.3, 119.2, -57.3], [-104.4, 114.3, -57.5], [-103.5, 109.3, -57.8], [-102.7, 104.6, -58.0], [-101.9, 99.6, -58.4],
            [-101.2, 94.5, -59.2], [-100.7, 89.4, -60.1], [-100.3, 84.3, -61.2], [-100.1, 79.2, -62.4], [-100.1, 73.9, -63.5], [-100.2, 68.5, -64.3],
            [-100.4, 63.2, -64.6], [-100.2, 57.9, -63.6], [-99.9, 52.9, -61.3], [-99.8, 48.2, -58.3], [-100.1, 44.0, -54.9], [-100.6, 40.6, -51.4],
            [-101.2, 38.3, -47.8], [-101.6, 37.0, -44.0], [-101.7, 36.6, -39.8], [-101.7, 36.4, -35.3]],
       OTHER: [[-99.5, 123.2, -57.4], [-98.8, 118.2, -57.6], [-98.0, 113.3, -58.2], [-97.0, 108.4, -59.1], [-96.2, 103.5, -59.9],
               [-95.4, 98.6, -60.5], [-94.6, 93.7, -61.1], [-94.3, 88.7, -61.7], [-94.7, 83.5, -61.7], [-95.4, 78.3, -61.7], [-96.3, 73.2, -61.6],
               [-97.4, 68.2, -61.4], [-98.4, 63.5, -61.0], [-99.5, 59.2, -59.8], [-100.4, 55.4, -57.5], [-101.0, 52.0, -54.1], [-101.1, 49.1, -49.9],
               [-101.3, 46.3, -45.0]]}
WIDER, FLATTER = .20, .18                                            # the long one in the wall of the bone, and outwards from it, where it runs alone
ALONE = np.array([63, 76, 92, 101]) * MM                             # from where it leaves its old line: begins to run alone, does, does, no longer
LONG = {'full': 4 * MM, 'medium': 7 * MM, 'low': 13 * MM}            # no longer edges in the bend
REACH = {ME: 9 * MM, OTHER: 13 * MM}                                 # of the middle line: what belongs to the tendon (the short one is flesh above)
RIDGE = np.array([-48.0, -46.0, -44.0, -42.0, -40.5]) * MM           # places along the trochlea's crest (z)
FREE = {'full': .3 * MM, 'medium': .1 * MM, 'low': -.6 * MM}         # so far from the crest the two tendons stay at least
FINE = {'full': 1.3 * MM, 'medium': 3.0 * MM}                        # no longer edges where a neighbour stands in it: there its face gives way
BACK, GAP = 2.2 * MM, .08 * MM                                       # by so much at most, and by this more than it has to
FAIL = {'full': 1.0 * MM, 'medium': 1.0 * MM, 'low': 1.7 * MM}        # deeper in a neighbour in the bend, or a neighbour in it, than this: --check fails
                                                                     # (what is left is the thin edge of the posterior tibiofibular ligament in the short one)
EVEN = {ME: (34 * MM, 96 * MM), OTHER: (40 * MM, 96 * MM)}           # along the new line: up to here a tendon goes with the leg, from there on with the foot
LEG = ['fibula_r', 'tibia_r']
FOOT = ['calcaneus_r', 'cuboid_r', 'navicular_r', 'medial_cuneiform_r', 'intermediate_cuneiform_r', 'lateral_cuneiform_r', *[f'metatarsal_{i}_r' for i in range(1, 6)]]


def smooth(t):
    return (1 - np.cos(np.pi * np.clip(t, 0, 1))) / 2


class Way:
    """a middle line, and at each place along it the directions across the tendon: in the wall of the bone, and outwards from it"""
    def __init__(self, points):
        u = np.r_[0, np.cumsum(np.linalg.norm(np.diff(points, axis=0), axis=1))]
        x = CubicSpline(u, points)(np.arange(0, u[-1], .1 * MM))
        self.s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(x, axis=0), axis=1))]
        self.x, self.t = x, AP.unit(np.gradient(x, axis=0))
        out = np.array([-1., 0, 0])
        self.out = AP.unit(out - (self.t @ out)[:, None] * self.t)
        self.wall = np.cross(self.t, self.out)
        self.tree = cKDTree(x)

    def place(self, p):
        """how far along it a point lies, and how far from it"""
        d, i = self.tree.query(p)
        return self.s[i], d

    def at(self, s):
        i = np.clip(np.searchsorted(self.s, s), 0, len(self.s) - 1)
        return self.x[i], self.t[i], self.wall[i], self.out[i]


class Bend:
    """what takes the points of a tendon from its old middle line to the new one"""
    def __init__(self, part):
        was, now, (i, j) = np.array(WAS[part]) * MM, np.array(NOW[part]) * MM, MEET[part]
        self.old, self.new = Way(was), Way(np.concatenate([was[:i + 1], now, was[j:]]))
        (self.a, self.b), (a, b) = (w.place(was[[i, j]])[0] for w in (self.old, self.new))
        self.longer = (b - a) - (self.b - self.a)
        self.round, self.reach = part == ME, REACH[part]

    def inside(self, p, more=0.):
        s, d = self.old.place(p)
        return (s > self.a - more) & (s < self.b + more) & (d < self.reach)

    def __call__(self, p):
        """where a point of the tendon comes to lie"""
        k = self.inside(p)
        s = self.old.place(p[k])[0]
        x, *old = self.old.at(s)
        y, *new = self.new.at(s + self.longer * smooth((s - self.a) / (self.b - self.a)))
        w = smooth((s - self.a - ALONE[0]) / (ALONE[1] - ALONE[0])) * smooth((ALONE[3] - (s - self.a)) / (ALONE[3] - ALONE[2])) * self.round
        off = [((p[k] - x) * v).sum(1) * g for v, g in zip(old, (1, 1 + WIDER * w, 1 - FLATTER * w))]
        fade = smooth((s - self.a) / (4 * MM)) * smooth((self.b - s) / (4 * MM))
        out = p.copy()
        out[k] += fade[:, None] * (y + sum(o[:, None] * v for o, v in zip(off, new)) - p[k])
        return out


def finer(d, bend, level):
    """the long triangles in the bend are cut"""
    for _ in range(6):
        b = AP.body_of(d)
        near = bend.inside(b.q, 3 * MM)
        e = AP.edges(b.f[near[b.f].any(1)])[0]
        x = b.q[e[:, 0]] - b.q[e[:, 1]]
        t = bend.old.at(bend.old.place((b.q[e[:, 0]] + b.q[e[:, 1]]) / 2)[0])[1]
        e = e[np.abs((x * t).sum(1)) > LONG[level]]                  # (along the tendon; round it they are short)
        if not len(e):
            break
        d = AP.cut(d, b, {tuple(x): .5 for x in e.tolist()})
    return d


def on_face(p, full, bend):
    """the points in the bend on the face of the full model"""
    s = bend.old.place(p)[0]
    near = bend.inside(p)
    w = np.where(near, smooth((s - bend.a) / (5 * MM)) * smooth((bend.b - s) / (5 * MM)), 0)
    out = p.copy()
    if near.any():
        b = AP.body_of(full)
        at = AP.to_triangles(p[near], b.q[b.f][b.by(p[near], many=24)], True)[1]
        out[near] += w[near][:, None] * (at - p[near])
    return out


def holds(o, x, top):
    return (x[:, 1] < top) & o.holds(x)


def gives_way(d, others, bend, level):
    """where a neighbour stands in the tendon, the tendon's face lies on it: a shallow groove. others: (its body, the height up to which it counts)"""
    zone = lambda b: bend.inside(d['_was'][b.first])                 # noqa: E731
    for _ in range(4):
        b = AP.body_of(d)
        T, x, _ = b.spots(np.nonzero(zone(b)[b.f].any(1) & (b.area > 0))[0], FINE[level] / 2)
        e = AP.edges(b.f[np.unique(T[np.any([holds(o, x, top) for o, top in others], axis=0)])])[0]
        e = e[np.linalg.norm(b.q[e[:, 0]] - b.q[e[:, 1]], axis=1) > FINE[level]]
        if not len(e):
            break
        d = AP.cut(d, b, {tuple(x): .5 for x in e.tolist()})
    b = AP.body_of(d)
    k, go = np.nonzero(zone(b))[0], np.zeros(len(b.q))
    s = bend.old.place(d['_was'][b.first[k]])[0]
    fade = smooth((s - bend.a) / (3 * MM)) * smooth((bend.b - s) / (3 * MM))
    for o, top in others:
        i = holds(o, b.q[k], top)
        go[k[i]] = np.maximum(go[k[i]], np.minimum(o.leaves(b.q[k[i]], -b.n[k[i]]) + GAP, BACK) * fade[i])
    e = AP.edges(b.f)[0]
    e = np.concatenate([e, e[:, ::-1]])
    many = np.maximum(np.bincount(e[:, 0], minlength=len(go)), 1)
    for _ in range(3):                                               # (the groove's rim runs out softly)
        go = np.maximum(go, np.bincount(e[:, 0], go[e[:, 1]], len(go)) / many)
    go[~zone(b)] = 0
    q = b.q - go[:, None] * b.n
    return {**d, 'POSITION': np.where((go[b.inv] > 0)[:, None], q[b.inv], d['POSITION']).astype(np.float32)}


def crest(bone):
    """the ridge's highest places"""
    m = trimesh.Trimesh(bone['POSITION'].astype(float), bone['indices'], process=False)
    y = np.arange(38, 44.6, .2) * MM
    out = []
    for z in RIDGE:
        o = np.stack([np.full(len(y), -.2), y, np.full(len(y), z)], 1)
        at = m.ray.intersects_location(o, np.tile([1., 0, 0], (len(o), 1)), multiple_hits=False)[0]
        out.append([at[at[:, 0].argmin()][1], z])
    return np.array(out)


def room(P, ridge):
    """how far below the crest the long tendon stays, and how far above it the short one"""
    out = []
    for part, side in ((ME, 1), (OTHER, -1)):
        d, least = P[part], []
        m = trimesh.Trimesh(d['POSITION'].astype(float), d['indices'], process=False)
        for y, z in ridge:
            c = trimesh.intersections.mesh_plane(m, [0, 0, 1.], [0, 0, z]).reshape(-1, 3)
            c = c[(np.abs(c[:, 1] - y) < 20 * MM) & (np.abs(c[:, 0] + .1) < 12 * MM)]
            least.append(np.min(side * (y - c[:, 1])))
        out.append(min(least))
    return out


def deep(d, others, bend):
    """how deep the tendon and its neighbours stand in each other in the bend"""
    me, best = AP.body_of(d), 0.
    lo, hi = bend.new.x.min(0) - bend.reach, bend.new.x.max(0) + bend.reach
    for o, top in others:
        for a, b in ((me, o), (o, me)):
            k = a.around(np.maximum(lo, b.lo), np.minimum(hi, b.hi))
            if not len(k):
                continue
            x = a.spots(k, .7 * MM)[1]
            s, off = bend.new.place(x)
            x = x[(s > bend.a + 4 * MM) & (s < bend.b + bend.longer - 4 * MM) & (off < bend.reach)]
            x = x[holds(b, x, top)]
            if len(x):
                best = max(best, b.near(x)[0].max())
    return best


def thin(p, step):
    """some of these points, none nearer to another than step"""
    out = []
    for x in p:
        if all(np.linalg.norm(x - y) >= step for y in out):
            out.append(x)
    return np.array(out)


def evenly(P, bend):
    """motions.json "ends" of the two (js/muscle_motion.js, _carriers): the bones of either end, and points of the stretch that goes with them"""
    out = {}
    for part in (ME, OTHER):
        w, v = bend[part].new, P[part]['POSITION'].astype(float)
        a, b = w.place(np.array(NOW[part][:1]) * MM)[0] + EVEN[part]
        leg = [w.at(np.arange(a, 0, -3 * MM))[0], thin(v[v[:, 1] > w.x[0, 1]], 8 * MM)]
        foot = [w.at(np.arange(b, w.s[-1], 3 * MM))[0], thin(v[w.place(v)[0] >= w.s[-1]], 8 * MM)]
        out[part] = [{'on': on, 'at': [round(float(x), 4) for x in np.concatenate(p).ravel()]} for on, p in ((LEG, leg), (FOOT, foot))]
    return out


def told(ends):
    """writes them into motions.json; whether they were not there yet"""
    path = os.path.join(BS.ROOT, 'content', REGION, 'motions.json')
    d = json.load(open(path, encoding='utf-8'))
    if all(d.get('ends', {}).get(k) == v for k, v in ends.items()):
        return False
    if '--check' not in sys.argv:
        d.setdefault('ends', {}).update(ends)
        json.dump(d, open(path, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
    return True


def models(level):
    path = os.path.join(BS.ROOT, 'models', REGION, f'muscles_{level}.glb')
    j, b = BS.turn.read_glb(path)
    firm = {}
    for folder, kind in (('lower_limb', 'lower_limb'), ('lower_limb_ligaments', 'ligaments')):
        firm.update(BS.turn.parts_of(*BS.turn.read_glb(os.path.join(BS.ROOT, 'models', folder, f'{kind}_{level}.glb'))))
    return path, j, b, BS.turn.parts_of(j, b), {x: firm[x] for x in FIRM}


def main():
    check, bad, files, first, bend = '--check' in sys.argv, 0, {}, {}, {x: Bend(x) for x in (OTHER, ME)}
    folder = os.path.join(BS.ROOT, 'models', REGION)
    M = {x: models(x) for x in BS.turn.LEVELS}
    marks, ridge = BS.S.Marks(folder), crest(M['full'][4]['calcaneus_r'])
    full = dict(M['full'][3])
    for level, (path, j, b, P, firm) in M.items():
        firm = {x: AP.body_of(d) for x, d in firm.items()}

        def beside(part):
            return [(o, ARISES.get((part, x), 1.)) for x, o in firm.items()] + ([(AP.body_of(P[OTHER]), 1.)] if part == ME else [])

        def state():
            under, over = room(P, ridge)
            far = [deep(P[x], beside(x), bend[x]) for x in (OTHER, ME)]
            return under < FREE[level] or over < FREE[level], max(far) > FAIL[level], (
                f'longus {under / MM:5.2f} mm below the crest of the trochlea, brevis {over / MM:.2f} above it; in the bones, the ligament and each other: longus {far[1] / MM:.2f}, brevis {far[0] / MM:.2f} mm')
        wrong, stands, say = state()
        bad += wrong or stands
        files[level] = dict(parts=P, new=set(), path=path)
        print(f'{level:6s} {say}')
        if check or not wrong:
            continue
        first[level] = {}
        for part in (OTHER, ME):
            d = P[part]
            d = dict(d, _was=d['POSITION'].astype(float), parent=np.arange(len(d['indices'])))
            painted = AP.carried(marks, part, level, d)
            first[level][part] = dict(d)
            d = finer(d, bend[part], level)
            p = bend[part](d['_was'] if level == 'full' else on_face(d['_was'], full[part], bend[part]))
            d['POSITION'] = np.where((np.linalg.norm(p - d['_was'], axis=1) < .01 * MM)[:, None], d['_was'], p).astype(np.float32)
            if level in FINE:
                d = gives_way(d, beside(part), bend[part], level)
            AP.looks(d, level)
            if len(d['indices']) > len(first[level][part]['indices']):
                AP.painted(marks, level, d, painted)
            P[part] = d
            files[level]['new'].add(part)
        AP.shaded(P, [OTHER, ME], REGION, level)
        print('    ->', state()[2])
        for part in (OTHER, ME):
            go = np.linalg.norm(P[part]['POSITION'] - P[part]['_was'], axis=1)
            print(f"       {part[7:-2]}: moves by up to {go.max() / MM:.1f} mm, triangles {len(first[level][part]['indices'])} -> {len(P[part]['indices'])}")
        BS.turn.write_glb(path, j, b, {x: P[x] for x in (OTHER, ME)})
    if told(evenly(files['full']['parts'], bend)):
        print('motions.json: how they go with the foot', 'is not as it should be' if check else 'written')
        bad += 1
    if check:
        print('FIBULAR TENDONS:', 'FAIL' if bad else 'PASS')
        sys.exit(1 if bad else 0)
    if first:
        AP.pins(marks, {x: files['full']['parts'][x] for x in (OTHER, ME)}, first['full'])
        marks.write()
        BS.S.enter(folder, files, {})
        for part in (OTHER, ME):
            AP.noted(files, REGION, part)


if __name__ == '__main__':
    main()
