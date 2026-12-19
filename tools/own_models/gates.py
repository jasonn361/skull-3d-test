"""Pilot gates (plan Appendix B). One PASS/FAIL line per part and level, with its numbers.
usage: python3 gates.py [part ...]   (reads out/<part>_L<n>.npz; writes out/gates.json)
also: python3 gates.py --live  (measures today's live medium/low femur and hip bone, for comparison)"""
import numpy as np, trimesh, json, sys, pymeshlab
from scipy import ndimage
from PIL import Image, ImageDraw
from build import source, TARGETS
MARKS = {  # p95 mm, max mm, landmark mm, overlap, offset px
    0: (0.3, 1.0, 0.5, 0.98, 1), 1: (0.6, 1.5, 1.0, 0.97, 1), 2: (1.0, 2.5, 1.5, 0.95, 1), 3: (2.0, 4.0, None, 0.92, 2)}
PX_PER_MM = 2.0   # "switch size": whole leg (about 1 m) filling an iPad portrait screen, 2160 device px tall
VIEWS = {'front': (0, 0, 1), 'back': (0, 0, -1), 'right': (-1, 0, 0), 'left': (1, 0, 0), 'top': (0, 1, 0), 'below': (0, -1, 0),
         'home': (-0.6, 0.35, 0.72)}
LM = {}
for sec in ('lower_limb',):
    for l in json.load(open(f'/home/user/repo/models/{sec}/landmarks.json'))['landmarks']:
        if 'p' in l: LM.setdefault(l['part'], []).append((l['id'], np.array(l['p'])))
def dist_to(mesh, P):
    _, d, _ = trimesh.proximity.closest_point(mesh, P); return d * 1000
def two_way(a, b, n=40000):
    pa = np.vstack([trimesh.sample.sample_surface(a, n, seed=1)[0], a.vertices])
    pb = np.vstack([trimesh.sample.sample_surface(b, n, seed=2)[0], b.vertices])
    d1 = dist_to(b, pa); d2 = dist_to(a, pb)
    return max(np.percentile(d1, 95), np.percentile(d2, 95)), max(d1.max(), d2.max())
def basis(d):
    d = np.array(d, float); d /= np.linalg.norm(d)
    up = np.array([0, 1, 0.]) if abs(d[1]) < 0.9 else np.array([0, 0, -1.]) * np.sign(d[1])
    x = np.cross(up, d); x /= np.linalg.norm(x); y = np.cross(d, x); return x, y
def mask(m, x, y, mn, res, size):
    img = Image.new('1', size, 0); dr = ImageDraw.Draw(img)
    P = (np.c_[m.vertices @ x, m.vertices @ y] - mn) * 1000 / res + 20
    for t in P[m.faces]: dr.polygon([tuple(p) for p in t], fill=1)
    return np.array(img).astype(bool)
def silhouettes(a, b, res=0.1):
    out = {}
    for nm, d in VIEWS.items():
        x, y = basis(d)
        uv = np.vstack([np.c_[a.vertices @ x, a.vertices @ y], np.c_[b.vertices @ x, b.vertices @ y]])
        mn = uv.min(0); size = tuple(int(v) for v in np.ceil((uv.max(0) - mn) * 1000 / res) + 40)
        ma, mb = mask(a, x, y, mn, res, size), mask(b, x, y, mn, res, size)
        iou = (ma & mb).sum() / max((ma | mb).sum(), 1)
        da = ndimage.distance_transform_edt(~ma) * res; db = ndimage.distance_transform_edt(~mb) * res
        out[nm] = (iou, max(da[mb].max(), db[ma].max()))
    return out
