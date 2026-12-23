"""Turn the surfaces that were built inside out.
A few source objects have faces wound the wrong way round (whole ligaments, single slips of a muscle, some faces
of a small sphincter). The viewer draws the back of a surface in a flat inside tone, so such a part, or a patch of
it, had no light and shade; its normals pointed inwards too, and with them the pins of its landmarks.
For every soft-tissue model, at every level, this finds the pieces that face inwards and turns them:
  - faces that share an edge are first made to agree with each other (both copies of a doubled face are turned alike)
  - a closed piece then faces outwards when its volume is positive; an open one when its front sees more sky than its
    back (rays, the part alone)
  - only the order of a triangle's corners changes: triangles and points keep their numbers, so the painted landmark
    areas stay as they are
  - NORMAL, _SNORMAL, _AUX.x/.w and the grey of COLOR_0 are baked again as tools/muscles/bake.py does (the tendon
    mark in COLOR_0's alpha stays), and the landmark pins and name spots of the part take the new normal of their point
Pieces whose two faces cross here and there (thin sheets on the light and medium levels) are not touched: the shader
lights the back of soft tissue like its front (js/cel-material.js uBackLit).
Run after any rebuild of a soft-tissue layer: /tmp/v/bin/python -I tools/outward/turn.py [region ...] [--check]
(needs numpy, scipy, trimesh, embreex; --check writes nothing and exits 1 when something still faces inwards)"""
import glob, itertools, json, os, re, sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'trunk_muscles'))
from intersections import read_glb, parts_of, write_glb, bake_module, load_scene_parts  # noqa: E402

LEVELS = ('full', 'medium', 'low')
KINDS = ('muscles', 'ligaments', 'nerves', 'vessels', 'organs', 'cartilages')
MIN_MM2, MIN_SHARE = 1.0, 0.004      # a patch below either (mm2, share of its part) is left as it is
B = bake_module()
_page = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()      # holds the registry of the regions
BONES = {r['id']: r['layer_of'] for r in json.loads(re.search(r'var REG = (\{.*?\}); // registry', _page).group(1))['regions'] if r.get('layer_of')}
SIDES = np.array([d for d in itertools.product((-1, 0, 1), repeat=3) if any(d)], float); SIDES /= np.linalg.norm(SIDES, axis=1)[:, None]


def regions():
    """the soft-tissue folders and the name their models have: models/<member region>/<muscles, organs, ...>_{level}.glb"""
    out = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'models', '*', 'manifest.json'))):
        r = os.path.basename(os.path.dirname(p))
        out += [(r, stem) for stem in KINDS if os.path.exists(os.path.join(ROOT, 'models', r, stem + '_full.glb'))]
    return out


def weld(p, f):
    _, inv = np.unique(np.round(p, 6), axis=0, return_inverse=True)
    return inv.ravel()[f]


def agree(g):
    """per face: its patch (faces joined over edges that exactly two faces share) and +1 / -1 against the patch's first
    face; the two copies of a doubled face count as one"""
    key = np.sort(g, axis=1); _, rep, back = np.unique(key, axis=0, return_index=True, return_inverse=True); back = back.ravel()
    u = g[rep]; n = len(u); ok = (u[:, 0] != u[:, 1]) & (u[:, 1] != u[:, 2]) & (u[:, 2] != u[:, 0])
    e = np.vstack([u[:, [0, 1]], u[:, [1, 2]], u[:, [2, 0]]]); face = np.tile(np.arange(n), 3); up = np.where(e[:, 0] < e[:, 1], 1, -1)
    e = np.sort(e, axis=1); k = e[:, 0].astype(np.int64) * (int(g.max()) + 1) + e[:, 1]
    keep = ok[face]; k, face, up = k[keep], face[keep], up[keep]
    o = np.argsort(k, kind='stable'); k, face, up = k[o], face[o], up[o]
    first = np.r_[True, k[1:] != k[:-1]]; start = np.nonzero(first)[0]; count = np.diff(np.r_[start, len(k)])
    s = start[count == 2]; a, b = face[s], face[s + 1]; rel = np.where(up[s] == up[s + 1], -1, 1)   # one way = turned against each other
    open_edges = np.zeros(n); np.add.at(open_edges, face[start[count == 1]], 1)
    nc, lab = connected_components(coo_matrix((np.ones(len(a)), (a, b)), shape=(n, n)), directed=False)
    sign = np.zeros(n, int); nb = [[] for _ in range(n)]
    for x, y, r in zip(a.tolist(), b.tolist(), rel.tolist()):
        nb[x].append((y, r)); nb[y].append((x, r))
    clash = 0
    for i in range(n):
        if sign[i]:
            continue
        sign[i] = 1; todo = [i]
        while todo:
            x = todo.pop()
            for y, r in nb[x]:
                if not sign[y]:
                    sign[y] = sign[x] * r; todo.append(y)
                elif sign[y] != sign[x] * r:
                    clash += 1
    # every copy of a doubled face against its representative
    even = np.array([tuple(x) in {(r[0], r[1], r[2]), (r[1], r[2], r[0]), (r[2], r[0], r[1])} for x, r in zip(g, u[back])])
    return lab[back], sign[back] * np.where(even, 1, -1), open_edges, back, clash


