"""The built organ models against each other and against the bones and muscles round them, at every level.

The shared layer check (tools/layer_check.py) looks at each member on its own. An organ layer also has to hold
together: a lung lies in its pleural sac, the heart in the pericardium, and no organ runs into another or into
a rib. The lighter levels move every surface a little (fewer triangles), so each level has its own allowance.

For every level (full, medium, low):
  1. closed: every piece is a closed surface (the thin sacs and the solid organs alike);
  2. inside: the points of each lobe lie in the pleural sac of its side, the points of the chambers and the
     valves in the pericardium (INSIDE: how far a point may stand out);
  3. apart: pieces that only touch in the body do not run into each other (APART: how deep a point of one may
     lie in the other). A lung's thin lower and front leaf may dip into the chest wall or the diaphragm by
     lungs.py's DIP where their slit is pinched: LEAF allows for that.

Run: /tmp/bvenv/bin/python -I tools/organs/check.py [level ...]
Out: prints one line per finding, writes models/thorax_organs/fit_report.json; exit code 1 when a check fails."""
import sys, os, json
import numpy as np
import igl
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
LEVELS = ('full', 'medium', 'low')
INSIDE = {'full': 0.0002, 'medium': 0.0012, 'low': 0.0030}     # a point may stand this far out of its sac
APART = {'full': 0.0003, 'medium': 0.0015, 'low': 0.0035}      # a point may lie this deep in a neighbour
LEAF = 0.0012                                                  # ... more where a lung's leaf meets wall or diaphragm
FEW = 0.002                                                    # share of a piece's points that may break an allowance (stray corners)

LOBES_R = ['organ.right_lung_superior_lobe', 'organ.right_lung_middle_lobe', 'organ.right_lung_inferior_lobe']
LOBES_L = ['organ.left_lung_superior_lobe', 'organ.left_lung_inferior_lobe']
HEART = ['organ.right_atrium', 'organ.left_atrium', 'organ.right_ventricle', 'organ.left_ventricle', 'organ.tricuspid_valve',
         'organ.mitral_valve', 'organ.pulmonary_valve', 'organ.aortic_valve']
INSIDE_OF = [(n, 'organ.pleura_r') for n in LOBES_R] + [(n, 'organ.pleura_l') for n in LOBES_L] + [(n, 'organ.pericardium') for n in HEART]
LUNGS = LOBES_R + LOBES_L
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
                                                        'muscle.transversus_thoracis'), LEAF)]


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
    org = load(os.path.join(ROOT, 'models', 'thorax_organs', f'organs_{level}.glb'))
    rows, bad = [], 0

    def row(kind, what, ok, **more):
        nonlocal bad
        rows.append({'check': kind, 'what': what, 'ok': bool(ok), **more})
        if not ok:
            bad += 1
            print(f'  FAIL {level} {kind}: {what} {more}', flush=True)

    for name, (v, f) in org.items():
        tm = trimesh.Trimesh(v, f, process=True)
        row('closed', name, tm.is_watertight, triangles=int(len(f)))
    for a, b in INSIDE_OF:
        if a in org and b in org:
            P = points(*org[a])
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
    for path, starts, leaf in ROUND:
        path = os.path.join(ROOT, path.format(level=level))
        if not os.path.exists(path):
            continue
        for bname, (bv, bf) in load(path, starts).items():
            lo, hi = bv.min(0) - 0.002, bv.max(0) + 0.002
            for a in LUNGS + ['organ.pleura_r', 'organ.pleura_l', 'organ.pericardium', 'organ.thymus', 'organ.oesophagus_thoracic', 'organ.trachea_thoracic']:
                if a not in org:
                    continue
                P = points(*org[a])
                P = P[((P > lo) & (P < hi)).all(1)]
                if not len(P):
                    continue
                d = depth(P, bv, bf)
                allow = APART[level] + (leaf if a in LUNGS or a.startswith('organ.pleura') else 0.0)
                n = int((d > allow).sum())
                if n or d.max() > 0:
                    row('apart', f'{a} in {bname}', n <= FEW * len(points(*org[a])), points_in=n, deepest_mm=round(float(d.max()) * 1000, 2))
    return rows, bad


if __name__ == '__main__':
    levels = [a for a in sys.argv[1:] if a in LEVELS] or LEVELS
    report, failed = {}, 0
    for level in levels:
        rows, bad = check(level)
        report[level] = rows
        failed += bad
        worst_in = max((r.get('deepest_mm', 0) for r in rows if r['check'] == 'apart'), default=0)
        worst_out = max((r.get('furthest_out_mm', 0) for r in rows if r['check'] == 'inside'), default=0)
        print(f'{level}: {len(rows)} checks, {bad} failed; deepest overlap {worst_in} mm, furthest out of a sac {worst_out} mm', flush=True)
    json.dump(report, open(os.path.join(ROOT, 'models', 'thorax_organs', 'fit_report.json'), 'w'), indent=1)
    sys.exit(1 if failed else 0)