def topo(m):
    e = np.sort(m.faces[:, [0, 1, 1, 2, 2, 0]].reshape(-1, 2), 1); u, c = np.unique(e, axis=0, return_counts=True)
    T = m.vertices[m.faces]; L = np.linalg.norm(T[:, [1, 2, 0]] - T, axis=2)
    area = m.area_faces; alt = 2 * area / np.maximum(L.max(1), 1e-12)
    thin = (L.max(1) / np.maximum(alt, 1e-12)) > 10
    ms = pymeshlab.MeshSet(); ms.add_mesh(pymeshlab.Mesh(m.vertices, m.faces))
    ms.compute_selection_by_self_intersections_per_face(); si = ms.current_mesh().selected_face_number()
    return dict(closed=bool(m.is_watertight), boundary=int((c == 1).sum()), nonmanifold=int((c > 2).sum()),
                euler=int(m.euler_number), thin_pct=float(thin.mean() * 100), self_intersect=int(si))
def gate(pid, lv, m, src, target=None):
    p95, mx = two_way(m, src); mk = MARKS[lv]; t = topo(m); s = topo(src)
    lms = LM.get(pid, []); lmd = 0.0; worst = None
    for lid, p in lms:
        d = dist_to(m, p[None])[0] - dist_to(src, p[None])[0]
        if abs(d) > lmd: lmd, worst = abs(d), lid
    sil = silhouettes(m, src); ov = min(v[0] for v in sil.values()); off_px = max(v[1] for v in sil.values()) * PX_PER_MM
    ok = {'distance': p95 <= mk[0] and mx <= mk[1],
          'landmarks': mk[2] is None or lmd <= mk[2],
          'overlap': ov >= mk[3], 'offset': off_px <= mk[4] + 1e-9,
          'topology': t['closed'] and t['nonmanifold'] == 0 and t['euler'] == s['euler'] and t['thin_pct'] < 1 and t['self_intersect'] == 0,
          'triangles': target is None or abs(len(m.faces) / target - 1) <= 0.10}
    line = (f"{'PASS' if all(ok.values()) else 'FAIL'} {pid} L{lv}: tris {len(m.faces)}"
            f"{'' if target is None else f' (target {target})'} | dist p95 {p95:.2f} max {mx:.2f} mm | landmarks {len(lms)} worst {lmd:.2f} mm"
            f" | overlap min {ov:.3f} | offset {off_px:.1f} px | closed {t['closed']} nonmanifold {t['nonmanifold']} euler {t['euler']}/{s['euler']}"
            f" thin {t['thin_pct']:.2f}% selfx {t['self_intersect']} | failed: {','.join(k for k, v in ok.items() if not v) or '-'}")
    return line, dict(part=pid, level=lv, tris=len(m.faces), target=target, p95=p95, max=mx, landmark_worst=lmd, landmark_worst_id=worst,
                      overlap=ov, offset_px=off_px, views={k: [float(a), float(b)] for k, (a, b) in sil.items()}, topo=t, ok={k: bool(v) for k, v in ok.items()})
if __name__ == '__main__':
    res = []
    if '--live' in sys.argv:
        import glbio
        for lvname, lv in (('medium', 2), ('low', 3)):
            _, P = glbio.read_glb(f'/home/user/repo/models/lower_limb/lower_limb_{lvname}.glb')
            for pid in ('femur_r', 'hip_bone_r'):
                m = trimesh.Trimesh(P[pid]['POSITION'].astype(float), P[pid]['indices'].reshape(-1, 3), process=True)
                line, r = gate(pid, lv, m, source(pid)); print('LIVE ' + lvname + ' (marks of L%d) ' % lv + line, flush=True); r['live'] = lvname; res.append(r)
        json.dump(res, open('out/gates_live.json', 'w'), indent=1); sys.exit()
    for pid in (sys.argv[1:] or list(TARGETS)):
        src = source(pid)
        for lv in range(4):
            z = np.load(f'out/{pid}_L{lv}.npz'); m = trimesh.Trimesh(z['V'], z['F'], process=True)
            line, r = gate(pid, lv, m, src, TARGETS[pid][lv]); print(line, flush=True); res.append(r)
    json.dump(res, open('out/gates.json', 'w'), indent=1)
