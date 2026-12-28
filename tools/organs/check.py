"""The built organ models against each other and against the bones and muscles round them, at every level.

The shared layer check (tools/layer_check.py) looks at each member on its own. The organs of the chest also have to
hold together, whichever body system each one is filed under: a lung lies in its pleural sac, the heart in the
pericardium, and no organ runs into another or into a rib. The lighter levels move every surface a little (fewer triangles), so each level has its own allowance.

For every level (full, medium, low):
  1. closed: every piece is a closed surface, no edge with a face on one side only (the thin sacs and the solid organs
     alike; an edge where the surface touches itself has four faces, which leaves no hole);
  2. inside: the points of each lobe lie in the pleural sac of its side, the points of the chambers and the
     valves in the pericardium (INSIDE: how far a point may stand out). The mouth of the inferior vena cava at the
     right atrium passes through the sac's floor down to the diaphragm's caval opening, as in the body (CAVAL_MOUTH);
  3. apart: pieces that only touch in the body do not run into each other (APART: how deep a point of one may
     lie in the other). A lung's thin lower and front leaf may dip into the chest wall or the diaphragm by
     lungs.py's DIP where their slit is pinched: LEAF allows for that. Past the lung's borders the pleural sac is
     a sheet between the chest wall and the diaphragm (pleura.py, step 4), which touch there in this body: SHEET
     allows for that sheet, for points farther than RECESS from every lobe of its side. The mouth of the inferior vena
     cava at the right atrium passes through the diaphragm's caval opening, the oesophagus through its own: neither
     may stand in the muscle or the central tendon;
  4. branches: a lobar bronchus lies outside its lobe only where it begins, in the hilum: no branch farther out comes
     through the lobe's surface (airway.py --ends).
  5. whole: nothing floats free: every body of a piece touches the rest of it (a bronchus' twigs hang on its tree, a
     valve's cords on their leaflets, the two lobes of the thymus lie against each other), within LOOSE.

Run: /tmp/bvenv/bin/python -I tools/organs/check.py [level ...]
Out: prints one line per finding, writes tools/organs/fit_report.json; exit code 1 when a check fails."""
import sys, os, json
import numpy as np
import igl
import trimesh
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import pieces

LEVELS = ('full', 'medium', 'low')
INSIDE = {'full': 0.0002, 'medium': 0.0012, 'low': 0.0030}     # a point may stand this far out of its sac
APART = {'full': 0.0003, 'medium': 0.0015, 'low': 0.0035}      # a point may lie this deep in a neighbour
LEAF = 0.0012                                                  # ... more where a lung's leaf meets wall or diaphragm
SHEET = 0.0030                                                 # ... more where the pleural sac is the recess's sheet
RECESS = 0.003                                                 # the sac is that sheet farther than this from every lobe of its side
LOOSE = {'full': 0.0006, 'medium': 0.0012, 'low': 0.0020}      # a body of a piece may lie this far from the rest of it
FEW = 0.002                                                    # share of a piece's points that may break an allowance (stray corners)

CAVAL_MOUTH = ('organ.right_atrium', (-0.0155, 0.0170), 0.020, 1.2580)      # part, (x, z) of the vein, radius, below this height

LOBES_R = ['organ.right_lung_superior_lobe', 'organ.right_lung_middle_lobe', 'organ.right_lung_inferior_lobe']
LOBES_L = ['organ.left_lung_superior_lobe', 'organ.left_lung_inferior_lobe']
HEART = ['organ.right_atrium', 'organ.left_atrium', 'organ.right_ventricle', 'organ.left_ventricle', 'organ.tricuspid_valve',
         'organ.mitral_valve', 'organ.pulmonary_valve', 'organ.aortic_valve']
INSIDE_OF = [(n, 'organ.pleura_r') for n in LOBES_R] + [(n, 'organ.pleura_l') for n in LOBES_L] + [(n, 'organ.pericardium') for n in HEART]
LUNGS = LOBES_R + LOBES_L
# (a lobar bronchus, the lobe its branches end in, the main bronchus it begins at)
BRANCHES = [(f'organ.{side}_{lobe}_lobar_bronchus', f'organ.{side}_lung_{lobe}_lobe', f'organ.{side}_main_bronchus')
            for side, lobes in (('right', ('superior', 'middle', 'inferior')), ('left', ('superior', 'inferior'))) for lobe in lobes]