def inward(p, f):
    """per face: True where it has to be turned to face outwards"""
    g = weld(p, f); v = p[f]
    patch, sign, open_edges, back, clash = agree(g)
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); area = np.linalg.norm(n, axis=1) / 2
    turn = np.zeros(len(f), bool); total = area.sum() * 1e6; scene = None
    for i in np.unique(patch):
        m = patch == i; q = v[m] - v[m].reshape(-1, 3).mean(0)
        vol = (np.einsum('ij,ij->i', q[:, 0], np.cross(q[:, 1], q[:, 2])) * sign[m]).sum() / 6
        size = area[m].sum(); thick = abs(vol) / max(size, 1e-12)
        if open_edges[np.unique(back[m])].sum() == 0 and thick > 2e-5:
            out = 1 if vol > 0 else -1
        else:                                                   # an open sheet, or no thickness: which side sees more
            if scene is None:
                scene = B['make_scene'](p, f)
            idx = np.nonzero(m & (area > 0))[0]
            if not len(idx):
                continue
            idx = idx[np.argsort(-area[idx])[:400]]; c = v[idx].mean(1); d = n[idx] / (2 * area[idx])[:, None] * sign[idx][:, None]
            rot = np.zeros(len(idx)); see = lambda dirs: (B['ao'](scene, c, dirs, 0.05, rot) * area[idx]).sum() / area[idx].sum()   # noqa: E731
            a, b = see(d), see(-d)
            if abs(a - b) < 0.1:                                # both sides open (a single sheet): as it was built
                out = 1 if (sign[m] * area[m]).sum() >= 0 else -1
            else:
                out = 1 if a > b else -1
        t = m & (sign * out < 0)
        mm2 = area[t].sum() * 1e6
        if mm2 >= MIN_MM2 and mm2 >= MIN_SHARE * total:
            turn |= t
    return turn, float(area[turn].sum() * 1e6), float(total), clash


def back_seen(p, f, grid=48):
    """of all that shows of the part alone, looked at from 26 sides: the share that is a back face"""
    v = p[f]; n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]); ok = np.linalg.norm(n, axis=1) > 1e-14; v, n = v[ok], n[ok]
    scene = B['rtcs'].EmbreeScene(); B['TriangleMesh'](scene, np.ascontiguousarray(v, dtype=np.float32))
    lo, hi = p.min(0), p.max(0); c, R = (lo + hi) / 2, np.linalg.norm(hi - lo) / 2
    g = ((np.arange(grid) + 0.5) / grid * 2 - 1) * R; gx, gy = (a.ravel() for a in np.meshgrid(g, g)); hit = back = 0
    for s in SIDES:
        t = np.cross(s, [1.0, 0, 0] if abs(s[0]) < 0.9 else [0, 1.0, 0]); t /= np.linalg.norm(t); b = np.cross(s, t)
        o = (c - s * (R * 1.1 + 0.01) + gx[:, None] * t + gy[:, None] * b).astype(np.float32)
        i = scene.run(o, np.tile(s.astype(np.float32), (len(o), 1))); i = i[i >= 0]; hit += len(i); back += int((n[i] @ s > 0).sum())
    return back / max(hit, 1)


def bake(P, ids, r, level):
    """the shading values of the turned parts again (tools/muscles/bake.py: the region's own parts and its bones hide)"""
    vs, fs, off = [], [], 0
    for d in P.values():
        vs.append(d['POSITION'].astype(np.float64)); fs.append(d['indices'] + off); off += len(d['POSITION'])
    for bones in BONES[r]:
        v, f = load_scene_parts(os.path.join(ROOT, 'models', f'skull_{level}.glb' if bones == 'skull' else f'{bones}/{bones}_{level}.glb'))
        vs.append(v); fs.append(f + off); off += len(v)
    whole = B['make_scene'](np.concatenate(vs), np.concatenate(fs)); rng = np.random.default_rng(7)
    for pid in ids:
        d = P[pid]; v = d['POSITION'].astype(np.float64); f = d['indices']; nv = len(v)
        n, va = B['vertex_normals'](v, f); sn = B['shape_normals'](v, n, va); rot = rng.uniform(0, 2 * np.pi, nv); own = B['make_scene'](v, f)
        x = B['smooth_on_mesh'](B['ao'](whole, v, n, B['REACH_FINE'], rot), f, nv)
        w = B['smooth_on_mesh'](B['ao'](own, v, n, B['REACH_FINE'], rot), f, nv)
        g = B['smooth_on_mesh'](B['ao'](own, v, n, B['REACH_COLOR'], rot), f, nv)
        aux = d['_AUX'].astype(np.float64); aux[:, 0] = np.minimum(x, w).clip(0, 1); aux[:, 3] = w.clip(0, 1)
        col = d['COLOR_0'].copy(); top = np.iinfo(col.dtype).max if col.dtype.kind == 'u' else 1.0
        col[:, :3] = (np.round((0.2 + 0.8 * g.clip(0, 1)) * top) if col.dtype.kind == 'u' else 0.2 + 0.8 * g.clip(0, 1))[:, None]
        d['NORMAL'], d['_SNORMAL'], d['_AUX'], d['COLOR_0'] = n, sn, aux, col


