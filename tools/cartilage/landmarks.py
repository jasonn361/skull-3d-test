"""Landmarks of the cartilage members, found on each cartilage's own shape (x: to the left, y: up, z: forward) and
painted like the bones' areas (the shared helpers of tools/soft_landmarks/build.py; the larynx cartilages are done the
same way by tools/head_neck/cartilage_landmarks.py).

  ear    the auricle's ridges and hollows (TA98 A15.3.01.005 to .019), under the pieces of skin that carry their names.
  nose   septal cartilage: its posterior process (TA98 A06.1.01.015 processus posterior), the tongue that runs back
         between the perpendicular plate of the ethmoid and the vomer.
         major alar cartilage: its two crura (TA98 A06.1.01.008 crus mediale, A06.1.01.010 crus laterale). The plate
         is folded around the nostril: the limb beside the midline, in the mobile septum, is the medial crus; the broad
         limb in the wing of the nose is the lateral crus; the fold between them (the dome, at the tip) is left clear.

Names and sources: tools/cartilage/data_<name>.py LANDMARKS (the card id is <cartilage card>.<key>).
Run after build_content.py (needs the member in the registry and its cards):
    /tmp/bvenv/bin/python tools/cartilage/landmarks.py nose
Idempotent: the records and cards it made (source_label / source = TAG) are replaced on every run."""
import importlib.util, json, os, sys
import numpy as np
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'soft_landmarks'))
import build as B  # noqa: E402  (meshes, store, write helpers of the shared soft landmark tool)

TAG = 'made by tools/cartilage/landmarks.py'


def major_alar(v, n):
    ax = np.abs(v[:, 0])
    return [('medial_crus', ax < 0.0032), ('lateral_crus', ax > 0.0055)]


def septal(v, n):
    # the posterior (sphenoidal) process: the narrow tongue behind the plate's back border, between the perpendicular
    # plate of the ethmoid and the vomer. On this model the plate's height falls from 32 mm to under 16 mm over the
    # last 12 mm, where its upper and lower borders run together to the tip.
    return [('posterior_process', v[:, 2] < v[:, 2].min() + 0.012)]


def ear(v, n):
    """The auricle's ridges and hollows: the source names the pieces of skin over them, and the cartilage lies a set depth
    under that skin (tools/cartilage/ear.py writes how far every point of the skin is from the border of each place). The
    helix's roll is painted all round, the other places on the side of that skin. The tragus is the plate in front of the
    opening of the ear canal, both faces of it (the source's piece of that name is its outer skin and the edge only)."""
    d = np.load(os.environ.get('EAR_WORK', '/tmp/ear_cartilages_build') + '/skin.npz')
    side = np.array([-1.0 if v[:, 0].mean() > 0 else 1.0, 1, 1])
    # (the skin that the plate follows; for the helix all of its skin, that on the back of the roll too)
    skins = {all_: (cKDTree(d['v'][k] * side), d['border'][k]) for all_, k in ((False, d['guide']), (True, np.ones(len(d['v']), bool)))}
    tragus = lambda w: np.maximum.reduce([-0.0003 - w[:, 2], 1.5705 - w[:, 1], w[:, 1] - 1.582])
    def field(i, key):
        tree, border = skins[key == 'helix']
        def at(w):
            if key == 'tragus':
                return tragus(w)
            far, q = tree.query(w)
            return np.maximum.reduce([border[q, i], far - (0.0034 if key == 'helix' else 0.0016), -tragus(w)])
        return at
    return [(str(k), field(i, str(k))) for i, k in enumerate(d['keys'])]


def evened(m, f, rounds):
    """The field with every point's neighbours on the surface taken in: no zigzag from triangle to triangle. (Held to a
    millimetre either way first, so a border stays where it is when the field is steeper on one side of it.)"""
    f = np.clip(f, -0.001, 0.001)
    for _ in range(rounds):
        s, c = f.copy(), np.ones(len(f))
        for a, b in ((0, 1), (1, 2), (2, 0)):
            np.add.at(s, m['f'][:, a], f[m['f'][:, b]]); np.add.at(c, m['f'][:, a], 1.0)
            np.add.at(s, m['f'][:, b], f[m['f'][:, a]]); np.add.at(c, m['f'][:, b], 1.0)
        f = s / c
    return f


RULES = {'ear': [('ear.auricular_cartilage_r', ear), ('ear.auricular_cartilage_l', ear)],
         'nose': [('nose.septal_cartilage', septal), ('nose.major_alar_cartilage_r', major_alar), ('nose.major_alar_cartilage_l', major_alar)]}