BEGINS = 0.004                                                 # a bronchus begins within this of the one it grows from
# (a, b): no point of a deeper than the allowance in b, and the other way round
APART_PAIRS = ([(a, 'organ.pericardium') for a in LUNGS + ['organ.pleura_r', 'organ.pleura_l', 'organ.thymus', 'organ.oesophagus_thoracic', 'organ.trachea_thoracic']]
               + [(a, 'organ.thymus') for a in LUNGS + ['organ.pleura_r', 'organ.pleura_l']]
               + [(a, 'organ.oesophagus_thoracic') for a in LUNGS + ['organ.pleura_r', 'organ.pleura_l', 'organ.trachea_thoracic']]
               + [(a, 'organ.trachea_thoracic') for a in LUNGS + ['organ.pleura_r', 'organ.pleura_l']]
               + [('organ.pleura_r', 'organ.pleura_l')]
               + [(LOBES_R[i], LOBES_R[j]) for i in range(3) for j in range(i + 1, 3)] + [(LOBES_L[0], LOBES_L[1])]
               + [(a, b) for a in LOBES_R for b in LOBES_L])
# the app's own models round the organs: (file, starts of the part ids that count, more allowance for the lungs' leaf)
ROUND = [('models/thorax/thorax_{level}.glb', ('rib_', 'cartilage.costal_', 'sternum_body', 'manubrium'), LEAF),
         ('models/vertebral_column/vertebral_column_{level}.glb', ('vertebra_t',), 0.0),
         ('models/thorax_muscles/muscles_{level}.glb', ('muscle.diaphragm', 'muscle.internal_intercostals', 'muscle.innermost_intercostals',
                                                        'muscle.subcostales', 'muscle.transversus_thoracis'), LEAF)]


def load(path, starts=None):
    out = {}
    for name, g in trimesh.load(path, process=False).geometry.items():
        if starts is None or name.startswith(starts):
            out[name] = (np.ascontiguousarray(g.vertices, dtype=np.float64), np.ascontiguousarray(g.faces, dtype=np.int64))
    return out


def points(v, f):
    return np.ascontiguousarray(np.concatenate([v, v[f].mean(1)]))


def depth(P, v, f):
    """how deep each point lies inside the closed surface (below 0 outside it)"""
    d = np.sqrt(np.maximum(igl.point_mesh_squared_distance(P, v, f)[0], 0))
    return np.where(igl.fast_winding_number(v, f, P) > 0.5, d, -d)


