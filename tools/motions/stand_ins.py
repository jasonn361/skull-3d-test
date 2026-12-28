"""Points that stand for bones a view does not have: motions.json "stand_ins" (js/muscle_motion.js _bonesNear).

A muscle's points go with the bones nearest to them. The skull with its muscles is a view without breastbone, collarbone,
shoulder blade and ribs, so the lower ends of the neck's long straps had nothing there that holds them: when the hyoid bone
rose, the sternohyoid, the omohyoid and the sternothyroid went up with it from end to end (10 mm), and as the head turned the
lower end of the sternocleidomastoid slid 15 mm along the chest, the platysma's 21. With the chest or the back in the view they
stay where they are fastened (2026-12-23). Loading those bones for it would be two more models; a few points of them do.

Taken from the bones' finest models: their points within NEAR of a muscle of the layer, thinned to STEP apart, in whole
millimetres. The app takes them only where the bone itself is no part of the view. A left bone of the arm is the right one
mirrored, as in the app (js/joined.js).

usage: python3 tools/motions/stand_ins.py [--check]     (after the layer's builder, and after a change of these bones;
needs numpy, scipy, trimesh)"""
import json, os, sys
import numpy as np, trimesh
from scipy.spatial import cKDTree

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
NEAR, STEP = .020, .008   # (m)
BONES = {'neck_muscles': {'thorax': ['manubrium', 'cartilage.costal_1_r', 'cartilage.costal_1_l', 'rib_1_r', 'rib_1_l', 'rib_2_r', 'rib_2_l'],
                          'upper_limb': ['clavicle_r', 'scapula_r']}}
ONE_SIDED = {'upper_limb'}   # (modelled on the right alone)


def points(region, part=None):
    """the points of a part of a region's finest model (of all of them: None)"""
    files = json.load(open(os.path.join(ROOT, 'models', region, 'manifest.json'), encoding='utf-8'))['levels']['full']
    s = trimesh.load(os.path.join(ROOT, 'models', region, os.path.basename(files['file'])), process=False)
    out = [trimesh.transform_points(s.geometry[g].vertices, T) for n in s.graph.nodes_geometry if part in (None, n) for T, g in [s.graph[n]]]
    if not out: raise SystemExit(f'{region}: no part {part}')
    return np.vstack(out)


def thin(P, step):
    """some of these points, none nearer to another than step"""
    out = []
    for p in P:
        if all(np.linalg.norm(p - q) >= step for q in out): out.append(p)
    return np.array(out)


def main():
    wrong = 0
    for layer, regions in BONES.items():
        p = os.path.join(ROOT, 'content', layer, 'motions.json'); d = json.load(open(p, encoding='utf-8'))
        near, new = cKDTree(points(layer)), {}
        for region, bones in regions.items():
            for b in bones:
                P = points(region, b); P = thin(P[near.query(P)[0] < NEAR], STEP) if len(P) else P
                if not len(P): raise SystemExit(f'{b}: nowhere near a muscle of {layer}')
                new[b] = np.rint(P * 1000).astype(int).ravel().tolist()
                if region in ONE_SIDED: new[b[:-2] + '_l'] = np.rint(P * [-1000, 1000, 1000]).astype(int).ravel().tolist()
        print(layer, ', '.join(f'{b} {len(x) // 3}' for b, x in new.items()))
        if d.get('stand_ins') == new: continue
        wrong += 1
        if '--check' in sys.argv: continue
        d['stand_ins'] = new
        json.dump(d, open(p, 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        print(layer, 'written')
    if '--check' in sys.argv: print('STAND-INS:', 'FAIL' if wrong else 'PASS'); sys.exit(1 if wrong else 0)


if __name__ == '__main__': main()
