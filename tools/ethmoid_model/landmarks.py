"""Detailed ethmoid, step 5: the ethmoid's landmarks on the new mesh.
  a) the 14 regions the PC tool made on the old block are painted again (same ids, colours, drawing order):
     the bone's own parts from the triangle sets of the fit (data/regions_full.npz), the joints from the contacts
     with each neighbour (both sides of each joint: the neighbour's side is painted again too);
  b) four new landmark cards: middle and superior nasal conchae, uncinate process, ethmoidal bulla (both sides in
     one mark, a name spot on each side), with names and two-publisher facts.
Then rerun (they copy from these): tools/skull_extras/build.py, tools/audit_gaps/skull.py,
tools/teeth_occlusion/build.py, tools/skull_questions/build.py, tools/baked_lines/bake.py.
Idempotent. Run: python3 -I tools/ethmoid_model/landmarks.py"""
import json, os, sys
import numpy as np, trimesh
from scipy.spatial import cKDTree
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'tools', 'skull_extras'))
import sk  # noqa
from sk import LEVELS, region_from_field, region_area_mm2, r5, unit  # noqa
sys.path.insert(0, os.path.join(ROOT, 'tools', 'skull_extras'))
from build import read, write, write_landmarks  # noqa
sys.path.insert(0, HERE)
from content_ethmoid import SOURCES, ITEMS  # noqa
PART = 'ethmoid_bone'
LABEL = 'made by tools/ethmoid_model/landmarks.py'
RG = np.load(os.path.join(HERE, 'data', 'regions_full.npz'))
M = sk.load()
E = M['full'][PART]
FULL_TREE = cKDTree(E['v'])

# the bone's own parts: mark id -> triangle sets of the fit (union), optional filter
OWN = {
    'ethmoid_bone.cribriform_plate': ['cribriform_plate'],
    'ethmoid_bone.perpendicular_plate': ['perpendicular_plate'],
    'ethmoid_bone.crista_galli': ['crista_galli'],
    'ethmoid_bone.orbital_plate': ['orbital_plate_l', 'orbital_plate_r'],
    'ethmoid_bone.labyrinth': ['ethmoidal_labyrinth_l', 'ethmoidal_labyrinth_r'],
    # the floor of the anterior cranial fossa on the ethmoid: the upper faces of the cribriform plate and crista galli
    'space.anterior_cranial_fossa@ethmoid_bone': ['cribriform_plate', 'crista_galli'],
}
UP_ONLY = {'space.anterior_cranial_fossa@ethmoid_bone'}
# joints: mark card -> neighbour parts
JOINTS = {
    'joint.sphenoethmoidal_suture': ['sphenoid_bone'],
    'joint.frontoethmoidal_suture': ['frontal_bone'],
    'joint.lacrimal_ethmoid': ['lacrimal_bone_l', 'lacrimal_bone_r'],
    'joint.ethmoidomaxillary_suture': ['maxilla_l', 'maxilla_r'],
    'joint.palatoethmoidal_suture': ['palatine_bone_l', 'palatine_bone_r'],
    'joint.vomer_ethmoid': ['vomer'],
    'joint.nasal_ethmoid': ['nasal_bone_l', 'nasal_bone_r'],
    'joint.concha_ethmoid': ['inferior_nasal_concha_l', 'inferior_nasal_concha_r'],
}
NEW = {   # new card -> (fit sets, camera side when selected)
    'ethmoid_bone.middle_nasal_concha': (['middle_nasal_concha_l', 'middle_nasal_concha_r'], [0, -0.45, 0.89]),
    'ethmoid_bone.superior_nasal_concha': (['superior_nasal_concha_l', 'superior_nasal_concha_r'], [0, -0.3, -0.95]),
    'ethmoid_bone.uncinate_process': (['uncinate_process_l', 'uncinate_process_r'], [0, -0.6, 0.8]),
    'ethmoid_bone.ethmoidal_bulla': (['ethmoidal_bulla_l', 'ethmoidal_bulla_r'], [0, -0.6, 0.8]),
}
COLOURS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 11]
REACH = 0.001      # a joint is painted where the bones are within the closest gap + 1 mm