def check(level):
    org = {}
    for member in pieces.members_at('thorax'):
        org.update(load(os.path.join(ROOT, 'models', member, f'organs_{level}.glb')))
    rows, bad = [], 0

    def row(kind, what, ok, **more):
        nonlocal bad
        rows.append({'check': kind, 'what': what, 'ok': bool(ok), **more})
        if not ok:
            bad += 1
            print(f'  FAIL {level} {kind}: {what} {more}', flush=True)

    for name, (v, f) in org.items():
        faces = np.unique(np.sort(trimesh.Trimesh(v, f, process=True).edges, axis=1), axis=0, return_counts=True)[1]      # (of each edge)
        row('closed', name, not (faces % 2).any(), triangles=int(len(f)), pinched_edges=int((faces > 2).sum()))
    for name, (v, f) in org.items():
        w, g = np.unique((v * 1e7).round().astype(np.int64), axis=0, return_inverse=True); g = g.reshape(-1)[f]      # (corners at one place)
        e = np.concatenate([g[:, [0, 1]], g[:, [1, 2]]])
        lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(w),) * 2), directed=False)[1][g[:, 0]]
        loose = []
        for body in np.argsort(-np.bincount(lab))[1:]:                                                        # (all but the biggest)
            mine = f[lab == body]
            P = np.ascontiguousarray(np.concatenate([v[np.unique(mine)], v[mine].mean(1)]))
            gap = float(np.sqrt(np.maximum(igl.point_mesh_squared_distance(P, v, np.ascontiguousarray(f[lab != body]))[0], 0)).min())
            if gap > LOOSE[level]:
                loose.append({'triangles': int(len(mine)), 'at': (P.mean(0) * 1000).round(1).tolist(), 'from_the_rest_mm': round(gap * 1000, 2)})
        row('whole', name, not loose, bodies=int(lab.max() + 1), **({'loose': loose} if loose else {}))
    for a, b in INSIDE_OF:
        if a in org and b in org:
            P = points(*org[a])
            if a == CAVAL_MOUTH[0]:
                P = P[(P[:, 1] > CAVAL_MOUTH[3]) | (np.linalg.norm(P[:, [0, 2]] - CAVAL_MOUTH[1], axis=1) > CAVAL_MOUTH[2])]
            out = -depth(P, *org[b])
            n = int((out > INSIDE[level]).sum())
            row('inside', f'{a} in {b}', n <= FEW * len(P), points_out=n, furthest_out_mm=round(float(out.max()) * 1000, 2))
    for a, b in APART_PAIRS:
        if a in org and b in org:
            for x, y in ((a, b), (b, a)):
                P = points(*org[x])
                d = depth(P, *org[y])
                n = int((d > APART[level]).sum())
                row('apart', f'{x} in {y}', n <= FEW * len(P), points_in=n, deepest_mm=round(float(d.max()) * 1000, 2))
    for a, lobe, stem in BRANCHES:
        if a in org and lobe in org and stem in org:
            tm = trimesh.Trimesh(*org[a], process=True)
            P = np.ascontiguousarray(tm.vertices, dtype=np.float64)
            out = -depth(P, *org[lobe])
            e = tm.edges_unique[(out[tm.edges_unique] > APART[level]).all(1)]
            lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(len(P),) * 2), directed=False)[1]
            root = np.sqrt(np.maximum(igl.point_mesh_squared_distance(P, *org[stem])[0], 0)) < BEGINS
            far = (out > APART[level]) & ~np.isin(lab, lab[root])
            row('branches', f'{a} through the surface of {lobe}', far.sum() <= FEW * len(P), points_out=int(far.sum()),
                furthest_out_mm=round(float(out[far].max()) * 1000, 2) if far.any() else 0.0)
    sheet = {}                                                                  # which points of a sac belong to the recess's sheet
    for a, lobes in (('organ.pleura_r', LOBES_R), ('organ.pleura_l', LOBES_L)):
        if a in org and all(n in org for n in lobes):
            P = points(*org[a])
            sheet[a] = np.min([np.sqrt(np.maximum(igl.point_mesh_squared_distance(P, *org[n])[0], 0)) for n in lobes], axis=0) > RECESS
    for path, starts, leaf in ROUND:
        path = os.path.join(ROOT, path.format(level=level))
        if not os.path.exists(path):
            continue
        for bname, (bv, bf) in load(path, starts).items():
            lo, hi = bv.min(0) - 0.002, bv.max(0) + 0.002
            for a in LUNGS + HEART + ['organ.pleura_r', 'organ.pleura_l', 'organ.pericardium', 'organ.thymus', 'organ.oesophagus_thoracic', 'organ.trachea_thoracic']:
                if a not in org:
                    continue
                P = points(*org[a])
                near = ((P > lo) & (P < hi)).all(1)
                if not near.any():
                    continue
                d = depth(P[near], bv, bf)
                allow = np.full(len(d), APART[level] + (leaf if a in LUNGS or a.startswith('organ.pleura') else 0.0))
                if a in sheet and leaf:
                    allow[sheet[a][near]] = APART[level] + SHEET
                n = int((d > allow).sum())
                if n or d.max() > 0:
                    row('apart', f'{a} in {bname}', n <= FEW * len(P), points_in=n, deepest_mm=round(float(d.max()) * 1000, 2))
    return rows, bad


if __name__ == '__main__':
    from multiprocessing import get_context
    levels = [a for a in sys.argv[1:] if a in LEVELS] or LEVELS
    report, failed = {}, 0
    with get_context('spawn').Pool(min(3, len(levels))) as pool:                 # (one process per level)
        done = pool.map(check, levels)
    for level, (rows, bad) in zip(levels, done):
        report[level] = rows
        failed += bad
        worst_in = max((r.get('deepest_mm', 0) for r in rows if r['check'] == 'apart'), default=0)
        worst_out = max((r.get('furthest_out_mm', 0) for r in rows if r['check'] == 'inside'), default=0)
        print(f'{level}: {len(rows)} checks, {bad} failed; deepest overlap {worst_in} mm, furthest out of a sac {worst_out} mm', flush=True)
    json.dump(report, open(os.path.join(HERE, 'fit_report.json'), 'w'), indent=1)
    sys.exit(1 if failed else 0)
