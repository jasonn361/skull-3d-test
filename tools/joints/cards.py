"""Joint cards for the textbook joints that had none (2026-12-18; the rule: every joint a movement or a relation
names has its own card, shown on the model on every bone it joins, on both sides where the model has both sides).
The pieces are made as tools/joint_marks/build.py makes its own (the same rule: the bone's own checked joint surface,
or else where the bone faces the other bone across the joint space), under this tool's own label, so that either tool
can be run again without touching the other's records.

  foot    the interphalangeal joint of the great toe, the proximal (II, IV, V) and distal (II-V) interphalangeal
          joints, the intercuneiform joints, the intermetatarsal joint IV-V
  hand    the midcarpal joint, the intercarpal joints, the pisiform joint, the intermetacarpal joints, the
          carpometacarpal joint of the thumb
  thorax  the costochondral joints (both sides)
  skull   the temporomandibular joint (both sides), the dento-alveolar joints (the tooth sockets of both jaws)

A card's sentences are checked sentences the region already shows (two agreeing sources). (Six joints had none until
2026-12-22: f.joint.<name>.* in the region's facts.json.) Its bones' Relations rows name the joint: tools/relations/check.mjs
says when one is missing. Vietnamese names are drafts unless a book in the project's list has them. Idempotent.

    python3 tools/joints/cards.py        (then python3 tools/joints/build.py, which points each joint at its card)
"""
import importlib.util, json, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
spec = importlib.util.spec_from_file_location('joint_marks', os.path.join(ROOT, 'tools/joint_marks/build.py'))
jm = importlib.util.module_from_spec(spec)
spec.loader.exec_module(jm)
mk, read = jm.mk, jm.read


def write(obj, p, spaced=False, nl=False):
    with open(os.path.join(ROOT, p), 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, separators=(', ', ': ') if spaced else (',', ':')) + ('\n' if nl else ''))

FRONT, BACK, ABOVE, OUTER_R, INNER_R = jm.FRONT, jm.BACK, jm.ABOVE, jm.OUTER_R, jm.INNER_R
TAG = 'made by tools/joints/cards.py'
ROMAN = {1: 'I', 2: 'II', 3: 'III', 4: 'IV', 5: 'V'}


def two(a, b, **kw):
    return [mk(a, contact=[b], **kw), mk(b, contact=[a], **kw)]


def each(pairs, **kw):
    """Every bone of the pairs, painted where it faces its partners in them."""
    partners = {}
    for a, b in pairs:
        partners.setdefault(a, []).append(b)
        partners.setdefault(b, []).append(a)
    return [mk(p, contact=q, **kw) for p, q in partners.items()]


def sides(fn):
    return sum((fn(s) for s in ('r', 'l')), [])


CUN = ('medial_cuneiform_r', 'intermediate_cuneiform_r', 'lateral_cuneiform_r')
ROW1 = ('scaphoid_r', 'lunate_r', 'triquetrum_r')
ROW2 = ('trapezium_r', 'trapezoid_r', 'capitate_r', 'hamate_r')
MIDCARPAL = [('scaphoid_r', 'trapezium_r'), ('scaphoid_r', 'trapezoid_r'), ('scaphoid_r', 'capitate_r'), ('lunate_r', 'capitate_r'),
             ('lunate_r', 'hamate_r'), ('triquetrum_r', 'hamate_r')]
INTERCARPAL = [('scaphoid_r', 'lunate_r'), ('lunate_r', 'triquetrum_r'), ('trapezium_r', 'trapezoid_r'), ('trapezoid_r', 'capitate_r'),
               ('capitate_r', 'hamate_r')]