def own_field_full(sets, up_only=False):
    tri = np.unique(np.concatenate([RG[s] for s in sets]))
    ins = np.zeros(len(E['v']), bool); ins[np.unique(E['f'][tri].ravel())] = True
    if up_only:
        ins &= unit(E['n'])[:, 1] > 0.2
    I, O = np.nonzero(ins)[0], np.nonzero(~ins)[0]
    f = np.zeros(len(E['v']))
    f[I] = -cKDTree(E['v'][O]).query(E['v'][I])[0]
    f[O] = cKDTree(E['v'][I]).query(E['v'][O])[0]
    return f


def at_level(f_full, lv):
    """a field on the full mesh, read on another level's vertices (nearest full vertex)"""
    if lv == 'full':
        return f_full
    return f_full[FULL_TREE.query(M[lv][PART]['v'])[1]]


_SAMPLES = {}


def dist_to(lv, frm, to):
    pts = M[lv][frm]['v']
    if to == PART:   # the dense ethmoid: nearest of 400k points spread over its surface (about 0.1 mm apart)
        if lv not in _SAMPLES:
            _SAMPLES[lv] = cKDTree(np.vstack([M[lv][PART]['mesh'].sample(400000, seed=1), M[lv][PART]['v']]))
        return _SAMPLES[lv].query(pts)[0]
    q = M[lv][to]['mesh']
    return np.concatenate([trimesh.proximity.closest_point(q, pts[c:c + 3000])[1] for c in range(0, len(pts), 3000)])


def joint_fields(lv, nbs):
    """field on the ethmoid (union over neighbours) and on each neighbour"""
    fe = np.full(len(M[lv][PART]['v']), np.inf); fn = {}
    for nb in nbs:
        de = dist_to(lv, PART, nb); dn = dist_to(lv, nb, PART)
        t = min(de.min(), dn.min()) + REACH
        fe = np.minimum(fe, de - t); fn[nb] = dn - t
    return fe, fn


def anchors(part, f, lv='full'):
    """name spots: one per side when the region lies on both sides (|x| > 4 mm), else one; the inside vertex nearest
    the region's (side's) middle, with its normal"""
    v, n = M[lv][part]['v'], unit(M[lv][part]['n'])
    ins = np.nonzero(f < 0)[0]
    groups = [ins[v[ins, 0] < -0.004], ins[v[ins, 0] > 0.004]]
    if not (len(groups[0]) and len(groups[1])):
        groups = [ins]
    out = []
    for g in groups:
        c = v[g].mean(0); i = g[np.argmin(((v[g] - c) ** 2).sum(1))]
        out.append((v[i], n[i]))
    return out


def mark_of(part, fields, old=None, zk=None, c=None):
    """fields: level -> field (metres, < 0 inside) on that level's mesh of `part`"""
    mk = dict(old or {})
    for k in LEVELS:
        mk.pop(k, None)
    if zk:
        mk['z'], mk['k'] = zk
    if c is not None:
        mk['c'] = c
    an = anchors(part, fields['full'])
    mk['a'] = [[*r5(p), *[round(float(x), 3) for x in unit(nn)]] for p, nn in an]
    mk['mm2'] = int(round(region_area_mm2(M['full'][part], fields['full'])))
    regs = {}
    for lv in LEVELS:
        g = fields[lv]
        for grow in np.arange(0, 0.0035, 0.0005):   # a coarse level grows by whole triangles until it covers 0.6 of the area
            reg = region_from_field(M[lv][part], np.where(g < 0.0039, g - grow, g), soft_mm=1.2)
            if reg and region_area_mm2(M[lv][part], np.where(g < 0.0039, g - grow, g)) >= 0.6 * max(mk['mm2'], 1):
                break
        assert reg, (part, lv)
        regs[lv] = reg
    return mk, regs, an


