"""Which bones carry a muscle, where the nearest bone is the wrong answer: motions.json "beside" and "ends".

A muscle's points follow the bones nearest to them (js/muscle_motion.js, _skinBones). Between the shoulder and the chest wall
that is wrong: the shoulder blade is joined to the chest by no joint, it glides over the ribs. A muscle that runs from ribs to
spine under it (the iliocostalis, the serratus posterior superior) was dragged along and crumpled when the shoulder was lifted,
and the ribs held back the points of the shoulder blade's own muscles (the omohyoid, the levator scapulae).

Taken from each muscle's own origin and insertion (content/<layer>/facts.json, two sources each):
  no end on the shoulder girdle or the arm: these bones don't carry it (beside: { muscle: [bones] });
  one end there or on the top of the breastbone and the other on the spine, the skull, the hyoid bone or the voice box: only
    the bones of its two ends carry it, and it shortens and lengthens evenly between them (ends: { muscle: [{ on: [bones of one
    end] }, { on: [bones of the other, the shoulder's] }] }); the sternocleidomastoid went round with each neck bone it passes, in a kink;
  both ends there: the ribs and their cartilages don't carry it (beside).
A muscle with an end that no bone holds stays as it is (but for the platysma, see OVER), and so does one that runs from the
chest wall to the arm (the pectorals, the latissimus dorsi).

The serratus anterior (from the ribs to the shoulder blade) goes evenly between its two ends too. It lies on the ribs all the
way, so there it is not the nearest bone that tells how far along a point lies but the places where it is fastened ("at":
points of them): the painted insertion, and the tips of its slips on the ribs. (The pectoralis minor did not need it: it
came off the chest wall, into the pectoralis major.) The sternocleidomastoid's upper end has such places too, see HEAD.

The lateral cricoarytenoid lies on the cricoid nearly all the way too, and the little of it that does not took up all of the
arytenoid's turn: its tip crumpled as the glottis closed. It shortens between the places where it touches the two, the pull felt mostly
near the arytenoid (LAID), or its middle would turn into the cricoid.

usage: python3 tools/motions/carry.py        (any time after the layers' builders; needs numpy, scipy, trimesh)"""
import json, os, re, sys
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import drape, trimesh

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
PAD = 0.03   # (_skinBones looks no further than this round a muscle's box)
LAYERS = ['back_muscles', 'neck_muscles', 'thorax_muscles', 'upper_limb_muscles']
SPINE = ['occipital_bone', 'atlas', 'axis', *[f'vertebra_c{i}' for i in range(3, 8)], *[f'vertebra_t{i}' for i in range(1, 13)], *[f'vertebra_l{i}' for i in range(1, 6)]]
NECK = {*SPINE, 'temporal_bone', 'hyoid_bone', 'larynx.thyroid_cartilage'}
TOP = {'manubrium', 'cartilage.costal_1'}   # (of the chest: with the shoulder girdle, the lower end of the neck's long straps)
bare = lambda i: re.sub(r'_[rl]$', '', i)
part = lambda x: bare('.'.join(x.split('.')[:2 if x.startswith(('cartilage.', 'larynx.')) else 1]))   # (a landmark's part)


def load(p): return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def bones():
    """bone id -> its box; the arm is modelled on the right only, its left twin is the mirror image (js/joined.js)"""
    out = {}
    for r in ('upper_limb', 'thorax'):
        for p in load(f'models/{r}/manifest.json')['parts']:
            if p['class'] in ('bone', 'cartilage'): out[p['id']] = (p['bbox']['min'], p['bbox']['max'])
    arm = {p['id'] for p in load('models/upper_limb/manifest.json')['parts']}
    for i in sorted(arm):
        a, b = out[i]
        out.setdefault(bare(i) + '_l', ([-b[0], *a[1:]], [-a[0], *b[1:]]))
    return out, {bare(i) for i in arm}


def ends(layer):
    """muscle -> the bones of its origin and those of its insertion, without their sides (a run of vertebrae whole, though
    the facts name only some of it); None for one with an end on no bone"""
    out = {}
    for f in load(f'content/{layer}/facts.json')['facts']:
        if f.get('relation') not in ('origin', 'insertion'): continue
        for a in [f['about']] if isinstance(f['about'], str) else f['about']:
            out.setdefault(a, {}).setdefault(f['relation'], set()).update(map(part, f.get('bones') or []))
    for e in out.values():
        for b in e.values():
            at = [i for i, v in enumerate(SPINE) if v in b]
            if at: b.update(SPINE[at[0]:at[-1] + 1])
    return {a: [e['origin'], e['insertion']] if len(e) == 2 and all(e.values()) else None for a, e in out.items()}


