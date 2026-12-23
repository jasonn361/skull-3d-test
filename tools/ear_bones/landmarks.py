"""Paints the landmarks and joints of the ear bones on the model (both sides, all three levels).

    python3 tools/ear_bones/landmarks.py [folder for check pictures]

Each place is a rule on the bone's own shape, in millimetres (x to the midline, y up, z forward, measured on the right
side from MID, the middle of the three bones). Where the textbooks put them: Gray 1918 and Y Ha Noi, see data.py.
  malleus  the long axis runs from the tip of the handle to the top of the head; the neck is its narrowest stretch above
           the two processes; the lateral process is the corner that sticks out most sideways at the root of the handle,
           the anterior process the one that sticks out most forward below the neck
  incus    the body faces the malleus, the short limb runs back from it, the long limb down; the lenticular process is
           the end of the long limb that touches the stapes
  stapes   the head touches the incus, the base is the plate at the other end, the limbs are the arch between them
  joints   the two surfaces that lie closest to each other; for the stapes the rim of the base
Writes models/ear_bones/{landmarks,landmark_regions}.json; run build_content.py again after it (cards, questions)."""
import json, os, sys
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'soft_landmarks')]
import build as B  # noqa: E402  (meshes and the writers of the shared landmark tool)
from geom import region_from_field, region_area_mm2, r5  # noqa: E402
import data as D  # noqa: E402
from fit import before  # noqa: E402

COLOUR = [0, 5, 1, 3, 2, 1, 2, 4, 10, 9, 10, 7, 0, 4, 8, 11, 8]     # (places of the palette, in data.py's order; neighbours differ)
TAG, SOFT = 'made by tools/ear_bones/landmarks.py', 0.3
FULL = {b: B.meshes(D.MEMBER, 'full')[b + '_r'] for b in D.BONES}
MID = np.vstack([m['v'] for m in FULL.values()]).mean(0)
mm = lambda v: before((v - MID) * 1000, way=True)                     # (the rules are written for the way the ear was turned until 2026-12-23)
P = {b: mm(m['v']) for b, m in FULL.items()}
far = lambda p, q: cKDTree(np.atleast_2d(q)).query(p)[0]


def axis(p, toward):
    d = np.linalg.svd(p - p.mean(0), full_matrices=False)[2][0]
    return d * np.sign(d @ np.array(toward, float))


UP = axis(P['malleus'], (0, 1, 0)); M0 = P['malleus'].mean(0)
ROOT_BAND = P['malleus'][np.abs((P['malleus'] - M0) @ UP + 1.6) < 1.1]
LATERAL, ANTERIOR = ROOT_BAND[ROOT_BAND[:, 0].argmin()], ROOT_BAND[ROOT_BAND[:, 2].argmax()]
OUT = axis(P['stapes'], (-1, 0, 0)); S0 = P['stapes'].mean(0)
PLATE = P['stapes'][(P['stapes'] - S0) @ OUT < -1.15]
PN = np.linalg.svd(PLATE - PLATE.mean(0), full_matrices=False)[2][2]; PN *= np.sign(PN @ OUT)
FLOOR = ((P['stapes'] - S0) @ PN).min()
TOUCH = P['incus'][far(P['incus'], P['stapes']).argmin()]           # where the incus meets the stapes
STAPES_HEAD = P['stapes'][far(P['stapes'], P['incus']).argmin()]


def fields(bone, p):
    """landmark id -> how far each point is from the place's border (mm, below 0 inside)."""
    both = lambda *f: np.maximum.reduce(f)
    if bone == 'malleus':
        t = (p - M0) @ UP
        lat, ant = far(p, LATERAL) - 0.75, far(p, ANTERIOR) - 0.7
        return {'malleus.head': 0.5 - t, 'malleus.neck': both(t - 0.5, -1.0 - t, -lat, -ant), 'malleus.handle': both(t + 1.7, -lat, -ant),
                'malleus.lateral_process': lat, 'malleus.anterior_process': both(ant, -lat),
                'joint.incudomallear': far(p, P['incus']) - 0.28}
    if bone == 'incus':
        lent = far(p, TOUCH) - 0.6
        return {'incus.body': both(-0.85 - p[:, 2], 0.15 - p[:, 1]), 'incus.short_limb': both(p[:, 2] + 0.85, 0.15 - p[:, 1]),
                'incus.long_limb': both(p[:, 1] - 0.15, -lent), 'incus.lenticular_process': lent,
                'joint.incudomallear': far(p, P['malleus']) - 0.28, 'joint.incudostapedial': far(p, P['stapes']) - 0.32}
    t, h, z = (p - S0) @ OUT, (p - S0) @ PN - FLOOR, p[:, 2] - S0[2]
    arch = both(t - 1.4, 0.5 - h)
    r = (p - S0) - np.outer((p - S0) @ PN, PN)
    q = (P['stapes'] - S0)[(P['stapes'] - S0) @ PN - FLOOR < 0.45]; q = q - np.outer(q @ PN, PN)
    a = np.linalg.svd(q - q.mean(0), full_matrices=False)[2][:2]
    c, uv = np.ptp(q @ a.T, axis=0), q @ a.T
    c = uv.min(0) + c / 2
    turn = lambda w: np.arctan2(*(w - c).T[::-1])                 # the plate's outline: its reach in every direction
    ways = np.linspace(-np.pi, np.pi, 24, endpoint=False)
    edge = np.array([np.linalg.norm(uv - c, axis=1)[np.abs((turn(uv) - w + np.pi) % (2 * np.pi) - np.pi) < 0.2].max() for w in ways])
    rim = np.linalg.norm(r @ a.T - c, axis=1) - np.interp(turn(r @ a.T), ways, edge, period=2 * np.pi)
    return {'stapes.head': 1.9 - t, 'stapes.neck': both(t - 1.9, 1.4 - t), 'stapes.anterior_limb': both(arch, -z), 'stapes.posterior_limb': both(arch, z),
            'stapes.base': h - 0.5, 'joint.incudostapedial': far(p, P['incus']) - 0.32, 'joint.tympanostapedial': both(h - 0.55, -0.3 - rim)}


