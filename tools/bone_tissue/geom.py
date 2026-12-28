# Bone tissue region (brief 09, release 1c-A): small geometry kit for the code-made models.
# Every piece is a triangle mesh in metres: positions, normals, triangles. Shapes:
#   revolve()  a profile polygon in the (r, y) half-plane turned about the y axis over an angle (a bone cut open
#              lengthwise is the half turn 0..pi: its two flat cut faces lie in the plane z = 0, facing +z)
#   prism()    a flat shape (shapely polygon, holes allowed) given a thickness, placed by a frame
#   tube()     a round tube along a 3D polyline (vessels, fibres)
#   ellipsoid()
# write_glb() writes the region's file in the same form as the other regions' files (one node per part,
# extras.part_id, attributes POSITION, NORMAL, COLOR_0, _SNORMAL, _AUX, one buffer view per attribute).
import json
import math
import struct

import mapbox_earcut as earcut
import numpy as np
from shapely.geometry import Polygon, MultiPolygon
from shapely.geometry.polygon import orient


class Mesh:
    def __init__(self, pos=None, nrm=None, tri=None, pale=False, line=0.0):
        self.pos = np.zeros((0, 3)) if pos is None else np.asarray(pos, float)
        self.nrm = np.zeros((0, 3)) if nrm is None else np.asarray(nrm, float)
        self.tri = np.zeros((0, 3), np.int64) if tri is None else np.asarray(tri, np.int64)
        # which corners the app draws in its pale tone (js/cel-material.js: tendon, COLOR_0 alpha 0): every other ring of a disc
        self.pale = np.broadcast_to(np.asarray(pale, bool), (len(self.pos),)).copy()
        # drawn lines (a ring's fibres), one tone darker than the part whatever the light: 1 on a line, 0 halfway to the next one
        self.line = np.broadcast_to(np.asarray(line, float), (len(self.pos),)).copy()

    def add(self, other):
        n = len(self.pos)
        self.pos = np.vstack([self.pos, other.pos])
        self.nrm = np.vstack([self.nrm, other.nrm])
        self.tri = np.vstack([self.tri, other.tri + n])
        self.pale = np.concatenate([self.pale, other.pale])
        self.line = np.concatenate([self.line, other.line])
        return self

    def box(self):
        """The two corners of the box round it (round its triangles: what was cut away leaves points behind)."""
        p = self.pos[np.unique(self.tri)]
        return p.min(0), p.max(0)

    def transformed(self, m4):
        m4 = np.asarray(m4, float)
        p = self.pos @ m4[:3, :3].T + m4[:3, 3]
        nm = np.linalg.inv(m4[:3, :3]).T
        n = self.nrm @ nm.T
        n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
        out = Mesh(p, n, self.tri.copy(), self.pale, self.line)
        if np.linalg.det(m4[:3, :3]) < 0:
            out.tri = out.tri[:, [0, 2, 1]]
        return out

    def oriented(self):
        # each triangle turned so its face normal agrees with its corners' normals
        a, b, c = (self.pos[self.tri[:, k]] for k in range(3))
        fn = np.cross(b - a, c - a)
        vn = self.nrm[self.tri].sum(axis=1)
        flip = (fn * vn).sum(axis=1) < 0
        self.tri[flip] = self.tri[flip][:, [0, 2, 1]]
        keep = np.linalg.norm(fn, axis=1) > 1e-14
        self.tri = self.tri[keep]
        return self

    @property
    def triangles(self):
        return len(self.tri)


def merge(meshes):
    out = Mesh()
    for m in meshes:
        out.add(m)
    return out


def translate(x, y, z):
    m = np.eye(4)
    m[:3, 3] = [x, y, z]
    return m


def rot_y(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4)
    m[0, 0], m[0, 2], m[2, 0], m[2, 2] = c, s, -s, c
    return m


def rot_x(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4)
    m[1, 1], m[1, 2], m[2, 1], m[2, 2] = c, -s, s, c
    return m


def rot_z(a):
    c, s = math.cos(a), math.sin(a)
    m = np.eye(4)
    m[0, 0], m[0, 1], m[1, 0], m[1, 1] = c, -s, s, c
    return m


