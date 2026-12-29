"""No muscle, ligament, nerve or vessel stands in a bone while nothing moves (the person's rule: "Everything drawn is
anatomically accurate; nothing stands in something else"; tools/motions/clip_check.py asks it of the bones during a Play).

1,500 points of every such part against every bone, on the models as they lie. A part fails when three or more of its points
are over 3 mm deep. What runs through the bone in life (a nerve in its canal) is in THROUGH; what stood too deep on the
day of the check (2026-12-28) is in rest_known.json with its depth, and may only get better: over 1 mm deeper fails as well.
usage: python3 tools/motions/rest_check.py [--trim]    some ten seconds, last line "REST CHECK: PASS|FAIL"; tools/layer_check.py
runs it. --trim takes out of rest_known.json what is right by now."""
import glob, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, trimesh
from clip_check import ROOT, load_bones
KNOWN = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'rest_known.json')
DEEP, POINTS, WORSE = 0.003, 1500, 1.0
# in life too it runs through this bone, in a canal the model of the bone does not have
THROUGH = {('nerve.facial_r', 'temporal_bone_r'), ('nerve.vestibulocochlear_r', 'temporal_bone_r'), ('nerve.hypoglossal_r', 'occipital_bone')}


def main():
    bones = {k: m for k, m in load_bones().items() if len(m.faces)}
    found, parts = {}, 0
    for d in sorted(os.listdir(os.path.join(ROOT, 'models'))):
        files = glob.glob(os.path.join(ROOT, 'models', d, '*_medium.glb'))
        if not files or not d.endswith(('_muscles', '_ligaments', '_nerves', '_vessels')): continue
        scene = trimesh.load(files[0])
        for n in scene.graph.nodes_geometry:
            if n.endswith('_l'): continue   # (the left side is the right one's mirror image)
            T, g = scene.graph[n]
            P = trimesh.transform_points(scene.geometry[g].vertices, T); parts += 1
            if len(P) > POINTS: P = P[np.random.default_rng(1).choice(len(P), POINTS, replace=False)]
            for b, m in bones.items():
                if (n, b) in THROUGH: continue
                lo, hi = m.bounds; Q = P[np.all((P >= lo) & (P <= hi), axis=1)]
                if len(Q) < 3: continue
                Q = Q[m.contains(Q)]
                if len(Q) < 3: continue
                _, far, _ = trimesh.proximity.closest_point(m, Q)
                if (far > DEEP).sum() >= 3: found[f'{n} in {b}'] = round(float(far.max()) * 1000, 1)
    known = json.load(open(KNOWN)) if os.path.exists(KNOWN) else {}
    bad = 0
    for k, mm in sorted(found.items(), key=lambda x: -x[1]):
        if k in known and mm <= known[k] + WORSE: continue
        bad += 1; print(f'FAIL {k}: {mm} mm deep' + (f', it was {known[k]}' if k in known else ''))
    right = [k for k in known if k not in found]
    if '--trim' in sys.argv: json.dump({k: min(v, found[k]) for k, v in known.items() if k in found}, open(KNOWN, 'w'), indent=1)
    elif right: bad += len(right); print(f'FAIL {len(right)} of rest_known.json are right by now ({right[0]} ...): run this with --trim')
    print(f'REST CHECK: PASS ({parts} parts, {len(found)} still too deep from before)' if not bad else f'REST CHECK: FAIL ({bad})')
    sys.exit(1 if bad else 0)


main()