def main(name):
    spec = importlib.util.spec_from_file_location('data_' + name, os.path.join(HERE, f'data_{name}.py'))
    D = importlib.util.module_from_spec(spec); spec.loader.exec_module(D)
    RID = D.MEMBER
    _, folder = B.model_paths(RID)
    L = B.read(os.path.join(folder, 'landmarks.json'))
    R = B.read(os.path.join(folder, 'landmark_regions.json'))
    Cf = B.read(f'content/{RID}/cards.json')
    L['landmarks'] = [l for l in L['landmarks'] if l.get('source_label') != TAG]
    old = {l['id'] for l in L['landmarks']}
    R['marks'] = {k: v for k, v in R['marks'].items() if k in old}
    Cf['cards'] = [c for c in Cf['cards'] if c.get('source') != TAG]
    home = {c['id']: c for c in Cf['cards']}
    cards, colour = {}, {}
    for part, rule in RULES[name]:
        entity = B.content_id(part)
        mf = B.meshes(RID, 'full')[part]
        for key, sel in rule(mf['v'], mf['n']):
            cid = f'{entity}.{key}'
            ci = colour.setdefault(cid, 3 + 10 * len(colour))     # one colour per landmark, the same on both sides (amber, blue, purple, ...)
            d = D.LANDMARKS[cid]
            if callable(sel):                                     # (how far a point is from the place's border)
                f = {lv: evened(B.meshes(RID, lv)[part], sel(B.meshes(RID, lv)[part]['v']), 1) for lv in B.LEVELS}
            else:                                                 # (the points of the full model that belong to it)
                S = mf['v'][sel]
                if not len(S):
                    sys.exit(f'empty: {part} {key}')
                tree = cKDTree(S)
                f = {lv: tree.query(B.meshes(RID, lv)[part]['v'])[0] - (0.0012 if lv == 'full' else 0.0015) for lv in B.LEVELS}
                f['full'] = np.where(sel, -0.001, f['full'])
            mkd, pn = B.store(RID, part, f, ci)
            if mkd is None:
                sys.exit(f'no region: {part} {key}')
            lid = cid if not part.endswith('_l') else f'{cid}@{part}'
            R['marks'][lid] = mkd
            p_, n_ = pn
            L['landmarks'].append({'id': lid, 'card': cid, 'part': part, 'kind': 'area', 'pos': 'G', 'source_label': TAG,
                                   'p': B.r5(p_), 'n': [round(float(x), 3) for x in n_], 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}})
            mc = home.get(entity, {})
            cards.setdefault(cid, {'id': cid, 'type': 'landmark', 'part': entity, 'kind': 'area', 'depth': d.get('depth', 'core'),
                                   'regions': [mc['home']] if mc.get('home') else [],
                                   'names': {'vi': d['vi'], 'vi_alt': list(d.get('alt_vi', [])), 'en': d['en'], 'vi_draft': bool(d.get('draft'))},
                                   'text': {'core': [], 'extra': []}, 'facts': [], 'sources': [{'ref': r} for r in d['sources']],
                                   'source': TAG, 'found_by': 'cartilage shape'})
            print(f'{lid} {mkd["mm2"]} mm2')
    missing = set(D.LANDMARKS) - set(cards)
    if missing:
        sys.exit(f'no rule made {sorted(missing)}')
    Cf['cards'] += list(cards.values())
    I = B.read('content/index.json')   # (entities: the Latin tool and search read this index)
    for cid, c in cards.items():
        I['entities'][cid] = {'pack': RID, 'layer': D.ENTITY_LAYER, 'vi': c['names']['vi'], 'en': c['names']['en'], 'in3d': True,
                              'part': c['part'], 'region': True}
    with open(os.path.join(B.ROOT, 'content/index.json'), 'w', encoding='utf-8') as fh:
        json.dump(I, fh, ensure_ascii=False)
    man = B.read(os.path.join(folder, 'manifest.json'))
    man['landmarks'] = {'file': f'{folder}/landmarks.json', 'count': len(L['landmarks'])}
    B.write_pretty(man, os.path.join(folder, 'manifest.json'))
    B.write_landmarks(L, os.path.join(folder, 'landmarks.json'))
    B.write(R, os.path.join(folder, 'landmark_regions.json'))
    B.write_pretty(Cf, f'content/{RID}/cards.json')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('usage: landmarks.py <data name>')
    main(sys.argv[1])
