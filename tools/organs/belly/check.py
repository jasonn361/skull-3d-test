"""The built organs of the belly against each other and against the bones, muscles and chest organs round them, at every level (the belly's
counterpart of tools/organs/check.py, whose measures it uses).

  1. closed   every piece is a closed surface; an edge where a surface touches itself has four faces, which leaves no hole
  2. whole    no body of a piece floats free of the rest of it by more than LOOSE
  3. lining   what the books put inside the peritoneum lies in the lining's bag, what they put behind it does not (WITHIN, BEHIND: the
              share of a piece's points that has to be in, or may be in; the rest are the places where it hangs on the wall or goes
              through it: the bare area of the liver, the ends of the bowel's covered pieces)
  4. apart    no piece runs into another, nor into a bone, a muscle or an organ of the chest, deeper than APART. Pieces that go over
              into each other (build_raw.py, JOINED) and the lining, which the others lie in or push into, are left out

Run: /tmp/bvenv/bin/python -I tools/organs/belly/check.py [level ...]
Out: one line per finding, tools/organs/belly/fit_report.json; exit code 1 when a check fails"""
import importlib.util
import json
import os
import sys

import igl
import numpy as np
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..', '..'))


def _file(name, path):
    spec = importlib.util.spec_from_file_location(name, path); m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m); return m


sys.path.insert(0, os.path.join(HERE, '..'))
CHEST = _file('chest_check', os.path.join(HERE, '..', 'check.py'))
sys.path.insert(0, HERE)
sys.modules.pop('pieces', None)
RAW = _file('belly_raw', os.path.join(HERE, 'build_raw.py'))
LEVELS, APART, LOOSE, FEW, load, points, depth = (getattr(CHEST, k) for k in ('LEVELS', 'APART', 'LOOSE', 'FEW', 'load', 'points', 'depth'))
O, LINING = 'organ.', 'organ.parietal_peritoneum'
MEMBERS = ('abdomen_digestive', 'pelvis_digestive')
WITHIN = {'stomach': .93, 'jejunum': .99, 'ileum': .99, 'caecum': .95, 'appendix': .97, 'transverse_colon': .93, 'liver': .90, 'gallbladder': .98, 'spleen': .97, 'greater_omentum': .95, 'lesser_omentum': .93}
BEHIND = {'duodenum': .30, 'pancreas': .10, 'ascending_colon': .20, 'descending_colon': .20, 'rectum': .20, 'anal_canal': .0, 'bile_duct': .45}
IN = {'full': .0004, 'medium': .0015, 'low': .0035}                                # (how near the lining still counts as in it, or behind it)
# the app's own models round them: (file, starts of the ids that count, drawn for the right side only)
ROUND = [('models/thorax/thorax_{level}.glb', ('rib_', 'cartilage.costal_', 'xiphoid', 'sternum_body'), False),
         ('models/vertebral_column/vertebral_column_{level}.glb', ('vertebra_t', 'vertebra_l', 'sacrum', 'coccyx'), False),
         ('models/pelvis/pelvis_{level}.glb', ('hip_bone', 'sacrum', 'coccyx'), False),
         ('models/thorax_muscles/muscles_{level}.glb', ('muscle.diaphragm', 'muscle.transversus_abdominis', 'muscle.rectus_abdominis', 'muscle.linea_alba', 'muscle.quadratus_lumborum', 'muscle.internal_oblique'), False),
         ('models/pelvic_muscles/muscles_{level}.glb', ('muscle.',), False),
         ('models/lower_limb_muscles/muscles_{level}.glb', ('muscle.psoas', 'muscle.iliacus', 'muscle.obturator_internus', 'muscle.piriformis'), True),
         ('models/thorax_heart/organs_{level}.glb', ('organ.pericardium',), False),
         ('models/thorax_respiratory/organs_{level}.glb', ('organ.pleura', 'organ.right_lung', 'organ.left_lung'), False),
         ('models/thorax_digestive/organs_{level}.glb', ('organ.oesophagus',), False)]
GOES_ON = {('organ.oesophagus_abdominal', 'organ.oesophagus_thoracic')}