# card: (depth, view, pieces, (vi, en), Latin, [còn gọi], [checked facts])
ITEMS = {
    'lower_limb': {
        'joint.interphalangeal_foot_1': ('core', ABOVE, two('proximal_phalanx_1_r', 'distal_phalanx_1_r'),
                                         ('khớp gian đốt ngón chân cái', 'interphalangeal joint of the great toe'),
                                         'Articulationes interphalangeae pedis', [], ['f.phalanges.ip_joints', 'f.phalanges.hinge']),
        **{f'joint.proximal_interphalangeal_{n}': ('all', ABOVE, two(f'proximal_phalanx_{n}_r', f'middle_phalanx_{n}_r'),
                                                   (f'khớp gian đốt gần ngón chân {ROMAN[n]}', f'proximal interphalangeal joint of toe {ROMAN[n]}'),
                                                   'Articulationes interphalangeae pedis', [], ['f.phalanges.hinge']) for n in (2, 4, 5)},
        **{f'joint.distal_interphalangeal_{n}': ('all', ABOVE, two(f'middle_phalanx_{n}_r', f'distal_phalanx_{n}_r'),
                                                 (f'khớp gian đốt xa ngón chân {ROMAN[n]}', f'distal interphalangeal joint of toe {ROMAN[n]}'),
                                                 'Articulationes interphalangeae pedis', [], ['f.phalanges.hinge']) for n in (2, 3, 4, 5)},
        'joint.intercuneiform': ('all', ABOVE, each([(CUN[0], CUN[1]), (CUN[1], CUN[2])], cap=0.006),
                                 ('khớp gian chêm', 'intercuneiform joints'), 'Articulationes intercuneiformes', ['khớp gian xương chêm'],
                                 ['f.joint.intercuneiform.identity']),
        'joint.intermetatarsal_4_5': ('all', ABOVE, two('metatarsal_4_r', 'metatarsal_5_r', cap=0.006),
                                      ('khớp gian đốt bàn chân IV – V', 'intermetatarsal joint between metatarsals IV and V'),
                                      'Articulationes intermetatarsales', [], ['f.joint.intermetatarsal_4_5.identity']),
    },
    'upper_limb': {
        'joint.midcarpal': ('core', FRONT, each(MIDCARPAL), ('khớp giữa cổ tay', 'midcarpal joint'), 'Articulatio mediocarpalis',
                            ['khớp gian hàng cổ tay'], ['f.joint.midcarpal.identity', 'f.joint.midcarpal.pairs']),
        'joint.intercarpal': ('all', FRONT, each(INTERCARPAL, cap=0.006), ('khớp gian cổ tay', 'intercarpal joints'),
                              'Articulationes intercarpales', ['khớp gian xương cổ tay'], ['f.joint.intercarpal.identity']),
        'joint.pisiform': ('all', FRONT, two('pisiform_r', 'triquetrum_r', extra=0.009, face=0.0), ('khớp xương đậu', 'pisiform joint'),
                           'Articulatio ossis pisiformis', ['khớp đậu – tháp'], ['f.triquetrum.pisiform_facet']),
        'joint.intermetacarpal': ('all', BACK, each([(f'metacarpal_{n}_r', f'metacarpal_{n + 1}_r') for n in (2, 3, 4)], cap=0.006),
                                  ('khớp gian đốt bàn tay', 'intermetacarpal joints'), 'Articulationes intermetacarpales', [],
                                  ['f.joint.intermetacarpal.identity']),
        'joint.carpometacarpal_thumb': ('core', OUTER_R, two('trapezium_r', 'metacarpal_1_r'),
                                        ('khớp cổ tay – đốt bàn tay ngón cái', 'carpometacarpal joint of the thumb'),
                                        'Articulatio carpometacarpalis pollicis', ['khớp thang – đốt bàn tay I'], ['f.metacarpal_1.base.identity']),
    },
    'thorax': {
        'joint.costochondral': ('core', FRONT, sum((sides(lambda s, n=n: two(f'rib_{n}_{s}', f'cartilage.costal_{n}_{s}', cap=0.008))
                                                    for n in range(1, 11)), []),
                                ('khớp sườn – sụn sườn', 'costochondral joints'), 'Articulationes costochondrales', ['khớp sụn sườn'],
                                ['f.joint.costochondral.identity', 'f.joint.costochondral.no_movement']),
    },
}

# the skull's two: each piece is a checked landmark region the skull already has (the joint's surface on that bone)
SKULL = {
    'joint.temporomandibular': ('core', [0.0, 1.35], [('mandible', ['mandible.head']),
                                                     ('temporal_bone_r', ['temporal_bone.mandibular_fossa@temporal_bone_r', 'temporal_bone.articular_tubercle@temporal_bone_r']),
                                                     ('temporal_bone_l', ['temporal_bone.mandibular_fossa@temporal_bone_l', 'temporal_bone.articular_tubercle@temporal_bone_l'])],
                                'Articulatio temporomandibularis', ['facial_skeleton', 'neurocranium'], ['f.temporal_bone.mandibular_fossa.tmj']),
    'joint.dentoalveolar': ('all', [0.0, 1.35], [('mandible', ['mandible.dental_alveoli']), ('maxilla_r', ['maxilla.dental_alveoli@maxilla_r']),
                                                ('maxilla_l', ['maxilla.dental_alveoli@maxilla_l'])],
                            'Syndesmosis dentoalveolaris', ['facial_skeleton'], ['f.tooth.root.root_socket']),
}