def main():
    L = read('models/skull/landmarks.json'); R = {lv: read(f'models/skull/landmark_regions_{lv}.json') for lv in LEVELS}
    ent = {l['id']: l for l in L['landmarks']}
    done = {}

    def put(eid, part, kind, fields, n_view=None, zk=None, c=None):
        old = R['full']['marks'].get(eid)
        mk, regs, an = mark_of(part, fields, old, zk, c)
        for lv in LEVELS:
            R[lv]['marks'][eid] = {**mk, lv: regs[lv]}
        e = ent.get(eid) or {'id': eid, 'card': eid.split('@')[0], 'part': part, 'kind': kind, 'pos': 'G'}
        e.update({'source_label': LABEL, 'p': r5(an[0][0]), 'n': [round(float(x), 3) for x in unit(n_view if n_view is not None else an[0][1])],
                  'raw_gap_mm': 0.0, 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}})
        done[eid] = (e, mk['mm2'])

    for eid, sets in OWN.items():
        ff = own_field_full(sets, eid in UP_ONLY)
        put(eid, PART, ent[eid]['kind'], {lv: at_level(ff, lv) for lv in LEVELS}, n_view=ent[eid]['n'])
    for card, nbs in JOINTS.items():
        per = {lv: joint_fields(lv, nbs) for lv in LEVELS}
        put(f'{card}@{PART}', PART, 'line', {lv: per[lv][0] for lv in LEVELS})
        for nb in nbs:
            put(f'{card}@{nb}', nb, 'line', {lv: per[lv][1][nb] for lv in LEVELS})
    for i, (cid, (sets, view)) in enumerate(NEW.items()):
        ff = own_field_full(sets)
        put(cid, PART, 'area', {lv: at_level(ff, lv) for lv in LEVELS}, n_view=view, zk=(round(-0.6 + 0.001 * i, 4), 1), c=COLOURS[(i + 3) % len(COLOURS)])

    # landmarks.json: replace in place; new ones after the last ethmoid entry
    out = []
    for l in L['landmarks']:
        out.append(done.pop(l['id'])[0] if l['id'] in done else l)
    last = max(i for i, l in enumerate(out) if l['part'] == PART)
    out[last + 1:last + 1] = [e for e, _ in done.values()]
    L['landmarks'] = out
    write_landmarks(L, 'models/skull/landmarks.json')
    for lv in LEVELS:
        write(R[lv], f'models/skull/landmark_regions_{lv}.json')
    content()
    print('ethmoid landmarks:', ', '.join(f"{k} {R['full']['marks'][k]['mm2']} mm2" for k in sorted(R['full']['marks']) if PART in k or k.startswith('ethmoid_bone.')))


def content():
    src = read('content/sources.json'); have = {s['id'] for s in src['sources']}
    src['sources'] += [s for s in SOURCES if s['id'] not in have]
    write(src, 'content/sources.json', spaced=True)
    known = {s['id']: s for s in src['sources']}
    F = read('content/skull/facts.json'); C = read('content/skull/cards.json'); Et = read('content/skull/entities.json')
    I = read('content/index.json'); A = read('content/alt_names.json')
    ids = set(ITEMS)
    F['facts'] = [f for f in F['facts'] if f['about'] not in ids]
    C['cards'] = [c for c in C['cards'] if c['id'] not in ids]
    Et['entities'] = [e for e in Et['entities'] if e['id'] not in ids]
    for cid, (depth, names, facts) in ITEMS.items():
        fids = []
        for kind, vi, en, refs in facts:
            assert len({known[r]['publisher'] for r in refs}) >= 2, (cid, kind, 'needs two independent publishers')
            fid = f'f.x.{cid}.{kind}'; fids.append((fid, vi, en))
            F['facts'].append({'id': fid, 'about': cid, 'kind': kind, 'text': {'vi': vi, 'en': en}, 'depth': depth,
                               'status': 'cross_checked', 'sources': [{'ref': r} for r in refs], 'neighbours': []})
        C['cards'].append({'id': cid, 'type': 'landmark', 'part': PART, 'kind': 'area', 'depth': depth, 'regions': ['neurocranium'],
                           'names': names, 'text': {'core': [{'vi': vi, 'en': en, 'facts_in_text': [fid]} for fid, vi, en in fids], 'extra': []},
                           'facts': [f[0] for f in fids], 'contains': []})
        Et['entities'].append({'id': cid, 'layer': 'bone', 'part': PART, 'names': {'vi': names['vi'], 'vi_alt': names['vi_alt'], 'en': names['en']},
                               'vi_status': 'checked'})
        I['entities'][cid] = {'pack': 'skull', 'layer': 'bone', 'vi': names['vi'], 'en': names['en'], 'in3d': True, 'part': PART, 'region': True}
        if names['vi_alt']:
            A['names'].setdefault(cid, {})['vi'] = list(names['vi_alt'])
        else:
            A['names'].pop(cid, None)
    write(F, 'content/skull/facts.json'); write(C, 'content/skull/cards.json'); write(Et, 'content/skull/entities.json')
    write(I, 'content/index.json', spaced=True); write(A, 'content/alt_names.json', spaced=True)


if __name__ == '__main__':
    main()