def check(level):
    org, rows, bad = {}, [], 0
    for m in MEMBERS:
        org.update(load(os.path.join(ROOT, 'models', m, f'organs_{level}.glb')))

    def row(kind, what, ok, **more):
        nonlocal bad
        rows.append({'check': kind, 'what': what, 'ok': bool(ok), **more})
        if not ok:
            bad += 1
            print(f'  FAIL {level} {kind}: {what} {more}', flush=True)

    for name, (v, f) in org.items():
        faces = np.unique(np.sort(trimesh.Trimesh(v, f, process=True).edges, axis=1), axis=0, return_counts=True)[1]
        row('closed', name, not (faces % 2).any(), triangles=int(len(f)), pinched_edges=int((faces > 2).sum()))
        g = np.unique((v * 1e7).round().astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1)[f]; e = np.concatenate([g[:, [0, 1]], g[:, [1, 2]]])
        lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(g.max() + 1,) * 2), directed=False)[1][g[:, 0]]; loose = []
        for body in np.argsort(-np.bincount(lab))[1:]:
            mine = f[lab == body]
            if not len(mine):
                continue
            P = np.ascontiguousarray(np.concatenate([v[np.unique(mine)], v[mine].mean(1)]))
            gap = float(np.sqrt(np.maximum(igl.point_mesh_squared_distance(P, v, np.ascontiguousarray(f[lab != body]))[0], 0)).min())
            if gap > LOOSE[level]:
                loose.append({'triangles': int(len(mine)), 'at': (P.mean(0) * 1000).round(1).tolist(), 'from_the_rest_mm': round(gap * 1000, 2)})
        row('whole', name, not loose, bodies=len(set(lab.tolist())), **({'loose': loose} if loose else {}))
    bag = org[LINING]
    for name, (v, f) in org.items():
        n = name.split('.')[1]
        if n in WITHIN or n in BEHIND:
            d = depth(points(v, f), *bag); share = float((d > -IN[level]).mean()) if n in WITHIN else float((d > IN[level]).mean())
            row('lining', name, share >= WITHIN[n] if n in WITHIN else share <= BEHIND[n] + 1e-9, share_in=round(share, 3), farthest_out_mm=round(float(-d.min()) * 1000, 1))
    ids = [n for n in org if n != LINING]; short = lambda n: n.split('.')[1]      # noqa: E731
    box = {n: (org[n][0].min(0), org[n][0].max(0)) for n in ids}
    for a in ids:
        for b in ids:
            if a == b or frozenset((short(a), short(b))) in RAW.JOINED:
                continue
            P = points(*org[a]); near = ((P > box[b][0]) & (P < box[b][1])).all(1)
            if near.any():
                d = depth(np.ascontiguousarray(P[near]), *org[b]); n = int((d > APART[level]).sum())
                row('apart', f'{a} in {b}', n <= FEW * len(P), points_in=n, deepest_mm=round(float(d.max()) * 1000, 2))
    for path, starts, right_only in ROUND:
        for bname, (bv, bf) in load(os.path.join(ROOT, path.format(level=level)), starts).items():
            for side in ((1, -1) if right_only else (1,)):
                w, g = (bv, bf) if side == 1 else (np.ascontiguousarray(bv * [-1, 1, 1]), np.ascontiguousarray(bf[:, ::-1])); lo, hi = w.min(0), w.max(0)
                for a in org:
                    if (a, bname) in GOES_ON or ((org[a][0].max(0) < lo) | (org[a][0].min(0) > hi)).any():
                        continue
                    P = points(*org[a]); near = ((P > lo) & (P < hi)).all(1)
                    if near.any():
                        d = depth(np.ascontiguousarray(P[near]), w, g); n = int((d > APART[level]).sum())
                        if n or d.max() > 0:
                            k = np.flatnonzero(near)[d.argmax()]
                            row('apart', f'{a} in {bname}{" (left)" if side < 0 else ""}', n <= FEW * len(P), points_in=n, deepest_mm=round(float(d.max()) * 1000, 2), at=(P[k] * 1000).round(0).tolist())
    return rows, bad


if __name__ == '__main__':
    from multiprocessing import get_context
    levels = [a for a in sys.argv[1:] if a in LEVELS] or LEVELS
    report, failed = {}, 0
    with get_context('spawn').Pool(min(3, len(levels))) as pool:                  # (one process per level)
        done = pool.map(check, levels)
    for level, (rows, bad) in zip(levels, done):
        report[level] = rows; failed += bad
        print(f"{level}: {len(rows)} checks, {bad} failed; deepest overlap {max((r.get('deepest_mm', 0) for r in rows if r['check'] == 'apart'), default=0)} mm", flush=True)
    json.dump(report, open(os.path.join(HERE, 'fit_report.json'), 'w'), indent=1)
    sys.exit(1 if failed else 0)
