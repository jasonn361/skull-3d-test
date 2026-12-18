"""Detailed ethmoid, step 0b: close a contact the fit left open (a real joint):
  the lower end of each uncinate process reaches the ethmoidal process (upper border) of the inferior nasal concha
     (the fit left 4.7 / 5.3 mm).
Only the plate / the uncinate process moves (smooth Gaussian falloff from the moved border, zero at the edge of the
structure), every other vertex stays where the fit put it; the triangle list is unchanged.
In:  data/ethmoid_fitted.npz, data/regions_full.npz, the current models/skull_full.glb (neighbours)
Not done: stretching the perpendicular plate forward to the nasal bones (7 mm; the frontal nasal spine 3 mm).
Tried: it grows a horn-like spike and drags the plate, so the plate stays as fitted (the old block had the same gap:
this skull's nasal bones sit far forward).
Out: data/ethmoid_final.npz + printed report (moves, gaps after, worst overlap)
Run: python3 -I tools/ethmoid_model/contacts.py"""
import os, sys, json
import numpy as np, trimesh
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'baked_lines'))
from glbio import read_glb  # noqa
D = os.path.join(HERE, 'data')
fit = np.load(os.path.join(D, 'ethmoid_fitted.npz')); V0 = fit['V'].astype(np.float64); F = fit['F'].astype(np.int64)
R = np.load(os.path.join(D, 'regions_full.npz'))
_, P = read_glb(os.path.join(ROOT, 'models/skull_full.glb'))
mesh = lambda k: trimesh.Trimesh(P[k]['POSITION'].astype(np.float64), P[k]['indices'].reshape(-1, 3), process=False)
GAP = 0.0001   # leave 0.1 mm (touching, not overlapping)


def verts_of(*names):
    return np.unique(np.concatenate([F[R[n]].ravel() for n in names]))


def move(V, S, H, dH, sigma, edge_mm=2.0):
    """move set S: each vertex takes the Gaussian-weighted (by distance to the handles H) average of the handles'
    displacements dH, times a falloff exp(-d^2/2sigma^2) of its distance d to the nearest handle; vertices of S near the
    rest of the bone (within edge_mm of a vertex outside S) are held back so nothing tears"""
    V = V.copy(); Sv = V[S]
    d, i = cKDTree(V[H]).query(Sv, k=min(8, len(H)))
    w = np.exp(-d ** 2 / (2 * (0.0015) ** 2)) + 1e-12
    disp = (dH[i] * w[..., None]).sum(1) / w.sum(1)[:, None]
    fall = np.exp(-d[:, 0] ** 2 / (2 * sigma ** 2))
    rest = np.setdiff1d(np.arange(len(V)), S)
    de, _ = cKDTree(V[rest]).query(Sv)
    hold = np.clip(de / (edge_mm / 1000), 0, 1)
    hold[np.isin(S, H)] = 1.0   # the handles themselves go all the way
    V[S] = Sv + disp * (fall * hold)[:, None]
    return V


def ray_hits(targets, o, d, reach):
    best = np.full(len(o), np.inf)
    for t in targets:
        loc, ri, _ = t.ray.intersects_location(o, d, multiple_hits=False)
        if len(ri):
            dist = np.linalg.norm(loc - o[ri], axis=1)
            best[ri] = np.minimum(best[ri], dist)
    best[best > reach] = np.inf
    return best


V = V0.copy(); rep = {}
# 2. uncinate process tip -> upper border of the inferior nasal concha
for s in 'lr':
    S = verts_of(f'uncinate_process_{s}')
    con = mesh(f'inferior_nasal_concha_{s}')
    tip_y = V[S, 1].min()
    H = S[V[S, 1] < tip_y + 0.0012]
    q, dd, _ = trimesh.proximity.closest_point(con, V[H])
    k = np.argmin(dd)
    shift = (q[k] - V[H[k]]) * (1 - GAP / max(dd[k], 1e-9))
    dH = np.tile(shift, (len(H), 1))
    before = float(dd.min())
    V = move(V, S, H, dH, sigma=0.005, edge_mm=1.5)
    rep[f'uncinate_{s}'] = {'gap_before_mm': round(before * 1000, 2), 'shift_mm': round(float(np.linalg.norm(shift) * 1000), 2)}

# report: gaps and overlaps after
em = trimesh.Trimesh(V, F, process=False)
for k in ['frontal_bone', 'nasal_bone_l', 'nasal_bone_r', 'vomer', 'inferior_nasal_concha_l', 'inferior_nasal_concha_r', 'sphenoid_bone', 'maxilla_l', 'maxilla_r']:
    m = mesh(k)
    moved = np.nonzero(np.linalg.norm(V - V0, axis=1) > 1e-5)[0]
    _, d, _ = trimesh.proximity.closest_point(m, V[moved]) if len(moved) else (None, np.array([np.inf]), None)
    inside = m.contains(V[moved]) if (len(moved) and m.is_watertight) else np.zeros(len(moved), bool)
    rep['after_' + k] = {'gap_mm': round(float(d.min() * 1000), 2), 'moved_inside': int(inside.sum()), 'watertight': bool(m.is_watertight)}
print(json.dumps(rep, indent=1))
np.savez(os.path.join(D, 'ethmoid_final.npz'), V=V, F=F)
