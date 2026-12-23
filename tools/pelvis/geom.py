# Pelvis view, geometry helpers (2026-12-17): read the pelvis models, the home regions' landmark marks, and make
# new marks (painted regions and drawn curves) in the same packed form as js/regions.js and js/curves.js read.
import base64
import heapq
import json
import math
import os

import numpy as np
import trimesh

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..', '..'))
LEVELS = ['full', 'medium', 'low']


def load_meshes():
    out = {}
    for level in LEVELS:
        scene = trimesh.load(os.path.join(ROOT, f'models/pelvis/pelvis_{level}.glb'), process=False)
        out[level] = {}
        for name, g in scene.geometry.items():
            v = np.asarray(g.vertices, dtype=np.float64)
            f = np.asarray(g.faces, dtype=np.int64)
            n = np.asarray(g.vertex_normals, dtype=np.float64)
            out[level][name] = {'v': v, 'f': f, 'n': n, 'mesh': g}
    return out


# ---- the packed forms (js/regions.js decodeRuns / decodeBytes) ----
def decode_runs(runs):
    out, at = [], -1
    for i in range(0, len(runs), 2):
        at += runs[i] + 1
        for k in range(runs[i + 1] + 1):
            out.append(at + k)
        at += runs[i + 1]
    return out


def encode_runs(tris):
    tris = sorted(set(int(t) for t in tris))
    runs, prev, i = [], -1, 0
    while i < len(tris):
        start = tris[i]
        j = i
        while j + 1 < len(tris) and tris[j + 1] == tris[j] + 1:
            j += 1
        runs += [start - prev - 1, j - i]
        prev = tris[j]
        i = j + 1
    return runs


def encode_values(vals):
    b = bytes((int(round(max(-1.0, min(1.0, x)) * 127)) & 0xFF) for x in vals)
    return base64.b64encode(b).decode('ascii')


def decode_values(text):
    raw = base64.b64decode(text)
    return [((c + 128) % 256 - 128) / 127 for c in raw]


def region_from_field(mesh, f, soft_mm=1.2, span=False):
    """A painted region of one level: the triangles where the field f (metres, < 0 inside) is inside at a corner,
    with one value per used vertex (f / soft, clamped): the shader cuts the edge at zero.
    span: for a part whose triangles are wider than `soft` (a muscle drawn as a sheet, 6 to 20 mm). A clamped value puts the
    cut halfway along every edge it crosses, so a band a few mm wide gets teeth as long as the triangles. Here the values are
    divided by the largest the edge's own triangles reach, and the cut lies on the field's zero."""
    faces = mesh['f']
    inside = f < 0
    tri = np.nonzero(inside[faces].any(axis=1))[0]
    if not len(tri):
        return None
    verts = np.unique(faces[tri].ravel())
    soft = soft_mm / 1000.0
    if span:
        edge = faces[tri][(~inside[faces[tri]]).any(axis=1)]
        soft = max(soft, float(np.abs(f[edge]).max())) if len(edge) else soft
    vals = np.clip(f[verts] / soft, -1, 1)
    return {'t': encode_runs(tri.tolist()), 'g': encode_values(vals.tolist())}


def region_area_mm2(mesh, f):
    faces, v = mesh['f'], mesh['v']
    inside = (f[faces] < 0).all(axis=1)
    a = v[faces[:, 1]] - v[faces[:, 0]]
    b = v[faces[:, 2]] - v[faces[:, 0]]
    areas = 0.5 * np.linalg.norm(np.cross(a, b), axis=1)
    return float(areas[inside].sum() * 1e6)


def field_of_mark(mesh, packed):
    """The signed field (metres) of a stored region of one level: - inside its triangles' corners, + elsewhere."""
    faces = mesh['f']
    tri = decode_runs(packed['t'])
    verts = sorted(set(faces[tri].ravel().tolist()))
    vals = decode_values(packed['g'])
    f = np.full(len(mesh['v']), 0.002)
    for vid, g in zip(verts, vals):
        f[vid] = g * 0.0012
    return f


# ---- distances and paths on a mesh ----
def edges_of(mesh):
    faces = mesh['f']
    e = np.vstack([faces[:, [0, 1]], faces[:, [1, 2]], faces[:, [2, 0]]])
    e = np.sort(e, axis=1)
    e = np.unique(e, axis=0)
    return e


def shortest_path(mesh, start, goal, cost_of_vertex):
    """Dijkstra over mesh edges; an edge costs its length times the mean of its two vertices' weights."""
    v = mesh['v']
    if 'adj' not in mesh:
        adj = [[] for _ in range(len(v))]
        for a, b in edges_of(mesh):
            adj[a].append(b)
            adj[b].append(a)
        mesh['adj'] = adj
    adj = mesh['adj']
    dist = {start: 0.0}
    prev = {}
    heap = [(0.0, start)]
    while heap:
        d, u = heapq.heappop(heap)
        if u == goal:
            break
        if d > dist.get(u, math.inf):
            continue
        for w in adj[u]:
            nd = d + np.linalg.norm(v[u] - v[w]) * 0.5 * (cost_of_vertex[u] + cost_of_vertex[w])
            if nd < dist.get(w, math.inf):
                dist[w] = nd
                prev[w] = u
                heapq.heappush(heap, (nd, w))
    path = [goal]
    while path[-1] != start:
        path.append(prev[path[-1]])
    return path[::-1]


def nearest_vertex(mesh, p):
    return int(np.argmin(np.linalg.norm(mesh['v'] - np.asarray(p), axis=1)))


def smooth_polyline(pts, step=0.0015, rounds=6):
    pts = np.asarray(pts, dtype=np.float64)
    # resample by length
    seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    if s[-1] <= 0:
        return pts
    n = max(2, int(s[-1] / step) + 1)
    t = np.linspace(0, s[-1], n)
    out = np.vstack([np.interp(t, s, pts[:, k]) for k in range(3)]).T
    for _ in range(rounds):
        out[1:-1] = 0.25 * out[:-2] + 0.5 * out[1:-1] + 0.25 * out[2:]
    return out


def snap_and_lift(mesh, pts, lift=0.0004):
    """Each point to the nearest point of the surface, lifted along that face's normal (outward)."""
    m = mesh['mesh']
    closest, _, tri = trimesh.proximity.closest_point(m, pts)
    fn = np.asarray(m.face_normals)[tri]
    return closest + fn * lift, fn


def dist_to_polyline(points, poly):
    """Distance (metres) from each point to a polyline."""
    points = np.asarray(points)
    best = np.full(len(points), np.inf)
    for a, b in zip(poly[:-1], poly[1:]):
        ab = b - a
        L = float(ab @ ab)
        t = np.clip(((points - a) @ ab) / (L if L > 0 else 1), 0, 1)
        d = np.linalg.norm(points - (a + np.outer(t, ab)), axis=1)
        best = np.minimum(best, d)
    return best


def mirror_pts(pts):
    pts = np.array(pts, dtype=np.float64)
    pts[..., 0] = -pts[..., 0]
    return pts


def r5(x):
    return [round(float(a), 5) for a in x]