def names_latin_alt(rows):
    """The Latin line and the "còn gọi" names of the new cards (both files keep their own order)."""
    man = json.load(open(os.path.join(ROOT, 'tools/latin_names/manual.json'), encoding='utf-8'))
    lat = read('content/latin_names.json')
    alt = read('content/alt_names.json')
    for cid, latin, aka in rows:
        man[cid] = latin[0].lower() + latin[1:]
        lat['names'][cid] = latin
        if aka:
            have = alt['names'].setdefault(cid, {}).setdefault('vi', [])
            for a in aka:
                if a not in have:
                    have.append(a)
    with open(os.path.join(ROOT, 'tools/latin_names/manual.json'), 'w', encoding='utf-8') as f:
        f.write('{\n' + ',\n'.join(f'{json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}' for k, v in sorted(man.items())) + '\n}\n')
    write(lat, 'content/latin_names.json', nl=True)
    write(alt, 'content/alt_names.json', spaced=True, nl=True)


def limbs(I):
    rows = []
    for region, items in ITEMS.items():
        L = read(f'models/{region}/landmarks.json')
        R = read(f'models/{region}/landmark_regions.json')
        L['landmarks'] = [l for l in L['landmarks'] if l.get('source_label') != TAG]
        for k in [k for k in R['marks'] if k.split('@')[0] in items and '@' in k]:
            del R['marks'][k]
        recs, new_marks, report = jm.build_region(region, {c: v[:3] for c, v in items.items()})
        for i, (cid, lid) in enumerate((r['card'], r['id']) for r in recs):
            recs[i]['source_label'] = TAG
            new_marks[lid]['c'] = (list(items).index(cid) * 5 + 2) % 12
        L['landmarks'] += recs
        R['marks'].update(new_marks)
        jm.write_landmarks(L, f'models/{region}/landmarks.json')
        write(R, f'models/{region}/landmark_regions.json')
        man = read(f'models/{region}/manifest.json')
        if isinstance(man.get('landmarks'), dict) and 'count' in man['landmarks']:
            man['landmarks']['count'] = len(L['landmarks'])
            with open(os.path.join(ROOT, f'models/{region}/manifest.json'), 'w', encoding='utf-8') as f:
                json.dump(man, f, ensure_ascii=False, indent=1)
        Cf = read(f'content/{region}/cards.json')
        F = {f['id']: f for f in read(f'content/{region}/facts.json')['facts']}
        Cf['cards'] = [c for c in Cf['cards'] if c['id'] not in items]
        C = {c['id']: c for c in Cf['cards']}
        for cid, (depth, view, specs, (vi, en), latin, aka, fids) in items.items():
            facts = [F[f] for f in fids if f in F and F[f].get('status') == 'cross_checked']
            bones = []
            for s in specs:
                b = jm.content_id(s['part'])
                if b not in bones:
                    bones.append(b)
            homes = []
            for b in bones:
                h = C.get(b, {}).get('home')
                if h and h not in homes:
                    homes.append(h)
            Cf['cards'].append({'id': cid, 'type': 'landmark', 'part': bones[0], 'kind': 'area', 'depth': depth, 'regions': homes, 'whole': True,
                                'frame': 'own', 'names': {'vi': vi, 'vi_alt': [], 'en': en, 'vi_draft': True},
                                'text': {'core': [jm.said(f, C) for f in facts], 'extra': []}, 'facts': [f['id'] for f in facts], 'contains': [],
                                'view': [0.0, ABOVE] if view == ABOVE else [view, 1.35], 'source': TAG})
            I['entities'][cid] = {'pack': region, 'layer': 'joint', 'vi': vi, 'en': en, 'in3d': True, 'region': True}
            rows.append((cid, latin, aka))
        write(Cf, f'content/{region}/cards.json')
        print(region, len(recs), 'pieces;', ', '.join(f'{a} {b}' for a, b in report))
    return rows