def scale(k):
    m = np.eye(4)
    m[0, 0] = m[1, 1] = m[2, 2] = k
    return m


# ------------------------------------------------------------------ flat shapes
def triangulate(poly):
    """poly: shapely Polygon (holes allowed). Returns (verts (n,2), tris (m,3))."""
    poly = orient(poly, 1.0)
    rings = [np.asarray(poly.exterior.coords)[:-1]] + [np.asarray(r.coords)[:-1] for r in poly.interiors]
    verts = np.vstack(rings)
    ends = np.cumsum([len(r) for r in rings]).astype(np.uint32)
    tri = earcut.triangulate_float64(verts, ends).reshape(-1, 3)
    return verts, tri


def polys_of(geom):
    if geom.is_empty:
        return []
    if isinstance(geom, Polygon):
        return [geom]
    if isinstance(geom, MultiPolygon):
        return list(geom.geoms)
    return [g for g in getattr(geom, 'geoms', []) if isinstance(g, Polygon)]


def _ring_normals(ring, smooth_deg):
    # ring: (n,2) CCW (outer) or CW (hole): outward normal of each edge = right-hand normal of the travel direction
    n = len(ring)
    d = np.roll(ring, -1, axis=0) - ring
    en = np.stack([d[:, 1], -d[:, 0]], axis=1)
    en /= np.linalg.norm(en, axis=1, keepdims=True) + 1e-15
    prev = np.roll(en, 1, axis=0)
    cosang = (prev * en).sum(axis=1)
    smooth = cosang > math.cos(math.radians(smooth_deg))
    avg = prev + en
    avg /= np.linalg.norm(avg, axis=1, keepdims=True) + 1e-15
    # per edge: normal at its start and at its end
    start = np.where(smooth[:, None], avg, en)
    end = np.where(np.roll(smooth, -1)[:, None], np.roll(avg, -1, axis=0), en)
    return en, start, end


def prism(shape, z0, z1, frame=None, smooth_deg=40, top=True, bottom=True, walls=True, outer=True):
    """shape: shapely (Multi)Polygon in the (u, v) plane; the solid runs from w = z0 to w = z1 (outer False: without the
    walls along its outer edge, which another surface closes).
    frame: 4x4 mapping (u, v, w) to model space (default: u = x, v = y, w = z)."""
    out = Mesh()
    for poly in polys_of(shape):
        poly = orient(poly, 1.0)
        verts, tris = triangulate(poly)
        nv = len(verts)
        if top:
            p = np.column_stack([verts, np.full(nv, z1)])
            out.add(Mesh(p, np.tile([0, 0, 1.0], (nv, 1)), tris))
        if bottom:
            p = np.column_stack([verts, np.full(nv, z0)])
            out.add(Mesh(p, np.tile([0, 0, -1.0], (nv, 1)), tris[:, [0, 2, 1]]))
        if walls:
            rings = [np.asarray(poly.exterior.coords)[:-1]] if outer else []
            for ring in rings + [np.asarray(r.coords)[:-1] for r in poly.interiors]:
                out.add(_wall(ring, z0, z1, smooth_deg))
    if frame is not None:
        out = out.transformed(frame)
    return out.oriented()


def plate(shape, z, thick):
    """shape as in prism: a field at the height z that is seen from both sides, its back so much lower. The normals of the back
    point outward along the field: the app draws the outline of a picked part by pushing its back faces out along their normals,
    so the line goes all round the field."""
    out = Mesh()
    for poly in polys_of(shape):
        poly = orient(poly, 1.0)
        verts, tris = triangulate(poly)
        out.add(Mesh(np.column_stack([verts, np.full(len(verts), z)]), np.tile([0, 0, 1.0], (len(verts), 1)), tris))
        n = np.vstack([_ring_normals(np.asarray(r.coords)[:-1], 180)[1] for r in (poly.exterior, *poly.interiors)])
        n = np.column_stack([n, np.full(len(n), -0.3)])
        out.add(Mesh(np.column_stack([verts, np.full(len(verts), z - thick)]), n / np.linalg.norm(n, axis=1, keepdims=True), tris[:, [0, 2, 1]]))
    return out.oriented()


