"""Joints and spaces on the model (2026-12-17; the person's rule: nothing card-only, anything a card or a relation
names is shown on the model). Every joint and space that the arm, the spine, the ribcage and the leg name in their
relations becomes a landmark card that lies on each bone it joins ("<card>@<part>", card.whole: picking it shows it on
all its bones at once, framed on those bones only: card.frame "own"). One general rule for every joint:

  * where the bone already has a checked landmark for its side of the joint (an articular surface or facet), the
    joint's piece on that bone is that landmark's region (cut to where it faces the other bone when "clip" is set);
  * where it has none, the piece is where the bone faces the other bone of the joint across the joint space
    (its vertices within a few mm of the other bone, the nearest point first, facing it).

A space (the carpal tunnel, the anatomical snuffbox, the thoracic apertures) is painted on the bones that bound it.
Both sides of the ribcage get every piece (paired landmarks on both sides). Idempotent: run again after a model or a
landmark changes. Run tools/pelvis/build_pelvis.py only after this (it skips these records).

    python3 tools/joint_marks/build.py
"""
import json, os, sys
import numpy as np
import trimesh
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'pelvis'))
from geom import region_from_field, region_area_mm2, field_of_mark, decode_runs, r5  # noqa: E402

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
LEVELS = ('full', 'medium', 'low')
TAG = 'made by tools/joint_marks/build.py'
OUT = 0.004            # the field's value outside (m)
Z, K = 0.6, 2          # drawn under the bones' own landmarks, as an area (as the pelvis's joints)
FRONT, BACK, ABOVE = 0.0, 3.1416, 0.6
OUTER_R = -1.5708      # the right limb's outer side (-x) faces theta -pi/2
INNER_R = 1.5708


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def write(obj, p, spaced=False):
    with open(os.path.join(ROOT, p), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(', ', ': ') if spaced else (',', ':'))