def skull(I):
    """The skull keeps one regions file per level. A piece is the union of the named landmark regions on that bone."""
    import trimesh
    from geom import region_from_field, region_area_mm2, field_of_mark, r5   # tools/pelvis/geom.py (on jm's path)
    L = read('models/skull/landmarks.json')
    L['landmarks'] = [l for l in L['landmarks'] if l.get('source_label') != TAG]
    Rs = {lv: read(f'models/skull/landmark_regions_{lv}.json') for lv in jm.LEVELS}
    mesh = {}
    for lv in jm.LEVELS:
        scene = trimesh.load(os.path.join(ROOT, f'models/skull_{lv}.glb'), process=False)
        mesh[lv] = {n: {'v': np.asarray(g.vertices, dtype=np.float64), 'f': np.asarray(g.faces, dtype=np.int64),
                        'n': jm.unit(np.asarray(g.vertex_normals, dtype=np.float64))} for n, g in scene.geometry.items()}
    for lv in jm.LEVELS:
        for k in [k for k in Rs[lv]['marks'] if k.split('@')[0] in SKULL and '@' in k]:
            del Rs[lv]['marks'][k]
    Cf = read('content/skull/cards.json')
    F = {f['id']: f for f in read('content/skull/facts.json')['facts']}
    E = read('content/skull/entities.json')
    ents = {e['id']: e for e in (E['entities'] if isinstance(E['entities'], list) else E['entities'].values())}
    Cf['cards'] = [c for c in Cf['cards'] if c['id'] not in SKULL]
    C = {c['id']: c for c in Cf['cards']}
    rows = []
    for ci, (cid, (depth, view, pieces, latin, homes, fids)) in enumerate(SKULL.items()):
        for part, srcs in pieces:
            lid = f'{cid}@{part}'
            anchors, f_full = [], None
            for lv in jm.LEVELS:
                f = np.min([field_of_mark(mesh[lv][part], Rs[lv]['marks'][s][lv]) for s in srcs], axis=0)
                reg = region_from_field(mesh[lv][part], f, soft_mm=1.0)
                assert reg, (lid, lv)
                first = Rs[lv]['marks'][srcs[0]]
                anchors = sum((Rs[lv]['marks'][s]['a'] for s in srcs), [])
                Rs[lv]['marks'][lid] = {'z': 0.6, 'k': 2, 'a': anchors, 'mm2': 0, 'c': (ci * 5 + 2) % 12, lv: reg}
                if lv == 'full':
                    f_full = f
            mm2 = round(region_area_mm2(mesh['full'][part], f_full))
            for lv in jm.LEVELS:
                Rs[lv]['marks'][lid]['mm2'] = mm2
            a = anchors[0]
            L['landmarks'].append({'id': lid, 'card': cid, 'part': part, 'kind': 'area', 'pos': 'G', 'source_label': TAG,
                                   'p': r5(a[:3]), 'n': [round(float(x), 3) for x in a[3:]], 'raw_gap_mm': 0.0, 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}})
            print('skull', lid, mm2, 'mm2')
        e = ents[cid]
        facts = [F[f] for f in fids if F.get(f, {}).get('status') == 'cross_checked']
        Cf['cards'].append({'id': cid, 'type': 'landmark', 'part': jm.content_id(pieces[0][0]), 'kind': 'area', 'depth': depth, 'regions': homes,
                            'whole': True, 'frame': 'own',
                            'names': {'vi': e['names']['vi'], 'vi_alt': [], 'en': e['names']['en'], 'vi_draft': e.get('vi_status') != 'checked'},
                            'text': {'core': [{'vi': f['text']['vi'], 'en': f['text']['en'], 'facts_in_text': [f['id']]} for f in facts], 'extra': []},
                            'facts': [f['id'] for f in facts], 'contains': [], 'view': view, 'source': TAG})
        I['entities'][cid].update({'in3d': True, 'region': True})
        rows.append((cid, latin, [a for a in e['names'].get('vi_alt', [])]))
    jm.write_landmarks(L, 'models/skull/landmarks.json')
    for lv in jm.LEVELS:
        write(Rs[lv], f'models/skull/landmark_regions_{lv}.json', nl=True)
    write(Cf, 'content/skull/cards.json')
    return rows


def main():
    I = read('content/index.json')
    rows = limbs(I) + skull(I)
    write(I, 'content/index.json', spaced=True)
    names_latin_alt(rows)
    print(len(rows), 'joint cards')


if __name__ == '__main__':
    main()
