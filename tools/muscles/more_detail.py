"""More of the source model's detail on the close-up (full) level of the muscle regions.
Person 2026-12-21 ("Smooth shading, our models"): with smooth shading the sculpted bellies, tendon bands and fibres
of the Z-Anatomy / BodyParts3D surfaces show, but the full level kept only about a tenth of the source triangles.
For every muscle part whose source object is known (tools/tendons/extract.py -> /tmp/tendons/source.npz) and still
matches the shipped part, the full level's surface becomes the source surface, simplified only above CAP triangles.
The medium and low levels (far views, big joined views) stay as they are.
Rebuilt for the new surface: NORMAL, _SNORMAL, _AUX, COLOR_0 (tools/muscles/bake.py's functions, the part alone);
landmark paint is carried over (nearest point of the old surface). Then run tools/tendons/apply.py REGION.
Run: /tmp/v/bin/python -I tools/muscles/more_detail.py [region ...]     (needs trimesh, scipy, fast-simplification)
Idempotent per part: a part already at its target size is left alone."""
import sys, os, json
import numpy as np
import trimesh
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(HERE, '..', 'trunk_muscles'))
import intersections as IX
from intersections import read_glb, parts_of, write_glb, field_of_mark, region_from_field

REGIONS = ['lower_limb_muscles', 'upper_limb_muscles', 'back_muscles', 'thorax_muscles', 'pelvic_muscles', 'head_muscles', 'neck_muscles']
REGION_MAX = int(os.environ.get('REGION_MAX', 150000))   # triangles of a region's full level: with its bones a single
                                                          # region's view stays under main.js FULL_PRELOAD_MAX (250,000)
CAP = 10 ** 9                                # triangles per part, set per region from REGION_MAX
MAX_OFF = 0.003                              # the shipped part must lie this close to the source (95th percentile)
SRC = np.load(os.environ.get('TENDON_SOURCE', '/tmp/tendons/source.npz'))


def target(pid):
    v, f = SRC[pid + '__v'], SRC[pid + '__f']
    m = trimesh.Trimesh(v, f, process=False); m.merge_vertices()
    m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
    if len(m.faces) > CAP:
        import fast_simplification
        v2, f2 = fast_simplification.simplify(np.asarray(m.vertices, dtype=np.float32), np.asarray(m.faces), target_count=CAP, agg=5)
        m = trimesh.Trimesh(v2.astype(np.float64), f2, process=False)
        m.update_faces(m.nondegenerate_faces()); m.remove_unreferenced_vertices()
    return np.asarray(m.vertices, dtype=np.float64), np.asarray(m.faces, dtype=np.int64), m