def even(f, tri, rounds=2):
    f = np.clip(f, -0.3, 0.3)
    for _ in range(rounds):
        s, c = f.copy(), np.ones(len(f))
        for a, b in ((0, 1), (1, 2), (2, 0)):
            for i, j in ((a, b), (b, a)):
                np.add.at(s, tri[:, i], f[tri[:, j]]); np.add.at(c, tri[:, i], 1)
        f = s / c
    return f


def spots(m, f, most=3):
    """Places for the name: well inside, far from one another."""
    good = np.nonzero(f < min(0.6 * f.min(), -1e-6))[0]; good = good[np.argsort(f[good])]
    out = [good[0]]
    while len(out) < most:
        d = np.min([np.linalg.norm(m['v'][good] - m['v'][i], axis=1) for i in out], axis=0)
        if d.max() < 0.0008:
            break
        out.append(good[d.argmax()])
    return [[*r5(m['v'][i]), *[round(float(x), 3) for x in m['n'][i] / np.linalg.norm(m['n'][i])]] for i in out]


def main(out=None):
    ids, rows, marks, seen = list(D.LANDMARKS) + list(D.JOINTS), [], {}, {}
    for side in ('_r', '_l'):
        for bone in D.BONES:
            part, at = bone + side, {}
            for lv in B.LEVELS:
                m = B.meshes(D.MEMBER, lv)[part]
                v = m['v'] * ([1, 1, 1] if side == '_r' else [-1, 1, 1])
                at[lv] = {k: even(f, m['f'], 2 if lv == 'full' else 1 if lv == 'medium' else 0) for k, f in fields(bone, mm(v)).items()}
            for cid in at['full']:
                joint, m = cid in D.JOINTS, B.meshes(D.MEMBER, 'full')[part]
                rec = {'z': 0.9 if joint else 0.7, 'k': 2, 'c': COLOUR[ids.index(cid)]}
                for lv in B.LEVELS:
                    rec[lv] = region_from_field(B.meshes(D.MEMBER, lv)[part], at[lv][cid] / 1000, soft_mm=SOFT)
                    if not rec[lv]:
                        sys.exit(f'{part} {cid}: nothing painted at {lv}')
                f = at['full'][cid]
                rec['a'], rec['mm2'] = spots(m, f), round(region_area_mm2(m, f), 2)
                lid = f'{cid}@{part}' if joint or side == '_l' else cid
                marks[lid] = rec
                rows.append({'id': lid, 'card': cid, 'part': part, 'kind': 'area', 'pos': 'G', 'source_label': TAG, 'p': rec['a'][0][:3], 'n': rec['a'][0][3:],
                             'lod_gap_mm': {'medium': 0.0, 'low': 0.0}})
                seen.setdefault(cid, []).append(rec['mm2'])
    if set(seen) != set(ids):
        sys.exit(f'not painted: {sorted(set(ids) - set(seen))}')
    folder = f'models/{D.MEMBER}/'
    L, R, M = (B.read(folder + n) for n in ('landmarks.json', 'landmark_regions.json', 'manifest.json'))
    L['landmarks'], R['marks'], M['landmarks']['count'] = rows, marks, len(rows)
    B.write_landmarks(L, folder + 'landmarks.json'); B.write(R, folder + 'landmark_regions.json'); B.write_pretty(M, folder + 'manifest.json')
    print(' | '.join(f'{k} {v[0]}' for k, v in seen.items()))
    if out:
        import trimesh
        from PIL import Image
        pal, tiles = [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in R['palette']], []
        for bone in D.BONES:
            m = FULL[bone]; F = {k: even(f, m['f']) for k, f in fields(bone, P[bone]).items()}
            t = trimesh.Trimesh(P[bone], m['f'], process=False); c = t.bounds.mean(0); w = np.ptp(t.vertices, axis=0).max() * 1.1; n = 330
            for joints in (False, True):
                for look in ((1, 0, 0), (-1, 0, 0), (0, 0, -1), (0, -1, 0)):
                    look = np.array(look, float); up = np.array((0, 0, 1.) if look[1] else (0, 1., 0)); r = np.cross(look, up)
                    g = (np.arange(n) + .5) / n * w - w / 2; X, Y = np.meshgrid(g, -g)
                    o = c + X.reshape(-1, 1) * r + Y.reshape(-1, 1) * up - look * 20
                    hit, ray, tri = t.ray.intersects_location(o, np.tile(look, (n * n, 1)), multiple_hits=False)
                    img = np.full((n * n, 3), 255.); near = cKDTree(P[bone]).query(hit)[1]
                    col = np.full((len(hit), 3), 225.)
                    for k, f in F.items():
                        if (k in D.JOINTS) == joints:
                            col[f[near] < 0] = pal[COLOUR[ids.index(k)]]
                    img[ray] = col * (0.45 + 0.55 * np.clip(-(t.vertex_normals[near] @ (look - 0.5 * up + 0.3 * r)), 0, 1))[:, None]
                    tiles.append(img.reshape(n, n, 3).clip(0, 255).astype('uint8'))
        Image.fromarray(np.vstack([np.hstack(tiles[i:i + 8]) for i in range(0, 24, 8)])).save(os.path.join(out, 'marks.png'))


if __name__ == '__main__':
    main(*sys.argv[1:2])
