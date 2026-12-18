"""Trunk structures no free model has, built from sources on Z-Anatomy's own neighbouring structures.
Called by supplement.py: build(world) yields (object name, vertices in Blender world metres, triangles, a
neighbouring object whose collections it joins). Blender: +Z up, -Y anterior, anatomical right = -X.

Rectus sheath (each side): the rectus abdominis surface, lifted off it into a thin shell (0.6-1.5 mm).
  The anterior layer covers the whole muscle; the posterior layer is present only from the costal margin down
  to the arcuate line (above the margin the muscle lies on the costal cartilages 5-7; below the line it lies on
  the transversalis fascia). Arcuate line about midway between the umbilicus and the pubic crest
  (Wikipedia "Arcuate line of rectus sheath"; Radiopaedia "Arcuate line"); umbilicus = Z-Anatomy's own.
"""
import numpy as np
import trimesh
from scipy.spatial import cKDTree


def _mesh(world_full, name):
    v, f = world_full(name)
    return trimesh.Trimesh(v, f, process=True)


def shell(m, keep, inner=0.0006, outer=0.0015):
    """a closed thin shell over the faces `keep` of mesh m, lifted along the vertex normals"""
    sub = m.submesh([np.where(keep)[0]], append=True)
    n = sub.vertex_normals
    a, b = sub.vertices + n * inner, sub.vertices + n * outer
    nv = len(sub.vertices); F = [sub.faces[:, ::-1], sub.faces + nv]
    # walls along the open boundary
    e = sub.edges_sorted; u, c = np.unique(e, axis=0, return_counts=True); bd = set(map(tuple, u[c == 1]))
    walls = []
    for t in sub.faces:
        for i in range(3):
            p, q = t[i], t[(i + 1) % 3]
            if (min(p, q), max(p, q)) in bd: walls += [[p, q, q + nv], [p, q + nv, p + nv]]
    if walls: F.append(np.array(walls))
    return np.vstack([a, b]), np.vstack(F)


def rectus_sheath(world_full, side):
    m = _mesh(world_full, f'Rectus abdominis muscle.{side}')
    umb = np.vstack([world_full(f'Umbilicus.{s}')[0] for s in 'rl']).mean(0)
    hip = world_full(f'Hip bone.{side}')[0]
    near = hip[np.abs(hip[:, 0]) < 0.03]; crest_z = near[:, 2].max()             # pubic crest by the midline
    arc_z = (umb[2] + crest_z) / 2
    cart = np.vstack([world_full(f'Costal cartilage of {n} rib.{side}')[0] for n in ('fifth', 'sixth', 'seventh')])
    kd = cKDTree(cart)
    fc, fn = m.triangles_center, m.face_normals
    back = fn[:, 1] > 0.35                                                        # faces looking backwards
    on_cart = kd.query(fc)[0] < 0.006
    keep = ~back | (back & (fc[:, 2] > arc_z) & ~on_cart)
    v, f = shell(m, keep)
    return v, f, {'arcuate_line_z': round(float(arc_z), 4), 'umbilicus_z': round(float(umb[2]), 4), 'pubic_crest_z': round(float(crest_z), 4),
                  'faces_kept': int(keep.sum()), 'of': len(keep)}




# ---- subcostales -------------------------------------------------------------------------------------------
# Wikipedia "Subcostales muscles" and TeachMeAnatomy "Muscles of the thoracic cage" agree: thin slips on the
# inner surface of the posterior thoracic wall, best developed in the lower thorax, each from the inner surface
# of one rib to the second (or third) rib below, near its angle; fibres run like the internal intercostals.
# Drawn: one slip from each of ribs 6-9 to ribs 8-11, starting a little lateral to the upper rib's angle and
# ending at the lower rib's angle, laid on the inner wall (ribs and innermost intercostals) 1.5 mm inside it.
RIB = {6: 'Sixth', 7: 'Seventh', 8: 'Eighth', 9: 'Ninth', 10: 'Tenth', 11: 'Eleventh'}


def _angle(v, sgn):
    """the rib's angle: its most posterior point lateral to the tubercle (Blender +Y = posterior)"""
    s = v[v[:, 0] * sgn > 0.045]
    return s[np.argmax(s[:, 1])]


def _at(v, x, sgn):
    s = v[(np.abs(v[:, 0] - x) < 0.004) & (v[:, 1] > 0.03)]      # the back part of the rib only
    return s.mean(0)


def subcostales(world_full, side):
    from slips import tube
    sgn = -1 if side == 'r' else 1
    ribs = {n: world_full(f'{RIB[n]} rib.{side}')[0] for n in RIB}
    wall = np.vstack(list(ribs.values()) + [world_full(f'Innermost intercostal muscles.{side}')[0],
                                            world_full(f'Internal intercostal muscles.{side}')[0]])
    kd = cKDTree(wall)
    axis = np.array([0.0, 0.03])   # the thorax's long axis (x, y), in front of the vertebral bodies
    Vs, Fs, off, rep = [], [], 0, {}
    for n in (6, 7, 8, 9):
        b = _angle(ribs[n + 2], sgn)
        a = _at(ribs[n], b[0] + sgn * 0.025, sgn)            # 2.5 cm lateral to the lower rib's angle
        path = np.linspace(a, b, 24)
        for i, p in enumerate(path):                         # lay it on the inner wall
            inward = np.r_[axis - p[:2], 0]; inward /= np.linalg.norm(inward)
            q = p.copy()
            for _ in range(40):
                d, j = kd.query(q)
                if d > 0.0015 and np.dot(q - wall[j], inward) > 0: break
                q = q + inward * 0.0007
            # then pull back toward the wall until 1.5-2 mm away
            for _ in range(40):
                d, j = kd.query(q - inward * 0.0005)
                if d < 0.0015: break
                q = q - inward * 0.0005
            path[i] = q
        path[1:-1] = (path[:-2] + 2 * path[1:-1] + path[2:]) / 4
        V, F = tube(path, 0.0055, 0.0065, 0.0008, 0.0009, sides=10)
        Vs.append(V); Fs.append(F + off); off += len(V)
        rep[f'{n}->{n + 2}'] = round(float(np.linalg.norm(b - a) * 1000), 1)
    return np.vstack(Vs), np.vstack(Fs), rep


def build(world_full):
    for side in 'rl':
        v, f, rep = rectus_sheath(world_full, side)
        print('rectus sheath', side, rep)
        yield f'Rectus sheath.{side}', v, f, f'Rectus abdominis muscle.{side}'
        v, f, rep = subcostales(world_full, side)
        print('subcostales', side, 'slip lengths mm', rep)
        yield f'Subcostales.{side}', v, f, f'Innermost intercostal muscles.{side}'