def _wall(ring, z0, z1, smooth_deg):
    n = len(ring)
    en, ns, ne = _ring_normals(ring, smooth_deg)
    a = ring
    b = np.roll(ring, -1, axis=0)
    pos = np.zeros((n * 4, 3))
    nrm = np.zeros((n * 4, 3))
    pos[0::4] = np.column_stack([a, np.full(n, z0)])
    pos[1::4] = np.column_stack([b, np.full(n, z0)])
    pos[2::4] = np.column_stack([b, np.full(n, z1)])
    pos[3::4] = np.column_stack([a, np.full(n, z1)])
    nrm[0::4, :2] = ns
    nrm[3::4, :2] = ns
    nrm[1::4, :2] = ne
    nrm[2::4, :2] = ne
    base = np.arange(n) * 4
    tri = np.vstack([np.stack([base, base + 1, base + 2], 1), np.stack([base, base + 2, base + 3], 1)])
    return Mesh(pos, nrm, tri)


# ------------------------------------------------------------------ turned shapes
def revolve(profile, th0=0.0, th1=math.pi, nseg=48, smooth_deg=35, caps=True, cap_shape=None):
    """profile: shapely Polygon in the (r, y) half-plane, r >= 0. Turned about the y axis from th0 to th1;
    a point (r, y) at angle th lies at (r cos th, y, -r sin th). caps: the flat ends at th0 and th1 (a
    half turn puts both in the plane z = 0); cap_shape: another polygon to use for the caps (holes)."""
    out = Mesh()
    ths = np.linspace(th0, th1, nseg + 1)
    ct, st = np.cos(ths), np.sin(ths)
    for poly in polys_of(profile):
        poly = orient(poly, 1.0)
        rings = [np.asarray(poly.exterior.coords)[:-1]] + [np.asarray(r.coords)[:-1] for r in poly.interiors]
        for ring in rings:
            en, ns, ne = _ring_normals(ring, smooth_deg)
            b = np.roll(ring, -1, axis=0)
            for i in range(len(ring)):
                r0, y0 = ring[i]
                r1, y1 = b[i]
                if r0 < 1e-7 and r1 < 1e-7:
                    continue  # on the axis
                k = nseg + 1
                pos = np.zeros((2 * k, 3))
                nrm = np.zeros((2 * k, 3))
                pos[:k] = np.column_stack([r0 * ct, np.full(k, y0), -r0 * st])
                pos[k:] = np.column_stack([r1 * ct, np.full(k, y1), -r1 * st])
                nrm[:k] = np.column_stack([ns[i, 0] * ct, np.full(k, ns[i, 1]), -ns[i, 0] * st])
                nrm[k:] = np.column_stack([ne[i, 0] * ct, np.full(k, ne[i, 1]), -ne[i, 0] * st])
                j = np.arange(nseg)
                tri = np.vstack([np.stack([j, j + 1, k + j + 1], 1), np.stack([j, k + j + 1, k + j], 1)])
                out.add(Mesh(pos, nrm, tri))
    if caps:
        shape = cap_shape if cap_shape is not None else profile
        for th in (th0, th1):
            for poly in polys_of(shape):
                verts, tris = triangulate(poly)
                p = np.column_stack([verts[:, 0] * math.cos(th), verts[:, 1], -verts[:, 0] * math.sin(th)])
                # outward: away from the turned body
                tdir = np.array([-math.sin(th), 0, -math.cos(th)])
                nrm = -tdir if th == th0 else tdir
                out.add(Mesh(p, np.tile(nrm, (len(p), 1)), tris))
    return out.oriented()


def cut_face(shape, z0, z1, mirror=True, smooth_deg=40):
    """A slab of a profile's cut face: shape in the (r, y) half-plane, laid in the plane z on both sides of
    the axis (x = r and x = -r) as a half turn shows it, from z = z0 (behind) to z = z1."""
    parts = [prism(shape, z0, z1, smooth_deg=smooth_deg)]
    if mirror:
        parts.append(prism(shape, z0, z1, frame=np.diag([-1.0, 1, 1, 1]), smooth_deg=smooth_deg))
    return merge(parts).oriented()