def main():
    check = '--check' in sys.argv; want = [a for a in sys.argv[1:] if not a.startswith('-')]; left = 0
    for r, stem in regions():
        if want and r not in want:
            continue
        folder = os.path.join(ROOT, 'models', r); turned = {}
        for level in LEVELS:
            path = os.path.join(folder, f'{stem}_{level}.glb'); j, b = read_glb(path); P = parts_of(j, b); ids = []
            for pid, d in P.items():
                if 'NORMAL' not in d or '_AUX' not in d:
                    continue
                turn, mm2, total, clash = inward(d['POSITION'].astype(np.float64), d['indices'])
                if not turn.any():
                    continue
                f = d['indices'].copy(); f[turn] = f[turn][:, [0, 2, 1]]; p = d['POSITION'].astype(np.float64)
                was, now = back_seen(p, d['indices']), back_seen(p, f)
                if now > was - 0.002:                       # turning it shows no less of its inside: left as it is
                    continue
                print(f'{r} {level} {pid}: {int(turn.sum())} of {len(turn)} triangles face inwards ({mm2:.0f} of {total:.0f} mm2); of what shows, inside {was:.1%} -> {now:.1%}' + (f' (edges that cannot agree: {clash})' if clash else ''))
                d['indices'] = f; ids.append(pid)
            left += len(ids)
            if ids and not check:
                bake(P, ids, r, level); write_glb(path, j, b, {pid: P[pid] for pid in ids})
                if level == 'full':
                    turned = {pid: P[pid] for pid in ids}
        if turned:
            pins(folder, turned)
    if check:
        print('parts that face inwards:', left); sys.exit(1 if left else 0)


def pins(folder, turned):
    """landmark pins (landmarks.json p, n) and name spots (landmark_regions.json a) sit on a point of the full level and
    carry its normal: those of the turned parts take the new one. Only these numbers change in the files."""
    lp, rp = os.path.join(folder, 'landmarks.json'), os.path.join(folder, 'landmark_regions.json')
    if not os.path.exists(lp):
        return
    raw = open(lp, encoding='utf-8').read(); marks = json.loads(raw)['landmarks']; part = {x['id']: x['part'] for x in marks}
    tree = {pid: cKDTree(d['POSITION']) for pid, d in turned.items()}

    def new(pid, p, n):
        """the surface's normal at the point when the stored one points the other way, else None"""
        dist, i = tree[pid].query(p); q = turned[pid]['NORMAL'][i] / np.linalg.norm(turned[pid]['NORMAL'][i])
        if dist > 0.0005 or np.dot(q, n) >= 0:              # (off the surface: a pin that was placed by hand)
            return None
        return [round(float(x), 3) for x in q]

    def swap(text, start, key, old, now):
        """the first list of numbers `old` after `key`, itself after `start`, becomes `now`"""
        i = text.index(key, text.index(start)); m = re.compile(r',\s*'.join(re.escape(json.dumps(x)) for x in old)).search(text, i)
        gap = ', ' if ', ' in m.group(0) else ','
        return text[:m.start()] + gap.join(json.dumps(x) for x in now) + text[m.end():]
    n_ = m_ = 0; out = raw
    for x in marks:
        q = new(x['part'], x['p'], x['n']) if x['part'] in turned and 'p' in x and 'n' in x else None
        if q:
            print('   pin', x['id'], x['n'], '->', q); out = swap(out, json.dumps(x['id'], ensure_ascii=False), '"n"', x['n'], q); n_ += 1
    if n_:
        json.loads(out); open(lp, 'w', encoding='utf-8').write(out)
    if os.path.exists(rp):
        raw = out = open(rp, encoding='utf-8').read()
        for mid, mark in json.loads(raw)['marks'].items():
            pid = mid.split('@', 1)[1] if '@' in mid else part.get(mid)
            for a in (mark.get('a') or []) if pid in turned else []:
                q = new(pid, a[:3], a[3:6])
                if q:
                    out = swap(out, json.dumps(mid, ensure_ascii=False) + ':', '"a"', a, a[:3] + q + a[6:]); m_ += 1
        if m_:
            json.loads(out); open(rp, 'w', encoding='utf-8').write(out)
    print('   pins turned', n_, 'name spots turned', m_)


if __name__ == '__main__':
    main()