def write_landmarks(L, p):
    head = {k: v for k, v in L.items() if k != 'landmarks'}
    lines = ['{'] + [f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)},' for k, v in head.items()] + ['  "landmarks": [']
    rows = [json.dumps(l, ensure_ascii=False) for l in L['landmarks']]
    lines += ['    ' + r + (',' if i < len(rows) - 1 else '') for i, r in enumerate(rows)] + ['  ]', '}']
    with open(os.path.join(ROOT, p), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


def unit(a):
    a = np.asarray(a, dtype=np.float64)
    return a / (np.linalg.norm(a, axis=-1, keepdims=True) + 1e-12)


MESH = {}


def meshes(region):
    if region not in MESH:
        MESH[region] = {}
        for lv in LEVELS:
            scene = trimesh.load(os.path.join(ROOT, f'models/{region}/{region}_{lv}.glb'), process=False)
            MESH[region][lv] = {name: {'v': np.asarray(g.vertices, dtype=np.float64), 'f': np.asarray(g.faces, dtype=np.int64),
                                       'n': unit(np.asarray(g.vertex_normals, dtype=np.float64))} for name, g in scene.geometry.items()}
    return MESH[region]


def part_mesh(part, lv):
    for region in ('upper_limb', 'vertebral_column', 'thorax', 'lower_limb', 'pelvis'):
        m = meshes(region)[lv]
        if part in m:
            return m[part]
    raise KeyError(part)


MARKS = {}


def marks(region):
    if region not in MARKS:
        MARKS[region] = read(f'models/{region}/landmark_regions.json')['marks']
    return MARKS[region]


def mark_field(region, mid, part, lv):
    mk = marks(region)[mid]
    return field_of_mark(part_mesh(part, lv), mk[lv])


def contact_field(part, partners, lv, extra=0.006, face=0.3, cap=None):
    """Where the bone faces its partner bones across the joint space: within (nearest gap + extra) of them, facing
    them. The gap is measured on the full model; the field is made for level lv. Facing: the vertex's normal points
    at the nearest partner point, or (where the two all but touch and that way is unsteady) at that partner's middle."""
    meshes_ = [part_mesh(q, 'full')['v'] for q in partners]
    pv = np.vstack(meshes_)
    owner = np.concatenate([np.full(len(v), k) for k, v in enumerate(meshes_)])
    mids = np.array([v.mean(axis=0) for v in meshes_])
    tree = cKDTree(pv)

    def facing(m):
        d, i = tree.query(m['v'])
        way = unit(pv[i] - m['v'])
        near = d < 0.002
        way[near] = unit(mids[owner[i[near]]] - m['v'][near])
        return d, np.einsum('ij,ij->i', m['n'], way) > face

    full = part_mesh(part, 'full')
    d0, ok0 = facing(full)
    gap = float(d0[ok0].min()) if ok0.any() else float(d0.min())
    thr = gap + extra
    if cap:
        thr = min(thr, cap)
    m = part_mesh(part, lv)
    d, ok = facing(m)
    f = d - thr
    f[~ok] = OUT
    return f, gap


# ---------------------------------------------------------------- the items
def S(sides, fn):
    return [fn(s) for s in sides]


def mk(part, marks_=(), contact=(), clip=False, extra=0.006, fn=None, region=None, cap=None, face=0.3):
    return {'part': part, 'marks': list(marks_), 'contact': list(contact), 'clip': clip, 'extra': extra, 'fn': fn,
            'region': region, 'cap': cap, 'face': face}


CARPALS = ['scaphoid_r', 'lunate_r', 'triquetrum_r', 'pisiform_r', 'trapezium_r', 'trapezoid_r', 'capitate_r', 'hamate_r']
MC = [f'metacarpal_{i}_r' for i in range(1, 6)]
PP = [f'proximal_phalanx_hand_{i}_r' for i in range(1, 6)]
MP = [f'middle_phalanx_hand_{i}_r' for i in range(2, 6)]
DP = [f'distal_phalanx_hand_{i}_r' for i in range(1, 6)]
DISTAL_ROW = ['trapezium_r', 'trapezoid_r', 'capitate_r', 'hamate_r']
TV = [f'vertebra_t{i}' for i in range(1, 13)]
SPINE = ['axis'] + [f'vertebra_c{i}' for i in range(3, 8)] + TV + [f'vertebra_l{i}' for i in range(1, 6)]


def ip_hand():
    out = []
    pairs = [('proximal_phalanx_hand_1_r', 'distal_phalanx_hand_1_r')] + \
            [(f'proximal_phalanx_hand_{i}_r', f'middle_phalanx_hand_{i}_r') for i in range(2, 6)] + \
            [(f'middle_phalanx_hand_{i}_r', f'distal_phalanx_hand_{i}_r') for i in range(2, 6)]
    by = {}
    for a, b in pairs:
        by.setdefault(a, []).append(b)
        by.setdefault(b, []).append(a)
    for p, qs in by.items():
        out.append(mk(p, contact=qs, extra=0.006))
    return out


def neighbours(v):
    i = SPINE.index(v)
    out = []
    if i > 0:
        out.append(SPINE[i - 1])
    out.append(SPINE[i + 1] if i + 1 < len(SPINE) else 'sacrum')
    return out


def facet_pieces():
    out = []
    for v in SPINE:
        if v.startswith('vertebra_l'):
            out.append(mk(v, [f'{v}.superior_articular_facet', f'{v}.inferior_articular_facet']))
            continue
        ids = \
              [f'{v}.superior_articular_process', f'{v}.inferior_articular_process'] if v != 'axis' else \
              ['axis.inferior_articular_process']
        out.append(mk(v, ids, neighbours(v), clip=True, extra=0.006))
    out.append(mk('sacrum', ['sacrum.superior_articular_process'], ['vertebra_l5'], clip=True, extra=0.006))
    return out


def disc_pieces():
    out = []
    for v in SPINE:
        if v.startswith('vertebra_l'):
            out.append(mk(v, [f'{v}.intervertebral_surface']))
        else:
            out.append(mk(v, [f'{v}.body'], neighbours(v), clip=True, extra=0.006))
    return out


def costal(v):
    n = int(v.split('_t')[1])
    if n <= 9:
        return [f'{v}.superior_costal_facet', f'{v}.inferior_costal_facet']
    return [f'{v}.costal_facet']




def tubercle_contact(rib, lv):
    """A rib's side of its costotransverse joint where the rib has no tubercle landmark (ribs I, II and X): where it
    faces the transverse process of its own vertebra, away from its head."""
    n = int(rib.split('_')[1])
    f, _ = contact_field(rib, [f'vertebra_t{n}'], lv, extra=0.006)
    head = mark_field('thorax', f'{rib}.head', rib, lv)
    m = part_mesh(rib, lv)
    hv = m['v'][head < 0]
    if len(hv):
        far = np.linalg.norm(m['v'] - hv.mean(axis=0), axis=1) < 0.012
        f[far] = OUT
    return f


def thoracic_ring(rib, lv, inferior):
    """The border of a rib or costal cartilage that rims a thoracic aperture: for the superior aperture the inner
    border of rib I; for the inferior one the lower border of the ribs XI and XII and of the costal margin."""
    m = part_mesh(rib, lv)
    full = part_mesh(rib, 'full')
    v = m['v']
    if not inferior:
        # inner border: nearest the body's vertical axis in each slice around it (rib I lies almost flat)
        c = np.array([0.0, 0.0, full['v'][:, 2].mean() - 0.02])
        def polar(p):
            q = p - c
            return np.arctan2(q[:, 0], q[:, 2]), np.hypot(q[:, 0], q[:, 2])
        a0, r0 = polar(full['v'])
        a, r = polar(v)
        bins = np.linspace(-np.pi, np.pi, 73)
        b0, b = np.digitize(a0, bins), np.digitize(a, bins)
        lim = np.full(len(bins) + 1, -1.0)
        for k in np.unique(b0):
            lim[k] = r0[b0 == k].min() + 0.004
        f = np.where(lim[b] > 0, r - lim[b], OUT)
        return f
    # lower border: lowest in each slice along the bone
    # along the bone: its longest principal axis (a bounding-box diagonal runs across a left-side bone)
    c0 = full['v'] - full['v'].mean(axis=0)
    axis = np.linalg.svd(c0, full_matrices=False)[2][0]
    t0, t = full['v'] @ axis, v @ axis
    bins = np.linspace(t0.min(), t0.max(), 41)
    b0, b = np.digitize(t0, bins), np.digitize(t, bins)
    lim = np.full(len(bins) + 1, np.nan)
    for k in np.unique(b0):
        lim[k] = full['v'][b0 == k][:, 1].min() + 0.004
    f = np.where(np.isnan(lim[b]), OUT, v[:, 1] - np.nan_to_num(lim[b]))
    f[m['n'][:, 1] > 0.3] = OUT
    return f


def palmar(part, lv):
    """The carpal tunnel: the front (palmar) faces of the carpal bones, between the pisiform and hook of the hamate
    on one side and the scaphoid and trapezium tubercles on the other."""
    m = part_mesh(part, lv)
    f = np.where(m['n'][:, 2] > 0.35, -0.001, OUT)
    # not where the bone meets its neighbours (the triquetrum carries the pisiform on its front: only the facet itself
    # is left out there, the rim round it is the tunnel's wall)
    others = [q for q in CARPALS if q != part]
    if part == 'triquetrum_r':
        others.remove('pisiform_r')
        c, _ = contact_field(part, ['pisiform_r'], lv, extra=0.0005)
        f[c < 0] = OUT
    c, _ = contact_field(part, others, lv, extra=0.002)
    f[c < 0] = OUT
    return f


def snuffbox(part, lv):
    """The floor of the anatomical snuffbox: the scaphoid and the trapezium, where they face out and back on the
    thumb side of the wrist (the right arm's thumb side is -x)."""
    m = part_mesh(part, lv)
    d = unit([-1.0, 0.0, -0.6])
    f = np.where(m['n'] @ d > 0.45, -0.001, OUT)
    others = [q for q in CARPALS + ['radius_r', 'metacarpal_1_r'] if q != part]
    c, _ = contact_field(part, others, lv, extra=0.002)
    f[c < 0] = OUT
    return f


def thorax_sides(fn):
    return [fn('r'), fn('l')]




ITEMS = {
    'upper_limb': {
        'joint.sternoclavicular': ('core', FRONT, [mk('clavicle_r', ['clavicle.sternal_articular_surface'])]),
        'joint.acromioclavicular': ('core', ABOVE, [mk('clavicle_r', ['clavicle.acromial_facet']), mk('scapula_r', ['scapula.clavicular_facet'])]),
        'joint.glenohumeral': ('core', FRONT, [mk('scapula_r', ['scapula.glenoid_cavity']), mk('humerus_r', ['humerus.head'])]),
        'joint.elbow': ('core', FRONT, [mk('humerus_r', ['humerus.capitulum', 'humerus.trochlea']), mk('ulna_r', ['ulna.trochlear_notch']),
                                         mk('radius_r', ['radius.articular_facet_of_head'])]),
        'joint.proximal_radioulnar': ('core', FRONT, [mk('ulna_r', ['ulna.radial_notch']), mk('radius_r', ['radius.articular_circumference'])]),
        'joint.distal_radioulnar': ('core', BACK, [mk('radius_r', ['radius.ulnar_notch']), mk('ulna_r', ['ulna.head'], ['radius_r'], clip=True, extra=0.006)]),
        'joint.radiocarpal': ('core', FRONT, [mk('radius_r', ['radius.carpal_articular_surface']), mk('scaphoid_r', contact=['radius_r']),
                                              mk('lunate_r', contact=['radius_r'])]),
        'joint.carpometacarpal': ('core', FRONT, [mk(m, [m[:-2] + '.base'], DISTAL_ROW, clip=True, extra=0.006) for m in MC] +
                                  [mk(c, contact=MC) for c in DISTAL_ROW]),
        'joint.metacarpophalangeal': ('core', FRONT, [mk(m, [m[:-2] + '.head'], [p], clip=True, extra=0.007) for m, p in zip(MC, PP)] +
                                      [mk(p, [p[:-2] + '.base'], [m], clip=True, extra=0.007) for m, p in zip(MC, PP)]),
        'joint.interphalangeal_hand': ('core', FRONT, ip_hand()),
        'space.carpal_tunnel': ('core', FRONT, [mk(c, fn=palmar) for c in CARPALS]),
        'space.anatomical_snuffbox': ('core', OUTER_R, [mk('scaphoid_r', fn=snuffbox), mk('trapezium_r', fn=snuffbox)]),
    },
    'vertebral_column': {
        'joint.atlanto_occipital': ('core', FRONT, [mk('atlas', ['atlas.superior_articular_surface'])]),
        'joint.atlanto_axial_lateral': ('core', FRONT, [mk('atlas', ['atlas.inferior_articular_surface']), mk('axis', ['axis.superior_articular_facet'])]),
        'joint.atlanto_axial_median': ('core', ABOVE, [mk('atlas', ['atlas.facet_for_dens']),
                                                     mk('axis', ['axis.anterior_articular_facet_of_dens', 'axis.posterior_articular_facet_of_dens'])]),
        'joint.facet': ('core', BACK, facet_pieces()),
        'joint.intervertebral': ('core', OUTER_R, disc_pieces() + [mk('sacrum', ['sacrum.base'], ['vertebra_l5'], clip=True, extra=0.006)]),
        'joint.uncovertebral': ('all', FRONT, [mk(f'vertebra_c{i}', [f'vertebra_c{i}.uncinate_process']) for i in range(3, 8)]),
        'joint.costovertebral': ('core', OUTER_R, [mk(v, costal(v)) for v in TV]),
        'joint.costotransverse': ('core', BACK, [mk(f'vertebra_t{i}', [f'vertebra_t{i}.transverse_costal_facet']) for i in range(1, 11)]),
        'joint.lumbosacral': ('core', OUTER_R, [mk('vertebra_l5', contact=['sacrum'], extra=0.006), mk('sacrum', contact=['vertebra_l5'], extra=0.006)]),
        'joint.sacrococcygeal': ('core', BACK, [mk('sacrum', ['sacrum.apex']), mk('coccyx', ['coccyx.base'])]),
        'joint.sacroiliac': ('core', BACK, [mk('sacrum', ['sacrum.auricular_surface'])]),
    },
    'thorax': {
        'joint.costovertebral': ('core', BACK, sum((thorax_sides(lambda s, n=n: mk(f'rib_{n}_{s}', [f'rib_{n}_{s}.head']))
                                                       for n in range(1, 13)), []) +
                                 [mk(v, costal(v), region='vertebral_column') for v in TV]),
        'joint.costotransverse': ('core', BACK, sum((thorax_sides(lambda s, n=n: mk(f'rib_{n}_{s}', [f'rib_{n}_{s}.tubercle']))
                                                     for n in range(3, 10)), []) +
                                  sum((thorax_sides(lambda s, n=n: mk(f'rib_{n}_{s}', fn=tubercle_contact)) for n in (1, 2, 10)), []) +
                                  [mk(f'vertebra_t{i}', [f'vertebra_t{i}.transverse_costal_facet'], region='vertebral_column') for i in range(1, 11)]),
        'joint.interchondral': ('all', FRONT, sum((thorax_sides(lambda s, n=n: mk(f'cartilage.costal_{n}_{s}',
                                                   contact=[f'cartilage.costal_{k}_{s}' for k in (n - 1, n + 1) if 6 <= k <= 9], extra=0.005))
                                                   for n in range(6, 10)), [])),
        'joint.manubriosternal': ('core', FRONT, [mk('manubrium', contact=['sternum_body'], extra=0.006), mk('sternum_body', contact=['manubrium'], extra=0.006)]),
        'joint.xiphisternal': ('core', FRONT, [mk('xiphoid_process', ['xiphoid_process.xiphisternal_joint']),
                                                 mk('sternum_body', contact=['xiphoid_process'], extra=0.006)]),
        'joint.sternocostal': ('core', FRONT, [mk('manubrium', ['manubrium.costal_notches']), mk('sternum_body', ['sternum_body.costal_notches'])] +
                               sum((thorax_sides(lambda s, n=n: mk(f'cartilage.costal_{n}_{s}', contact=['manubrium', 'sternum_body'], extra=0.006))
                                    for n in range(1, 8)), [])),
        'space.superior_thoracic_aperture': ('core', ABOVE, [mk('manubrium', ['manubrium.jugular_notch'])] +
                                             thorax_sides(lambda s: mk(f'rib_1_{s}', fn=lambda p, lv: thoracic_ring(p, lv, False))) +
                                             [mk('vertebra_t1', fn=lambda p, lv: top_face(p, lv, up=True), region='vertebral_column')]),
        'space.inferior_thoracic_aperture': ('core', FRONT, [mk('xiphoid_process', ['xiphoid_process.xiphisternal_joint'])] +
                                             sum((thorax_sides(lambda s, q=q: mk(f'{q}_{s}', fn=lambda p, lv: thoracic_ring(p, lv, True)))
                                                  for q in ('rib_11', 'rib_12', 'cartilage.costal_7', 'cartilage.costal_8', 'cartilage.costal_9',
                                                            'cartilage.costal_10')), []) +
                                             [mk('vertebra_t12', fn=lambda p, lv: top_face(p, lv, up=False), region='vertebral_column')]),
    },
    'lower_limb': {
        'joint.hip': ('core', FRONT, [mk('hip_bone_r', ['hip_bone.lunate_surface']), mk('femur_r', ['femur.head'])]),
        'joint.knee': ('core', FRONT, [mk('femur_r', ['femur.medial_condyle', 'femur.lateral_condyle'], ['tibia_r'], clip=True, extra=0.006),
                                       mk('femur_r', ['femur.patellar_surface']), mk('patella_r', ['patella.articular_surface']),
                                       mk('tibia_r', ['tibia.superior_articular_surface'])]),
        'joint.superior_tibiofibular': ('core', OUTER_R, [mk('tibia_r', ['tibia.fibular_articular_facet']), mk('fibula_r', ['fibula.head_articular_facet'])]),
        'joint.inferior_tibiofibular': ('core', OUTER_R, [mk('tibia_r', ['tibia.fibular_notch']), mk('fibula_r', contact=['tibia_r'], extra=0.006, cap=0.012)]),
        'joint.ankle': ('core', FRONT, [mk('tibia_r', ['tibia.inferior_articular_surface']), mk('tibia_r', ['tibia.medial_malleolus'], ['talus_r'], clip=True, extra=0.006),
                                        mk('fibula_r', ['fibula.malleolar_articular_facet']), mk('talus_r', contact=['tibia_r', 'fibula_r'], extra=0.006)]),
        'joint.subtalar': ('core', OUTER_R, [mk('talus_r', contact=['calcaneus_r'], extra=0.006), mk('calcaneus_r', contact=['talus_r'], extra=0.006)]),
        'joint.talonavicular': ('core', INNER_R, [mk('talus_r', contact=['navicular_r']), mk('navicular_r', contact=['talus_r'])]),
        'joint.calcaneocuboid': ('core', OUTER_R, [mk('calcaneus_r', contact=['cuboid_r']), mk('cuboid_r', contact=['calcaneus_r'])]),
        'joint.cuneonavicular': ('core', INNER_R, [mk('navicular_r', contact=['medial_cuneiform_r', 'intermediate_cuneiform_r', 'lateral_cuneiform_r'])] +
                                 [mk(c, contact=['navicular_r']) for c in ('medial_cuneiform_r', 'intermediate_cuneiform_r', 'lateral_cuneiform_r')]),
        'joint.cuneocuboid': ('all', OUTER_R, [mk('lateral_cuneiform_r', contact=['cuboid_r']), mk('cuboid_r', contact=['lateral_cuneiform_r'])]),
        'joint.tarsometatarsal_1': ('core', INNER_R, [mk('medial_cuneiform_r', contact=['metatarsal_1_r']), mk('metatarsal_1_r', contact=['medial_cuneiform_r'])]),
        'joint.tarsometatarsal_2': ('core', ABOVE, [mk('metatarsal_2_r', contact=['medial_cuneiform_r', 'intermediate_cuneiform_r', 'lateral_cuneiform_r'])] +
                                    [mk(c, contact=['metatarsal_2_r']) for c in ('medial_cuneiform_r', 'intermediate_cuneiform_r', 'lateral_cuneiform_r')]),
        'joint.tarsometatarsal_3': ('core', ABOVE, [mk('lateral_cuneiform_r', contact=['metatarsal_3_r']), mk('metatarsal_3_r', contact=['lateral_cuneiform_r'])]),
        'joint.tarsometatarsal_4_5': ('core', OUTER_R, [mk('cuboid_r', contact=['metatarsal_4_r', 'metatarsal_5_r'])] +
                                      [mk(m, contact=['cuboid_r']) for m in ('metatarsal_4_r', 'metatarsal_5_r')]),
        'joint.intermetatarsal_2_3': ('all', ABOVE, [mk('metatarsal_2_r', contact=['metatarsal_3_r'], cap=0.006), mk('metatarsal_3_r', contact=['metatarsal_2_r'], cap=0.006)]),
        'joint.intermetatarsal_3_4': ('all', ABOVE, [mk('metatarsal_3_r', contact=['metatarsal_4_r'], cap=0.006), mk('metatarsal_4_r', contact=['metatarsal_3_r'], cap=0.006)]),
        **{f'joint.metatarsophalangeal_{i}': ('core', ABOVE, [mk(f'metatarsal_{i}_r', contact=[f'proximal_phalanx_{i}_r']),
                                                              mk(f'proximal_phalanx_{i}_r', contact=[f'metatarsal_{i}_r'])]) for i in range(1, 6)},
        'joint.proximal_interphalangeal_3': ('core', ABOVE, [mk('proximal_phalanx_3_r', contact=['middle_phalanx_3_r']), mk('middle_phalanx_3_r', contact=['proximal_phalanx_3_r'])]),
        'joint.pubic_symphysis': ('core', FRONT, [mk('hip_bone_r', ['hip_bone.symphysial_surface'])]),
        'joint.sacroiliac': ('core', BACK, [mk('hip_bone_r', ['hip_bone.auricular_surface'])]),
        'space.greater_sciatic_foramen': ('core', BACK, [mk('hip_bone_r', ['hip_bone.greater_sciatic_notch'])]),
        'space.lesser_sciatic_foramen': ('core', BACK, [mk('hip_bone_r', ['hip_bone.lesser_sciatic_notch'])]),
        'space.popliteal_fossa': ('core', BACK, [mk('femur_r', ['femur.popliteal_surface'])]),
        'space.prepatellar_bursa': ('all', FRONT, [mk('patella_r', ['patella.anterior_surface'])]),
    },
}


def top_face(part, lv, up=True):
    """The top (or bottom) face of a vertebral body: the body's vertices facing up (down), in its upper (lower) part."""
    m = part_mesh(part, lv)
    body = mark_field('vertebral_column', f'{part}.body', part, lv)
    s = 1 if up else -1
    f = np.where((body < 0) & (s * m['n'][:, 1] > 0.6), -0.001, OUT)
    return f


# names of joints that have no checked name of their own (the leg's small foot joints: their rows are named by their
# bones); single-source VI names, marked vi_draft
NAMES = {
    'joint.talonavicular': ('khớp sên – ghe', 'talonavicular joint'),
    'joint.calcaneocuboid': ('khớp gót – hộp', 'calcaneocuboid joint'),
    'joint.cuneonavicular': ('khớp chêm – ghe', 'cuneonavicular joint'),
    'joint.cuneocuboid': ('khớp chêm – hộp', 'cuneocuboid joint'),
    'joint.tarsometatarsal_1': ('khớp cổ chân – đốt bàn chân I', 'first tarsometatarsal joint'),
    'joint.tarsometatarsal_2': ('khớp cổ chân – đốt bàn chân II', 'second tarsometatarsal joint'),
    'joint.tarsometatarsal_3': ('khớp cổ chân – đốt bàn chân III', 'third tarsometatarsal joint'),
    'joint.tarsometatarsal_4_5': ('khớp cổ chân – đốt bàn chân IV và V', 'fourth and fifth tarsometatarsal joints'),
    'joint.intermetatarsal_2_3': ('khớp gian đốt bàn chân II – III', 'intermetatarsal joint between metatarsals II and III'),
    'joint.intermetatarsal_3_4': ('khớp gian đốt bàn chân III – IV', 'intermetatarsal joint between metatarsals III and IV'),
    **{f'joint.metatarsophalangeal_{i}': (f'khớp đốt bàn chân – đốt ngón chân {r}', f'metatarsophalangeal joint of toe {r}')
       for i, r in zip(range(1, 6), ('I', 'II', 'III', 'IV', 'V'))},
    'joint.proximal_interphalangeal_3': ('khớp gian đốt gần ngón chân III', 'proximal interphalangeal joint of toe III'),
}


def content_id(part):
    for s in ('_r', '_l'):
        if part.endswith(s):
            return part[:-2]
    return part


def field_of(region, spec, lv):
    part = spec['part']
    home = spec['region'] or region
    fs = []
    if spec['fn'] and not spec['marks']:
        return spec['fn'](part, lv)
    if spec['marks']:
        fm = np.min([mark_field(home, mid, part, lv) for mid in spec['marks']], axis=0)
        fs.append(fm)
    if spec['contact'] and (spec['clip'] or not spec['marks']):
        fc, _ = contact_field(part, spec['contact'], lv, extra=spec['extra'], cap=spec['cap'], face=spec['face'])
        fs.append(fc)
    if spec['fn']:
        fs.append(spec['fn'](part, lv))
    if len(fs) == 1:
        return fs[0]
    return np.max(fs, axis=0)   # inside all of them


def build_region(region, items):
    """The records and marks of one region's joints and spaces."""
    recs, out_marks, report = [], {}, []
    for ci, (card, (depth, view, specs)) in enumerate(items.items()):
        # several specs on one part (the knee's femur) are joined into one piece
        by_part = {}
        for spec in specs:
            by_part.setdefault(spec['part'], []).append(spec)
        for part, group in by_part.items():
            lid = f'{card}@{part}'
            mkd = {'z': Z, 'k': K, 'c': (ci * 5) % 12}
            fulls = {}
            for lv in LEVELS:
                f = np.min([field_of(region, s, lv) for s in group], axis=0)
                reg = region_from_field(part_mesh(part, lv), f, soft_mm=1.0)
                grow = 0
                while lv != 'full' and not reg and grow < 6:   # a light model's coarser mesh: grown a mm at a time
                    grow += 1
                    reg = region_from_field(part_mesh(part, lv), f - grow * 0.001, soft_mm=1.0)
                fulls[lv] = f
                assert reg, (card, part, lv)
                mkd[lv] = reg
            mf = part_mesh(part, 'full')
            inside = np.nonzero(fulls['full'] < 0)[0]
            assert len(inside), (card, part)
            c = mf['v'][inside].mean(axis=0)
            vi = inside[np.argmin(np.linalg.norm(mf['v'][inside] - c, axis=1))]
            p, n = mf['v'][vi], mf['n'][vi]
            mkd['a'] = [[*r5(p), *[round(float(x), 3) for x in n]]]
            mkd['mm2'] = round(region_area_mm2(mf, fulls['full']), 1)
            out_marks[lid] = mkd
            recs.append({'id': lid, 'card': card, 'part': part, 'kind': 'area', 'pos': 'G', 'source_label': TAG,
                         'p': r5(p), 'n': [round(float(x), 3) for x in n], 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}})
            report.append((lid, mkd['mm2']))
    return recs, out_marks, report


def said(f, C):
    """A checked sentence on the joint's card. Where it is said of one bone's surface and starts with that surface's
    name ("Mặt khớp áp vào ..."), it is led by the bone's name so it reads on its own: "Xương bánh chè: mặt khớp áp
    vào ..." (the words are the fact's own)."""
    vi, en = f['text']['vi'], f['text']['en']
    about = f.get('about') or ''
    bone, place = C.get(about.split('.')[0]), C.get(about)
    if bone and place and '.' in about and vi.lower().startswith(place['names']['vi'].lower()) \
            and bone['names']['vi'].lower() not in vi.lower():
        low = lambda t: t[0].lower() + t[1:] if len(t) > 1 and not (t[1].isdigit() or t[1].isupper()) else t
        vi = bone['names']['vi'][0].upper() + bone['names']['vi'][1:] + ': ' + low(vi)
        en = bone['names']['en'][0].upper() + bone['names']['en'][1:] + ': ' + low(en)
    return {'vi': vi, 'en': en, 'facts_in_text': [f['id']]}


def card_of(region, cid, depth, view, specs, ents, F, C):
    """The card: the joint's names, and the checked sentences its relation rows already use (those naming the joint
    first, at most three)."""
    e = ents.get(cid) or {'names': {k: INDEX['entities'][cid][k] for k in ('vi', 'en')}}
    names = e['names']
    vi, en = NAMES.get(cid, (names.get('vi'), names.get('en')))
    draft = cid in NAMES or e.get('vi_status') != 'checked'
    rel = read(f'content/{region}/relations.json')['relations']
    fids = []
    for r in rel:
        if r.get('b') == cid and r.get('fact') and r['fact'] not in fids:
            fids.append(r['fact'])
    facts = [F[f] for f in fids if f in F and F[f].get('status') == 'cross_checked']
    facts.sort(key=lambda f: (vi or '') not in f['text']['vi'])
    facts = facts[:3]
    bones = [content_id(s['part']) for s in specs if not s['region'] or s['region'] == region]
    bones = [b for i, b in enumerate(bones) if b not in bones[:i]]
    homes = []
    for b in bones:
        h = C.get(b, {}).get('home')
        if h and h not in homes:
            homes.append(h)
    card = {'id': cid, 'type': 'landmark', 'part': bones[0], 'kind': 'area', 'depth': depth, 'regions': homes, 'whole': True,
            'frame': 'own', 'names': {'vi': vi, 'vi_alt': [], 'en': en, 'vi_draft': draft},
            'text': {'core': [said(f, C) for f in facts], 'extra': []},
            'facts': [f['id'] for f in facts], 'contains': [], 'view': [view, 1.35 if view != ABOVE else ABOVE], 'source': TAG}
    if view == ABOVE:
        card['view'] = [0.0, ABOVE]
    return card


INDEX = None


def main():
    global INDEX
    I = INDEX = read('content/index.json')
    for region, items in ITEMS.items():
        L = read(f'models/{region}/landmarks.json')
        R = read(f'models/{region}/landmark_regions.json')
        keep = [l for l in L['landmarks'] if l.get('source_label') != TAG]
        for k in [k for k, m in R['marks'].items() if k.split('@')[0] in items and '@' in k]:
            del R['marks'][k]
        recs, new_marks, report = build_region(region, items)
        L['landmarks'] = keep + recs
        R['marks'].update(new_marks)
        write_landmarks(L, f'models/{region}/landmarks.json')
        write(R, f'models/{region}/landmark_regions.json')
        man = read(f'models/{region}/manifest.json')
        if isinstance(man.get('landmarks'), dict) and 'count' in man['landmarks']:
            man['landmarks']['count'] = len(L['landmarks'])
            with open(os.path.join(ROOT, f'models/{region}/manifest.json'), 'w', encoding='utf-8') as f:
                json.dump(man, f, ensure_ascii=False, indent=1)
        # content: the cards, and the search index (the joint is now in 3D, with a painted region)
        Cf = read(f'content/{region}/cards.json')
        F = {f['id']: f for f in read(f'content/{region}/facts.json')['facts']}
        E = read(f'content/{region}/entities.json')
        ents = {e['id']: e for e in (E['entities'] if isinstance(E.get('entities'), list) else E.get('entities', {}).values())}
        Cf['cards'] = [c for c in Cf['cards'] if c['id'] not in items]
        C = {c['id']: c for c in Cf['cards']}
        for cid, (depth, view, specs) in items.items():
            card = card_of(region, cid, depth, view, specs, ents, F, C)
            Cf['cards'].append(card)
            ent = I['entities'].get(cid)
            if ent is not None:
                ent.update({'in3d': True, 'region': True})
                if ent.get('unnamed') and cid in NAMES:
                    pass   # the relation rows stay named by their bones; the card has its own name
        write(Cf, f'content/{region}/cards.json')
        print(region, len(recs), 'pieces;', ', '.join(f'{a} {b}' for a, b in report))
    write(I, 'content/index.json', spaced=True)
    pelvis_left()


def pelvis_left():
    """The leg + pelvis view shows both hip bones (the left one from the pelvis): a leg joint's piece on the right hip
    bone gets its mirror on the left one, made from the pelvis's own mirrored landmark (the hip joint: the left
    lunate surface). Kept in the pelvis's files; drawn only where the card is (the leg + pelvis view). Pieces the
    pelvis already has (its own joints and foramina) are left as they are. Run after tools/pelvis/build_pelvis.py."""
    L = read('models/pelvis/landmarks.json')
    R = read('models/pelvis/landmark_regions.json')
    L['landmarks'] = [l for l in L['landmarks'] if l.get('source_label') != TAG]
    have = {l['id'] for l in L['landmarks']}
    added = []
    for card, (depth, view, specs) in ITEMS['lower_limb'].items():
        for spec in specs:
            lid = f'{card}@hip_bone_l'
            if spec['part'] != 'hip_bone_r' or lid in have or not spec['marks'] or spec['contact'] or spec['fn']:
                continue
            mkd = {'z': Z, 'k': K, 'c': (list(ITEMS['lower_limb']).index(card) * 5) % 12}
            fulls = {}
            for lv in LEVELS:
                f = np.min([field_of_mark(part_mesh('hip_bone_l', lv), R['marks'][f'{m}@hip_bone_l'][lv]) for m in spec['marks']], axis=0)
                fulls[lv] = f
                mkd[lv] = region_from_field(part_mesh('hip_bone_l', lv), f, soft_mm=1.0)
                assert mkd[lv], (card, lv)
            mf = part_mesh('hip_bone_l', 'full')
            inside = np.nonzero(fulls['full'] < 0)[0]
            c = mf['v'][inside].mean(axis=0)
            vi = inside[np.argmin(np.linalg.norm(mf['v'][inside] - c, axis=1))]
            p, n = mf['v'][vi], mf['n'][vi]
            mkd['a'] = [[*r5(p), *[round(float(x), 3) for x in n]]]
            mkd['mm2'] = round(region_area_mm2(mf, fulls['full']), 1)
            R['marks'][lid] = mkd
            L['landmarks'].append({'id': lid, 'card': card, 'part': 'hip_bone_l', 'kind': 'area', 'pos': 'G', 'source_label': TAG,
                                   'p': r5(p), 'n': [round(float(x), 3) for x in n], 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}})
            added.append(lid)
    keep = {l['id'] for l in L['landmarks']}
    for k in [k for k in R['marks'] if k.split('@')[0] in ITEMS['lower_limb'] and k not in keep]:
        del R['marks'][k]
    write(L, 'models/pelvis/landmarks.json', spaced=True)   # (the pelvis's own one-line layout)
    write(R, 'models/pelvis/landmark_regions.json')
    print('pelvis (left hip bone):', ', '.join(added) or 'none')


if __name__ == '__main__':
    main()