# ------------------------------------------------------------------ tubes and blobs
def tube(points, radius, nsides=10, caps=True):
    pts = np.asarray(points, float)
    if np.isscalar(radius):
        radius = np.full(len(pts), radius)
    radius = np.asarray(radius, float)
    t = np.gradient(pts, axis=0)
    t /= np.linalg.norm(t, axis=1, keepdims=True) + 1e-15
    ref = np.array([0, 0, 1.0]) if abs(t[0][2]) < 0.9 else np.array([1.0, 0, 0])
    nvec = np.cross(t[0], ref)
    nvec /= np.linalg.norm(nvec)
    frames = []
    for i in range(len(pts)):
        nvec = nvec - t[i] * (nvec @ t[i])
        nvec /= np.linalg.norm(nvec) + 1e-15
        frames.append((nvec.copy(), np.cross(t[i], nvec)))
    ang = np.linspace(0, 2 * math.pi, nsides, endpoint=False)
    pos, nrm = [], []
    for i, (u, v) in enumerate(frames):
        for a in ang:
            d = u * math.cos(a) + v * math.sin(a)
            pos.append(pts[i] + d * radius[i])
            nrm.append(d)
    tri = []
    for i in range(len(pts) - 1):
        for j in range(nsides):
            a0, a1 = i * nsides + j, i * nsides + (j + 1) % nsides
            b0, b1 = a0 + nsides, a1 + nsides
            tri += [[a0, a1, b1], [a0, b1, b0]]
    m = Mesh(np.array(pos), np.array(nrm), np.array(tri))
    if caps:
        for end, sgn in ((0, -1), (len(pts) - 1, 1)):
            c = len(m.pos)
            ring = np.array(pos[end * nsides:(end + 1) * nsides])
            p = np.vstack([ring, pts[end]])
            n = np.tile(t[end] * sgn, (nsides + 1, 1))
            tr = [[nsides, j, (j + 1) % nsides] for j in range(nsides)]
            m.add(Mesh(p, n, np.array(tr)))
    return m.oriented()


def ellipsoid(center, radii, nu=16, nv=10, frame=None):
    u = np.linspace(0, 2 * math.pi, nu, endpoint=False)
    v = np.linspace(0, math.pi, nv + 1)
    pos, nrm = [], []
    for vv in v:
        for uu in u:
            d = np.array([math.sin(vv) * math.cos(uu), math.cos(vv), math.sin(vv) * math.sin(uu)])
            pos.append(d * radii)
            n = d / np.asarray(radii)
            nrm.append(n / (np.linalg.norm(n) + 1e-15))
    tri = []
    for i in range(nv):
        for j in range(nu):
            a0, a1 = i * nu + j, i * nu + (j + 1) % nu
            tri += [[a0, a1 + nu, a1], [a0, a0 + nu, a1 + nu]]
    m = Mesh(np.array(pos), np.array(nrm), np.array(tri))
    if frame is not None:
        m = m.transformed(frame)
    m.pos += np.asarray(center)
    return m.oriented()


def weld(m, tol=1e-7):
    # joins corners with the same place and normal (smaller files; flat creases stay apart)
    used = np.unique(m.tri.reshape(-1))
    remap = np.full(len(m.pos), -1)
    remap[used] = np.arange(len(used))
    m = Mesh(m.pos[used], m.nrm[used], remap[m.tri], m.pale[used], m.line[used])
    key = np.round(np.hstack([m.pos / tol, m.nrm * 1000] + ([m.pale[:, None], m.line[:, None]] if m.pale.any() or m.line.any() else [])))
    _, first, inv = np.unique(key, axis=0, return_index=True, return_inverse=True)
    inv = inv.reshape(-1)
    return Mesh(m.pos[first], m.nrm[first], inv[m.tri], m.pale[first], m.line[first])


# ------------------------------------------------------------------ file
# what a drawn line writes: the app draws pale where COLOR_0's alpha is under 0.5 and one tone darker where _AUX's y is under
# 0.72 (a hollow), so with these two a line is as broad in both: a good fifth of the way to the middle between two lines
LINE_ALPHA, LINE_AUX = 0.64, 0.64