# these lie clear of the neck bones: they go evenly whenever the head turns or bends too (not while the jaw alone moves)
ALSO = {'muscle.sternocleidomastoid': ['occipital_bone'], 'muscle.platysma': ['occipital_bone']}
# (the platysma's lower end lies in the skin over the collarbone, which goes with it. It lies on the sternocleidomastoid, so it goes as evenly:
# from bone to bone it was dragged round in folds as the head turned, and the sternocleidomastoid came through it)
OVER = {'muscle.platysma': [['mandible'], ['clavicle', 'manubrium', 'scapula']]}
# how far along the strap the pull of the shoulder's end is felt: 1 evenly; more, and the half next to the spine keeps lying against it
# (found with tests/motion_clip.mjs: the levator scapulae and the rhomboids came off it into their neighbours; the trapezius at 2
# let the upper corner of the shoulder blade through; the platysma a little sooner than evenly, like the straps under it)
POWER = {'muscle.levator_scapulae': 2, 'muscle.rhomboid_major': 2, 'muscle.rhomboid_minor': 2, 'muscle.trapezius': 1.5, 'muscle.platysma': 0.8, 'muscle.sternocleidomastoid': 0.8}
# (2026-12-23) how near the head a point lies is told for this one by the same places as for the platysma, which lies on it: the lower border
# of the jaw as well as its own insertion. By its insertion alone it was further from the head than the platysma right over it: as the head
# bent, that one went ahead into the neck and the sternocleidomastoid came through it in two stripes (tests/motion_through.mjs)
HEAD = 'muscle.sternocleidomastoid'
# (2026-12-23) the omohyoid's tendon between its two bellies is held down to the collarbone by a sling of the deep fascia of the neck
# (Wikipedia "Omohyoid muscle", TeachMeAnatomy "Infrahyoid muscles"): there it goes with the collarbone, and only behind it with the shoulder
# blade. Drawn straight from the hyoid bone to the blade it came up through the platysma as the blade turned down
SLING = {'muscle.omohyoid': ['clavicle']}
# (a small muscle that lies on one of its two ends nearly all the way: how much of its length next to the other end does not count as held there, and its power)
LAID = {'muscle.lateral_crico_arytenoid': (0.3, 2.5)}
SLIPS = {'muscle.serratus_anterior_r': range(1, 10)}   # (the ribs its slips lie on in the model; its card names the first eight, its fact's bones only rib 1)


def thin(P, step):
    """some of these points, none nearer to another than step"""
    out = []
    for p in P:
        if all(np.linalg.norm(p - q) >= step for q in out): out.append(p)
    return np.array(out)


def slips(m, ribs):
    """both ends of a muscle that lies on the ribs all the way, each with points where it is fastened"""
    V, F, _ = drape.muscle_mesh('upper_limb_muscles', m)
    there = V[np.unique(F[drape.painted('upper_limb_muscles', m, 'insertion')])]
    far, tips, chest = cKDTree(there).query(V)[0], [], trimesh.load(os.path.join(ROOT, 'models/thorax/thorax_full.glb'))
    for i in ribs:
        T, g = chest.graph[f'rib_{i}_r']
        on = cKDTree(trimesh.transform_points(chest.geometry[g].vertices, T)).query(V)[0] < 0.006
        if on.any(): tips.append(V[on & (far > 0.88 * far[on].max())])
    at = lambda P: [round(float(x), 4) for x in thin(P, 0.012).ravel()]
    return [{'on': [f'rib_{i}_r' for i in ribs], 'at': at(np.vstack(tips))}, {'on': ['scapula_r'], 'at': at(there)}]