def main():
    regions = [a for a in sys.argv[1:] if not a.startswith('-')] or REGIONS
    B = IX.bake_module(); rng = np.random.default_rng(7)
    for region in regions:
        d0 = os.path.join(ROOT, 'models', region)
        path = os.path.join(d0, 'muscles_full.glb'); j, b = read_glb(path); P = parts_of(j, b)
        lr_path = os.path.join(d0, 'landmark_regions.json'); regs = json.load(open(lr_path, encoding='utf-8')) if os.path.exists(lr_path) else {'marks': {}}
        lm = json.load(open(os.path.join(d0, 'landmarks.json'), encoding='utf-8')) if os.path.exists(os.path.join(d0, 'landmarks.json')) else {'landmarks': []}
        part_of = {r['id']: r['part'] for r in lm['landmarks']}
        mark_part = lambda mid: mid.split('@', 1)[1] if '@' in mid else part_of.get(mid)   # noqa: E731
        new, counts, skipped = {}, {}, {}
        # the largest per-part cap that keeps the region's full level within REGION_MAX
        global CAP
        size = {pid: (len(SRC[pid + '__f']) if pid + '__v' in SRC.files else None) for pid in P}
        total = lambda c: sum(max(len(P[p]['indices']), min(n, c)) if n else len(P[p]['indices']) for p, n in size.items())   # noqa: E731
        lo, hi = 500, 200000
        while hi - lo > 50:
            mid_ = (lo + hi) // 2
            lo, hi = (mid_, hi) if total(mid_) <= REGION_MAX else (lo, mid_)
        CAP = lo
        for pid, d in P.items():
            if pid + '__v' not in SRC.files:
                skipped[pid] = 'no source object'; continue
            v, f, m = target(pid)
            if len(f) <= len(d['indices']) * 1.15:
                skipped[pid] = 'already at source detail'; continue
            old_v = d['POSITION'].astype(np.float64)
            off = np.abs(trimesh.proximity.ProximityQuery(trimesh.Trimesh(SRC[pid + '__v'], SRC[pid + '__f'], process=False)).signed_distance(old_v[:: max(1, len(old_v) // 1500)]))
            if np.percentile(off, 95) > MAX_OFF:
                skipped[pid] = 'shipped part differs from the source (%.1f mm)' % (np.percentile(off, 95) * 1000); continue
            nv = len(v); n, va = B['vertex_normals'](v, f); sn = B['shape_normals'](v, n, va)
            own = B['make_scene'](v, f); rot = rng.uniform(0, 2 * np.pi, nv)
            w = B['smooth_on_mesh'](B['ao'](own, v, n, B['REACH_FINE'], rot), f, nv)
            g = B['smooth_on_mesh'](B['ao'](own, v, n, B['REACH_COLOR'], rot), f, nv)
            aux = np.stack([w, np.ones(nv), np.ones(nv), w], axis=1).clip(0, 1)
            grey = np.round((0.2 + 0.8 * g.clip(0, 1)) * 65535)
            nd = {'POSITION': v, 'NORMAL': n, '_SNORMAL': sn, '_AUX': aux, 'COLOR_0': np.stack([grey, grey, grey, np.full(nv, 65535)], axis=1), 'indices': f}
            kd = cKDTree(old_v); _, near = kd.query(v)
            for mid, mark in regs['marks'].items():
                rec = mark.get('full')
                if not rec or mark_part(mid) != pid:
                    continue
                fv = np.asarray(field_of_mark({'v': old_v, 'f': d['indices']}, rec))
                reg = region_from_field({'v': v, 'f': f}, fv[near])
                if reg:
                    mark['full'] = reg
            new[pid] = nd; counts[pid] = [len(d['indices']), len(f)]
        mp = os.path.join(d0, 'manifest.json'); raw = open(mp, encoding='utf-8').read(); man = json.loads(raw)
        for prt in man['parts']:
            if prt['id'] in counts and isinstance(prt.get('triangles'), dict) and 'full' in prt['triangles']:
                prt['triangles']['full'] = counts[prt['id']][1]
        write_glb(path, j, b, new)
        lv = man.get('levels', {}).get('full') if isinstance(man.get('levels'), dict) else None
        if lv:
            P2 = parts_of(*read_glb(path))
            lv['triangles'] = int(sum(len(d['indices']) for d in P2.values())); lv['vertices'] = int(sum(len(d['POSITION']) for d in P2.values())); lv['bytes'] = os.path.getsize(path)
        pretty = raw.startswith('{\n')
        json.dump(man, open(mp, 'w', encoding='utf-8'), ensure_ascii=False, indent=1 if pretty else None, separators=None if pretty else (',', ':'))
        if regs['marks']:
            json.dump(regs, open(lr_path, 'w', encoding='utf-8'), ensure_ascii=False)
        tot0 = sum(len(d['indices']) for d in P.values()); tot1 = tot0 + sum(c[1] - c[0] for c in counts.values())
        print(region, 'parts raised', len(counts), 'triangles', tot0, '->', tot1, 'MB', round(os.path.getsize(path) / 1e6, 1), 'cap per part', CAP, 'left alone', {k.replace('muscle.', ''): v for k, v in skipped.items() if 'already' not in v})


if __name__ == '__main__':
    main()
