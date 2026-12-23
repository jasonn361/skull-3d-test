"""Leg extras (2026-12-17): where the femur's spiral line, the obturator crest, the fibular trochlea and the nutrient
foramina of the femur, tibia and fibula lie on the leg's own meshes. Reads models/lower_limb/*.glb and the leg's
landmark regions; returns per item: part, kind, raw points (lines) or centre (areas). Model frame: +y up, +z front,
the right leg (its outer side is -x)."""
import json, os, sys
import numpy as np
import trimesh
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'pelvis'))
from geom import decode_runs, shortest_path, nearest_vertex, smooth_polyline, snap_and_lift  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
LEVELS = ('full', 'medium', 'low')
PARTS = ('femur_r', 'hip_bone_r', 'tibia_r', 'fibula_r', 'calcaneus_r')


def load():
    out = {}
    for lv in LEVELS:
        scene = trimesh.load(os.path.join(ROOT, f'models/lower_limb/lower_limb_{lv}.glb'), process=False)
        out[lv] = {}
        for name in PARTS:
            g = scene.geometry[name]
            out[lv][name] = {'v': np.asarray(g.vertices, dtype=np.float64), 'f': np.asarray(g.faces, dtype=np.int64),
                             'n': np.asarray(g.vertex_normals, dtype=np.float64), 'mesh': g}
    return out


def marks():
    return json.load(open(os.path.join(ROOT, 'models/lower_limb/landmark_regions.json')))['marks']


def verts_of(mesh, packed):
    tri = decode_runs(packed['t'])
    return np.unique(mesh['f'][tri].ravel())


def unit(a):
    a = np.asarray(a, dtype=np.float64)
    return a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)


def spiral_line(M, K):
    """From the lower end of the intertrochanteric line, round the inner side below the lesser trochanter, to the top of
    the medial lip of the linea aspera."""
    m = M['full']['femur_r']
    itl = m['v'][verts_of(m, K['femur.intertrochanteric_line']['full'])]
    start = itl[np.argmin(itl[:, 1])]
    lip = m['v'][verts_of(m, K['femur.linea_aspera_medial_lip']['full'])]
    end = lip[np.argmax(lip[:, 1])]
    # keep to the inner (medial, +x) side
    n = unit(m['n'])
    cost = 1.0 + 3.0 * np.clip(-n[:, 0], 0, 1)
    path = shortest_path(m, nearest_vertex(m, start), nearest_vertex(m, end), cost)
    return m['v'][path]


def obturator_crest(M, K):
    """The sharp front-lower border of the superior pubic ramus, from the pubic tubercle to the acetabular notch."""
    m = M['full']['hip_bone_r']
    tub = m['v'][verts_of(m, K['hip_bone.pubic_tubercle']['full'])].mean(axis=0)
    notch = m['v'][verts_of(m, K['hip_bone.acetabular_notch']['full'])]
    end = notch[np.argmax(notch[:, 2])]   # the notch's front end
    n = unit(m['n'])
    d = unit([0, -1, 1])
    cost = 1.0 + 6.0 * (1 - np.clip(n @ d, 0, 1)) ** 2
    path = shortest_path(m, nearest_vertex(m, tub), nearest_vertex(m, end), cost)
    return m['v'][path]


def fibular_trochlea(M):
    """A small ridge on the calcaneus's outer surface about a finger's breadth below the tip of the lateral malleolus and a
    little in front of it: the most outward point of the outer surface there (further on the front edge of the bone stands
    out as much)."""
    cal, fib = M['full']['calcaneus_r'], M['full']['fibula_r']
    tip = fib['v'][np.argmin(fib['v'][:, 1])]
    v, n = cal['v'], unit(cal['n'])
    ok = (n[:, 0] < -0.5) & (v[:, 1] < tip[1] - 0.006) & (v[:, 1] > tip[1] - 0.035) & (v[:, 2] > tip[2] - 0.01) & (v[:, 2] < tip[2] + 0.016)
    idx = np.nonzero(ok)[0]
    i = idx[np.argmin(v[idx, 0])]
    return v[i], n[i], tip


def shaft_point(m, y, facing, near=None):
    """The surface point at height y whose normal faces most along `facing` (or nearest `near` among those facing it)."""
    v, n = m['v'], unit(m['n'])
    band = np.nonzero(np.abs(v[:, 1] - y) < 0.006)[0]
    score = n[band] @ unit(facing)
    if near is not None:
        good = band[score > 0.3]
        return good[np.argmin(np.linalg.norm(v[good] - near, axis=1))]
    return band[np.argmax(score)]


def foramina(M, K):
    out = {}
    fem = M['full']['femur_r']
    la = fem['v'][verts_of(fem, K['femur.linea_aspera']['full'])]
    ylo, yhi = fem['v'][:, 1].min(), fem['v'][:, 1].max()
    y = ylo + 0.55 * (yhi - ylo)   # a little above the middle of the shaft, on the linea aspera
    c = la[np.abs(la[:, 1] - y) < 0.006].mean(axis=0)
    i = shaft_point(fem, y, [0, 0, -1], near=c)
    out['femur'] = ('femur_r', fem['v'][i], unit(fem['n'][i]))
    tib = M['full']['tibia_r']
    sol = tib['v'][verts_of(tib, K['tibia.soleal_line']['full'])]
    mid = sol[np.argsort(sol[:, 1])[len(sol) // 2]]   # just below the soleal line's middle, on the back
    i = shaft_point(tib, mid[1] - 0.015, [0, 0, -1], near=mid + np.array([0, -0.015, 0]))
    out['tibia'] = ('tibia_r', tib['v'][i], unit(tib['n'][i]))
    fib = M['full']['fibula_r']
    ylo, yhi = fib['v'][:, 1].min(), fib['v'][:, 1].max()
    i = shaft_point(fib, ylo + 0.5 * (yhi - ylo), [0.3, 0, -1])
    out['fibula'] = ('fibula_r', fib['v'][i], unit(fib['n'][i]))
    return out


def snapped(M, part, raw):
    out = {}
    pts = smooth_polyline(raw, step=0.0015, rounds=8)
    for lv in LEVELS:
        out[lv], _ = snap_and_lift(M[lv][part], pts, 0.0)
    return out
