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
        path = np.linspace(a, b, 12)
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
        V, F = tube(path, 0.0055 * 1.41, 0.0065 * 1.41, 0.0008 * 1.41, 0.0009 * 1.41, sides=4, phase=np.pi / 4)   # flat band
        Vs.append(V); Fs.append(F + off); off += len(V)
        rep[f'{n}->{n + 2}'] = round(float(np.linalg.norm(b - a) * 1000), 1)
    return np.vstack(Vs), np.vstack(Fs), rep


# ---- helpers -----------------------------------------------------------------------------------------------
def catmull(P, n=40):
    P = np.asarray(P, float); P = np.vstack([P[0] * 2 - P[1], P, P[-1] * 2 - P[-2]]); out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1:i + 3]
        for t in np.linspace(0, 1, n // (len(P) - 3) + 2)[:-1]:
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(P[-2]); return np.array(out)


def sleeve(path, radii, thick, sides=20):
    """a hollow tube (inner radius r, outer r + thick) along path, closed at both ends by rings"""
    n = len(path); t = np.gradient(path, axis=0); t /= np.linalg.norm(t, axis=1)[:, None]
    ref = np.array([1.0, 0, 0]); V = []
    for i in range(n):
        a = ref - t[i] * (ref @ t[i]); a /= np.linalg.norm(a); b = np.cross(t[i], a); ref = a
        for r in (radii[i], radii[i] + thick):
            for k in range(sides):
                th = 2 * np.pi * k / sides; V.append(path[i] + r * (a * np.cos(th) + b * np.sin(th)))
    V = np.array(V); F = []
    idx = lambda i, w, k: (i * 2 + w) * sides + k % sides
    for i in range(n - 1):
        for k in range(sides):
            for w, flip in ((1, False), (0, True)):
                q = [idx(i, w, k), idx(i, w, k + 1), idx(i + 1, w, k + 1), idx(i + 1, w, k)]
                tri = [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
                F += [x[::-1] for x in tri] if flip else tri
    for i, flip in ((0, True), (n - 1, False)):
        for k in range(sides):
            q = [idx(i, 0, k), idx(i, 0, k + 1), idx(i, 1, k + 1), idx(i, 1, k)]
            tri = [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]
            F += [x[::-1] for x in tri] if flip else tri
    return V, np.array(F)


def smooth_sub(world_full, name, times=2):
    v, f = world_full(name); m = trimesh.Trimesh(v, f, process=True)
    for _ in range(times): m = m.subdivide()
    trimesh.smoothing.filter_taubin(m, iterations=10)
    return m


def spline_points(name):
    import bpy
    o = bpy.data.objects[name]; M = np.array(o.matrix_world); s = o.data.splines[0]
    P = np.array([p.co[:3] for p in (s.bezier_points if s.type == 'BEZIER' else s.points)])
    return P @ M[:3, :3].T + M[:3, 3]


def nearest_on(v, p):
    return v[np.argmin(np.linalg.norm(v - p, axis=1))]


# ---- cremaster ---------------------------------------------------------------------------------------------
# Wikipedia "Cremaster muscle" and Radiopaedia "Cremaster muscle": arises from the internal oblique (just above
# the inguinal canal), runs down around the spermatic cord to the testis (loops; a sheet around the cord),
# reaching the tunica vaginalis below the testis. Drawn as a thin hollow sleeve (0.7 mm) around Z-Anatomy's own
# spermatic cord path (its ductus deferens from the deep inguinal ring, the most lateral point of its
# inguinal course, down to the testis), widening over the testis and epididymis to 1.5 mm off their surface.
def cremaster(world_full, side):
    sgn = -1 if side == 'r' else 1
    P = spline_points(f'Ductus deferens.{side}')
    tv = np.vstack([world_full(f'Testis.{side}')[0], world_full(f'Epididymis.{side}')[0]])
    ring = int(np.argmax(P[:, 0] * sgn * (P[:, 1] < -0.02)))          # deep inguinal ring: most lateral, in front
    top = [i for i in range(ring, len(P)) if P[i, 2] > tv[:, 2].max()]
    cord = P[ring:top[-1] + 1]
    c = tv.mean(0); bottom = np.array([c[0], c[1], tv[:, 2].min() + 0.003])
    path = catmull(np.vstack([cord, c, bottom]), 60)
    radii = []
    for p in path:
        s = tv[np.abs(tv[:, 2] - p[2]) < 0.002]
        r = 0.0045 if not len(s) else max(0.0045, float(np.max(np.linalg.norm((s - p)[:, :2], axis=1))) + 0.0015)
        radii.append(r)
    radii = np.convolve(np.pad(radii, 2, mode='edge'), np.ones(5) / 5, mode='valid')
    return sleeve(path, radii, 0.0007)


# ---- perineal muscles (male) -------------------------------------------------------------------------------
# Dartmouth BHA ch. 38 and TTUHSC "Muscles of the pelvis and perineum" agree: bulbospongiosus from the perineal
# body and the median raphe on the bulb, wrapping the bulb and corpus spongiosum; ischiocavernosus from the
# ischial ramus (and tuberosity) covering the crus of the penis; superficial and deep transverse perineal from
# the ischial ramus to the perineal body (the deep one higher, in the deep pouch); sphincter urethrae round the
# membranous urethra. Shells are lifted 0.5-2.5 mm off Z-Anatomy's own corpus spongiosum / cavernosum (which
# are coarse, so they are subdivided and smoothed first); the perineal body is the midpoint between the back
# of the bulb and the front of the external anal sphincter.
def perineal_body(world_full):
    sp = world_full('Corpus spongiosum of penis')[0]
    eas = np.vstack([world_full(f'External anal sphincter.{s}')[0] for s in 'rl'])
    back = sp[sp[:, 1] > sp[:, 1].max() - 0.004].mean(0)
    front = eas[eas[:, 1] < eas[:, 1].min() + 0.004].mean(0)
    pb = (back + front) / 2; pb[0] = 0.0
    return pb


def lifted(m, keep, inner=0.0005, outer=0.0025):
    return shell(m, keep, inner, outer)


def bulbospongiosus(world_full, side):
    sgn = -1 if side == 'r' else 1
    m = smooth_sub(world_full, 'Corpus spongiosum of penis')
    fc, fn = m.triangles_center, m.face_normals
    keep = (fc[:, 1] > -0.02) & (fn[:, 2] < 0.6) & (fc[:, 0] * sgn > -0.0004)     # bulb to the root, where the crura meet
    return lifted(m, keep)


def ischiocavernosus(world_full, side):
    sgn = -1 if side == 'r' else 1
    m = smooth_sub(world_full, 'Corpus cavernosum of penis')
    fc, fn = m.triangles_center, m.face_normals
    keep = (fc[:, 1] > 0.004) & (fc[:, 0] * sgn > 0.009) & (fn[:, 2] < 0.6)
    return lifted(m, keep)


def transverse_perineal(world_full, side, deep):
    from slips import tube
    sgn = -1 if side == 'r' else 1
    hip = world_full(f'Hip bone.{side}')[0]; pb = perineal_body(world_full)
    # the ischial ramus, medial side, at the level of the perineal body (deep: a little higher and in front)
    target = pb + np.array([sgn * 0.035, -0.006 if deep else 0.0, 0.006 if deep else 0.0])
    a = nearest_on(hip, target); a = a + np.array([-sgn * 0.0015, 0, 0])
    b = pb + np.array([sgn * 0.002, 0, 0.004 if deep else 0.0])
    path = catmull([a, (a + b) / 2 + np.array([0, 0, -0.001]), b], 10)
    return tube(path, 0.0045 if deep else 0.003, 0.004 if deep else 0.0028, 0.0012, 0.0012, sides=6)


def urethral_sphincter(world_full):
    P = spline_points('Urethra')
    pr = world_full('Prostate')[0]
    apex_z = pr[:, 2].min()
    seg = P[(P[:, 2] < apex_z + 0.008) & (P[:, 1] > -0.01) & (P[:, 1] < 0.015)]
    path = catmull(seg[np.argsort(-seg[:, 1])], 16)
    return sleeve(path, np.full(len(path), 0.0016), 0.0028, sides=18)


def build(world_full):
    for side in 'rl':
        v, f, rep = rectus_sheath(world_full, side)
        print('rectus sheath', side, rep)
        yield f'Rectus sheath.{side}', v, f, f'Rectus abdominis muscle.{side}'
        v, f, rep = subcostales(world_full, side)
        print('subcostales', side, 'slip lengths mm', rep)
        yield f'Subcostales.{side}', v, f, f'Innermost intercostal muscles.{side}'
        yield (f'Cremaster muscle.{side}', *cremaster(world_full, side), f'Internal abdominal oblique muscle.{side}')
        yield (f'Bulbospongiosus muscle.{side}', *bulbospongiosus(world_full, side), f'External anal sphincter.{side}')
        yield (f'Ischiocavernosus muscle.{side}', *ischiocavernosus(world_full, side), f'External anal sphincter.{side}')
        yield (f'Superficial transverse perineal muscle.{side}', *transverse_perineal(world_full, side, False), f'External anal sphincter.{side}')
        yield (f'Deep transverse perineal muscle.{side}', *transverse_perineal(world_full, side, True), f'External anal sphincter.{side}')
    yield ('External urethral sphincter', *urethral_sphincter(world_full), 'External anal sphincter.r')