def head(m):
    """points of the jaw's lower border, where the platysma on that side comes from, and of this muscle's own insertion"""
    skull, side = trimesh.load(os.path.join(ROOT, 'models/skull_full.glb')), m[-2:]
    def near(bones, muscle, far):
        V = []
        for b in bones: T, g = skull.graph[b]; V.append(trimesh.transform_points(skull.geometry[g].vertices, T))
        V = np.vstack(V); V = V[cKDTree(drape.muscle_mesh('neck_muscles', muscle)[0]).query(V)[0] < far]
        return V[np.argsort(V[:, 1])]
    P = np.vstack([thin(near(['mandible'], 'muscle.platysma' + side, 0.004), 0.009), thin(near(['temporal_bone' + side, 'occipital_bone'], m, 0.003), 0.011)])
    return [round(float(x), 4) for x in P.ravel()]


def laid(layer, m, on, free, power):
    """both ends (on: their cartilages) of a small muscle that lies on the first of them nearly all the way, each with points of the
    muscle that touch it: within 0.8 mm of the first, and the tip within 1.2 mm of its closest gap to the second"""
    V, throat = drape.muscle_mesh(layer, m)[0] * 1000, trimesh.load(os.path.join(ROOT, 'models/larynx_cartilages/cartilages_full.glb'), process=False)

    def off(c):
        T, g = throat.graph[c]; x = throat.geometry[g].copy(); x.apply_transform(T); x.apply_scale(1000)
        return trimesh.proximity.closest_point(x, V)[1]
    d = off(on[1][0]); there = V[d < d.min() + 1.2]; far = cKDTree(there).query(V)[0]; here = V[(off(on[0][0]) < 0.8) & (far > free * far.max())]
    at = lambda P, step: [round(float(x) / 1000, 4) for x in thin(P, step).ravel()]
    return [{'on': on[0], 'at': at(here, 1.0)}, {'on': on[1], 'at': at(there, 0.8), 'power': power}]


def main():
    boxes, arm = bones()
    chest = lambda b: b.startswith(('rib_', 'cartilage', 'manubrium', 'sternum', 'xiphoid'))
    every = {*boxes, 'temporal_bone_r', 'temporal_bone_l', 'mandible'}
    for layer in LAYERS:
        p = f'content/{layer}/motions.json'; d = load(p); was = json.dumps(d); own = ends(layer); beside, two = {}, {}
        box = {q['id']: (q['bbox']['min'], q['bbox']['max']) for q in load(f'models/{layer}/manifest.json')['parts']}
        for m in d['muscles']:
            e = own.get(bare(m)) or OVER.get(bare(m))
            if not e or m not in box: continue
            at = [tuple(map(set, e))] if bare(m) in OVER else [(a, b) for a, b in (e, e[::-1]) if a <= NECK and b <= arm | TOP]
            if at:
                sided = lambda l: [b + m[-2:] if b not in SPINE and b + m[-2:] in every else b for b in l]
                two[m] = [{'on': sided(sorted(at[0][0], key=lambda b: SPINE.index(b) if b in SPINE else 99))}, {'on': sided(sorted([*at[0][1], *SLING.get(bare(m), [])]))}]
                if bare(m) in ALSO: two[m][0]['also'] = ALSO[bare(m)]
                if bare(m) in POWER: two[m][1]['power'] = POWER[bare(m)]
                if bare(m) == HEAD: two[m][0]['at'] = head(m)
                continue
            if m in SLIPS: two[m] = slips(m, SLIPS[m])
            if bare(m) in LAID: two[m] = laid(layer, m, [[b if b == 'larynx.cricoid_cartilage' else b + m[-2:] for b in sorted(x)] for x in e], *LAID[bare(m)])
            if any(map(chest, e[0] | e[1])) and (e[0] | e[1]) & arm: continue
            drop = (lambda b: b.startswith(('rib_', 'cartilage.'))) if (e[0] | e[1]) & arm else (lambda b: bare(b) in arm)
            lo, hi = box[m]
            near = [b for b, (a, c) in boxes.items() if drop(b) and all(a[k] <= hi[k] + PAD and c[k] >= lo[k] - PAD for k in range(3))]
            if near: beside[m] = sorted(near)
        for k, v in (('beside', beside), ('ends', two)):
            d.pop(k, None)
            if v: d[k] = v
        if json.dumps(d) != was: json.dump(d, open(os.path.join(ROOT, p), 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
        names = lambda v: ', '.join(sorted({bare(m).replace('muscle.', '') for m in v})) or 'none'
        print(f'{layer}: beside {names(beside)}; ends {names(two)}')


if __name__ == '__main__': main()