def write_glb(path, parts, copyright_text):
    """parts: list of (id, Mesh). Writes one node per part with extras.part_id and the region attributes."""
    blobs = []
    views = []
    accessors = []
    meshes = []
    nodes = []
    offset = 0

    def view(data, target):
        nonlocal offset
        pad = (-offset) % 4
        if pad:
            blobs.append(b'\0' * pad)
            offset += pad
        stride = None
        blobs.append(data)
        v = {'buffer': 0, 'byteOffset': offset, 'byteLength': len(data), 'target': target}
        offset += len(data)
        views.append(v)
        return len(views) - 1

    for pid, m in parts:
        m = weld(m)
        n = len(m.pos)
        pos = m.pos.astype(np.float32)
        nrm = (m.nrm / (np.linalg.norm(m.nrm, axis=1, keepdims=True) + 1e-15)).astype(np.float32)
        attrs = {}
        v = view(pos.tobytes(), 34962)
        views[v]['byteStride'] = 12
        accessors.append({'bufferView': v, 'componentType': 5126, 'count': n, 'type': 'VEC3',
                          'min': pos.min(0).tolist(), 'max': pos.max(0).tolist()})
        attrs['POSITION'] = len(accessors) - 1
        v = view(nrm.tobytes(), 34962)
        views[v]['byteStride'] = 12
        accessors.append({'bufferView': v, 'componentType': 5126, 'count': n, 'type': 'VEC3'})
        attrs['NORMAL'] = len(accessors) - 1
        attrs['_SNORMAL'] = attrs['NORMAL']        # the shape normal is the surface normal here: stored once
        # COLOR_0 and _AUX are 1 everywhere in a code-made piece: one 8-bit accessor serves both (but for pale corners and lines)
        tone, dark = np.full((n, 4), 255, np.uint8), np.full((n, 4), 255, np.uint8)
        tone[m.pale, 3] = np.round(255 * LINE_ALPHA * m.line[m.pale])
        dark[:, 1] = np.round(255 * (1 - (1 - LINE_AUX) * m.line))
        for names, c in ((('COLOR_0',), tone), (('_AUX',), dark)) if m.pale.any() or m.line.any() else ((('COLOR_0', '_AUX'), tone),):
            v = view(c.tobytes(), 34962)
            views[v]['byteStride'] = 4
            accessors.append({'bufferView': v, 'componentType': 5121, 'count': n, 'type': 'VEC4', 'normalized': True})
            attrs.update({k: len(accessors) - 1 for k in names})
        idx = m.tri.reshape(-1)
        if n < 65536:
            data, ct = idx.astype(np.uint16).tobytes(), 5123
        else:
            data, ct = idx.astype(np.uint32).tobytes(), 5125
        v = view(data, 34963)
        accessors.append({'bufferView': v, 'componentType': ct, 'count': len(idx), 'type': 'SCALAR'})
        meshes.append({'name': pid, 'primitives': [{'attributes': attrs, 'indices': len(accessors) - 1, 'mode': 4, 'material': 0}]})
        nodes.append({'name': pid, 'mesh': len(meshes) - 1, 'extras': {'part_id': pid}})

    binary = b''.join(blobs)
    binary += b'\0' * ((-len(binary)) % 4)
    gltf = {'asset': {'version': '2.0', 'generator': 'tools/bone_tissue (code-made)', 'copyright': copyright_text},
            'scene': 0, 'scenes': [{'name': 'bone_tissue', 'nodes': list(range(len(nodes)))}],
            'nodes': nodes, 'meshes': meshes, 'materials': [{'name': 'bone', 'pbrMetallicRoughness': {}}],
            'accessors': accessors, 'bufferViews': views, 'buffers': [{'byteLength': len(binary)}]}
    js = json.dumps(gltf, separators=(',', ':')).encode()
    js += b' ' * ((-len(js)) % 4)
    out = struct.pack('<III', 0x46546C67, 2, 12 + 8 + len(js) + 8 + len(binary))
    out += struct.pack('<II', len(js), 0x4E4F534A) + js
    out += struct.pack('<II', len(binary), 0x004E4942) + binary
    with open(path, 'wb') as f:
        f.write(out)
    return len(out)
