"""Leg extras (2026-12-17; brief 08 / PLANS 6 leftovers): the femur's spiral line, the obturator crest, the fibular
trochlea of the calcaneus and the nutrient foramina of the femur, tibia and fibula, drawn on the leg's model and added
to the lower limb's content. Idempotent: run again after the leg's models change. Then run tools/pelvis/build_pelvis.py
(the pelvis view copies the hip bone's landmarks, so the obturator crest reaches it and its left hip bone too).

    python3 tools/leg_extras/build.py
"""
import json, os, sys
import numpy as np
import trimesh
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'pelvis'))
import geometry as G  # noqa: E402
from geom import region_from_field, region_area_mm2, dist_to_polyline, nearest_vertex, r5  # noqa: E402

ROOT = G.ROOT
HALF = {'femur.spiral_line': 0.007, 'hip_bone.obturator_crest': 0.005}  # half the width of a line's band, metres
TROCH = 0.006  # radius of the trochlea's spot
NOTE = {'vi': 'Vị trí thay đổi tùy người.', 'en': 'Position varies from person to person.'}


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def write(obj, p, spaced=False):
    # keep each file's own layout so the diff shows only what changed
    with open(os.path.join(ROOT, p), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(', ', ': ') if spaced else (',', ':'))


def write_landmarks(L, p):
    head = {k: v for k, v in L.items() if k != 'landmarks'}
    lines = ['{'] + [f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)},' for k, v in head.items()] + ['  "landmarks": [']
    rows = [json.dumps(l, ensure_ascii=False) for l in L['landmarks']]
    lines += ['    ' + r + (',' if i < len(rows) - 1 else '') for i, r in enumerate(rows)] + ['  ]', '}']
    with open(os.path.join(ROOT, p), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


SOURCES = [
    {"id": "elsevier-spiral-line", "title": "Spiral line (Elsevier Complete Anatomy)", "publisher": "elsevier",
     "url": "https://www.elsevier.com/resources/anatomy/skeletal-system/appendicular-skeleton/spiral-line/24523", "licence": "not stated; read and cite only", "use": "cite", "lang": "en"},
    {"id": "dartmouth-bha-ch12", "title": "Basic Human Anatomy, ch. 12: The bones of the lower limb (Dartmouth)", "publisher": "dartmouth",
     "url": "https://humananatomy.host.dartmouth.edu/BHA/public_html/part_3/chapter_12.html", "licence": "not stated; read and cite only", "use": "cite", "lang": "en"},
    {"id": "wp-obturator-crest", "title": "Obturator crest (Wikipedia)", "publisher": "wikipedia",
     "url": "https://en.wikipedia.org/wiki/Obturator_crest", "licence": "CC BY-SA 4.0; read and cite", "use": "cite", "lang": "en"},
    {"id": "elsevier-fibular-trochlea", "title": "Fibular trochlea (Elsevier Complete Anatomy)", "publisher": "elsevier",
     "url": "https://www.elsevier.com/resources/anatomy/skeletal-system/appendicular-skeleton/fibular-trochlea/22429", "licence": "not stated; read and cite only", "use": "cite", "lang": "en"},
    {"id": "qut-lateral-calcaneus", "title": "Lateral calcaneal osseous landmarks (QUT Podiatry Anatomy)", "publisher": "qut",
     "url": "https://podiatry-anatomy-app.qut.edu.au/content/osteology/lateral-calcaneal-osseous-landmarks.html", "licence": "not stated; read and cite only", "use": "cite", "lang": "en"},
    {"id": "pmc-3562873", "title": "Nutrient foramina of the lower limb long bones (PMC3562873)", "publisher": "pmc",
     "url": "https://pmc.ncbi.nlm.nih.gov/articles/PMC3562873", "licence": "see article; read and cite", "use": "cite", "lang": "en"},
    {"id": "ykhoa-xuong-khop-chi-duoi", "title": "[Giải phẫu số 7] Xương khớp chi dưới (ykhoa.org)", "publisher": "ykhoa.org",
     "url": "https://ykhoa.org/giai-phau-so-7-xuong-khop-chi-duoi/", "licence": "not stated; read and cite only", "use": "cite", "lang": "vi"},
    {"id": "vinmec-xuong-chay", "title": "Xương chày (Vinmec)", "publisher": "vinmec",
     "url": "https://www.vinmec.com/vi/co-the-nguoi/xuong-chay-113", "licence": "not stated; read and cite only", "use": "cite", "lang": "vi"},
    {"id": "grays-fibula-1918", "title": "Gray's Anatomy (1918): The Fibula (theodora.com)", "publisher": "gray",
     "url": "https://theodora.com/anatomy/the_fibula.html", "licence": "public domain text", "use": "cite", "lang": "en"},
]

# id: part, kind, depth, regions, names, facts [(fact id, vi, en, sources)]
ITEMS = {
    'femur.spiral_line': ('femur', 'line', 'all', ['hip', 'thigh'],
        {'vi': 'đường xoắn', 'vi_alt': [], 'en': 'spiral line', 'la': 'linea spiralis', 'vi_draft': True},
        [('f.femur.spiral_line.identity',
          'Đường xoắn vòng qua mặt sau trong của xương đùi, dưới mấu chuyển bé, nối đầu dưới đường gian mấu với mép trong đường ráp.',
          'The spiral line winds round the posteromedial aspect of the femur below the lesser trochanter, joining the lower end of the intertrochanteric line to the medial lip of the linea aspera.',
          ['elsevier-spiral-line', 'kh-femur', 'dartmouth-bha-ch12'])]),
    'hip_bone.obturator_crest': ('hip_bone', 'line', 'core', ['hip'],
        {'vi': 'mào bịt', 'vi_alt': [], 'en': 'obturator crest', 'la': 'crista obturatoria', 'vi_draft': True},
        [('f.hip_bone.obturator_crest.identity',
          'Mào bịt là bờ trước – dưới sắc của ngành trên xương mu, chạy từ củ mu đến khuyết ổ cối.',
          'The obturator crest is the sharp anteroinferior border of the superior pubic ramus, running from the pubic tubercle to the acetabular notch.',
          ['wp-obturator-crest', 'dartmouth-bha-ch12', 'tyh-xuong-khop-chi-duoi'])]),
    'calcaneus.fibular_trochlea': ('calcaneus', 'point', 'core', ['ankle', 'foot'],
        {'vi': 'ròng rọc mác', 'vi_alt': [], 'en': 'fibular trochlea', 'la': 'trochlea fibularis', 'vi_draft': True},
        [('f.calcaneus.fibular_trochlea.identity',
          'Ròng rọc mác là một gờ nhỏ ở mặt ngoài xương gót, nằm giữa gân cơ mác ngắn ở trên và gân cơ mác dài ở dưới.',
          'The fibular trochlea is a small ridge on the lateral surface of the calcaneus, between the tendon of fibularis brevis above and the tendon of fibularis longus below.',
          ['elsevier-fibular-trochlea', 'qut-lateral-calcaneus', 'tyh-xuong-khop-chi-duoi'])]),
    'femur.nutrient_foramen': ('femur', 'point', 'all', ['thigh'],
        {'vi': 'lỗ nuôi xương', 'vi_alt': ['lỗ dưỡng cốt'], 'en': 'nutrient foramen', 'la': 'foramen nutricium', 'vi_draft': True},
        [('f.femur.nutrient_foramen.identity',
          'Lỗ nuôi xương của xương đùi thường nằm trên hoặc cạnh đường ráp, khoảng giữa thân xương; mạch máu đi vào nuôi xương qua lỗ này.',
          'The nutrient foramen of the femur usually lies on or beside the linea aspera, near the middle of the shaft; a blood vessel enters the bone through it.',
          ['pmc-3562873', 'kh-femur', 'ykhoa-xuong-khop-chi-duoi'])]),
    'tibia.nutrient_foramen': ('tibia', 'point', 'all', ['leg'],
        {'vi': 'lỗ nuôi xương', 'vi_alt': ['lỗ dưỡng cốt'], 'en': 'nutrient foramen', 'la': 'foramen nutricium', 'vi_draft': True},
        [('f.tibia.nutrient_foramen.identity',
          'Lỗ nuôi xương của xương chày nằm ở mặt sau, ngay dưới đường cơ dép, ở phần trên của thân xương.',
          'The nutrient foramen of the tibia is on the posterior surface, just below the soleal line, in the upper part of the shaft.',
          ['wp-tibia', 'pmc-3562873', 'vinmec-xuong-chay'])]),
    'fibula.nutrient_foramen': ('fibula', 'point', 'all', ['leg'],
        {'vi': 'lỗ nuôi xương', 'vi_alt': ['lỗ dưỡng cốt'], 'en': 'nutrient foramen', 'la': 'foramen nutricium', 'vi_draft': True},
        [('f.fibula.nutrient_foramen.identity',
          'Lỗ nuôi xương của xương mác nằm ở mặt sau, khoảng giữa thân xương.',
          'The nutrient foramen of the fibula is on the posterior surface, near the middle of the shaft.',
          ['grays-fibula-1918', 'pmc-3562873'])]),
}
STYLE = {  # z (drawn over the bone's other landmarks), k (3 line, 4 raised spot), palette colour
    'femur.spiral_line': (41, 3, 2), 'hip_bone.obturator_crest': (42, 3, 5), 'calcaneus.fibular_trochlea': (43, 4, 9),
    'femur.nutrient_foramen': (44, 4, 7), 'tibia.nutrient_foramen': (44, 4, 7), 'fibula.nutrient_foramen': (44, 4, 7),
}


LINES, PATCHES = {}, {}
RINGS, SEGS = 4, 32


def patch(M, part, c, n, along, a=0.012, b=0.005):
    """The drawn typical area (js/regions.js): the centre, then RINGS rings of SEGS points on each level's surface."""
    across = G.unit(np.cross(n, along))
    pts = [c]
    for r in range(1, RINGS + 1):
        for j in range(SEGS):
            t = 2 * np.pi * j / SEGS
            pts.append(c + (r / RINGS) * (a * np.cos(t) * along + b * np.sin(t) * across))
    pts = np.array(pts)
    rec = {'part': part, 'n': [round(float(x), 3) for x in n], 'along': [round(float(x), 3) for x in along], 'a': [a, b]}
    for lv in G.LEVELS:
        mesh = M[lv][part]['mesh']
        locs, rays, _ = mesh.ray.intersects_location(pts + n * 0.015, np.tile(-n, (len(pts), 1)), multiple_hits=False)
        hit = np.array([None] * len(pts), dtype=object)
        for q, ri in zip(locs, rays):
            hit[ri] = q
        out = []
        for i, q in enumerate(pts):
            if hit[i] is None or np.linalg.norm(hit[i] - q) > 0.012:
                hit[i] = trimesh.proximity.closest_point(mesh, q[None])[0][0]
            out += [round(float(x), 6) for x in hit[i]]
        rec[lv] = {'v': out}
    return rec


def facing_mask(m, n0, lim=0.2):
    return (G.unit(m['n']) @ G.unit(n0)) > lim


def geometry_marks():
    M, K = G.load(), G.marks()
    out = {}
    # lines: a band 8 mm wide (as wide as the leg's other ridge lines draw on this mesh) along the path, per level along that level's surface
    for cid, raw, part in (('femur.spiral_line', G.spiral_line(M, K), 'femur_r'), ('hip_bone.obturator_crest', G.obturator_crest(M, K), 'hip_bone_r')):
        snapped = G.snapped(M, part, raw)
        mk = {}
        for lv in G.LEVELS:
            m = M[lv][part]
            f = dist_to_polyline(m['v'], snapped[lv]) - HALF[cid]
            mk[lv] = region_from_field(m, f, soft_mm=0.8)
        mf = M['full'][part]
        mid = snapped['full'][len(snapped['full']) // 2]
        vi = nearest_vertex(mf, mid)
        n = G.unit(mf['n'][vi])
        mk['a'] = [[*r5(mf['v'][vi]), *[round(float(x), 3) for x in n]]]
        mk['mm2'] = round(region_area_mm2(mf, dist_to_polyline(mf['v'], snapped['full']) - HALF[cid]), 1)
        out[cid] = (part, mk, mf['v'][vi], n, None)
        # drawn as a raised line, like the leg's other ridges (models/lower_limb/named_lines.json)
        pts = snapped['full'][::3]
        if len(snapped['full']) % 3 != 1:
            pts = np.vstack([pts, snapped['full'][-1:]])
        LINES[cid] = {'id': cid, 'part': part, 'points': [r5(q) for q in pts]}
    # the fibular trochlea: a spot 5 mm across round the outer surface's most outward point there
    p, n, _ = G.fibular_trochlea(M)
    mk = {}
    for lv in G.LEVELS:
        m = M[lv]['calcaneus_r']
        f = np.linalg.norm(m['v'] - p, axis=1) - TROCH
        f[~facing_mask(m, n)] = 0.004
        mk[lv] = region_from_field(m, f, soft_mm=1.0)
    mf = M['full']['calcaneus_r']
    f = np.linalg.norm(mf['v'] - p, axis=1) - TROCH
    mk['a'] = [[*r5(p), *[round(float(x), 3) for x in n]]]
    mk['mm2'] = round(region_area_mm2(mf, f), 1)
    out['calcaneus.fibular_trochlea'] = ('calcaneus_r', mk, p, n, None)
    # nutrient foramina: their usual area, an ellipse 24 x 10 mm along the shaft, drawn soft ("position varies")
    for bone, (part, c, n) in G.foramina(M, K).items():
        along = G.unit(np.cross(np.cross(n, [0, 1, 0]), n))
        if along[1] < 0:
            along = -along
        mk = {'typical_area': True, 'ellipse': {'c': r5(c), 'n': [round(float(x), 3) for x in n], 'along': [round(float(x), 3) for x in along], 'a_mm': 12.0, 'b_mm': 5.0}}
        for lv in G.LEVELS:
            m = M[lv][part]
            d = m['v'] - c
            t = d @ along
            s = np.linalg.norm(d - np.outer(t, along) - np.outer(d @ n, n), axis=1)
            q = (t / 0.012) ** 2 + (s / 0.005) ** 2
            f = (np.sqrt(q) - 1) * 0.005
            f[~facing_mask(m, n, 0.3)] = 0.004
            f[np.abs(d @ n) > 0.006] = 0.004
            mk[lv] = region_from_field(m, f, soft_mm=1.0)
        mf = M['full'][part]
        d = mf['v'] - c
        t = d @ along
        s = np.linalg.norm(d - np.outer(t, along) - np.outer(d @ n, n), axis=1)
        mk['a'] = [[*r5(c), *[round(float(x), 3) for x in n]]]
        mk['mm2'] = round(region_area_mm2(mf, (np.sqrt((t / 0.012) ** 2 + (s / 0.005) ** 2) - 1) * 0.005), 1)
        out[bone + '.nutrient_foramen'] = (part, mk, c, n, NOTE)
        PATCHES[bone + '.nutrient_foramen'] = patch(M, part, c, n, along)
    return out


def options(cards, facts, cid, bone, kind):
    """The item and three other landmarks of the same bone that have an identity fact, same kind first."""
    have = {f['id'] for f in facts if f.get('status') == 'cross_checked'}
    pool = [c for c in cards if c.get('type') == 'landmark' and c['part'] == bone and c['id'] != cid and f'f.{c["id"]}.identity' in have
            and c['names']['vi'] != ITEMS[cid][4]['vi'] and not c['id'].endswith('.nutrient_foramen')]
    pool.sort(key=lambda c: (c.get('kind') != kind, c.get('depth') != 'core', c['id']))
    return [cid] + [c['id'] for c in pool[:3]]


def main():
    geo = geometry_marks()
    L = read('models/lower_limb/landmarks.json')
    R = read('models/lower_limb/landmark_regions.json')
    lms = [l for l in L['landmarks'] if l['id'] not in ITEMS]
    # the obturator crest runs into the pubic tubercle and the obturator groove: drawn under them, so their
    # name points stay theirs (z just under the groove's; the marks at or above it move up one)
    others = {k: m for k, m in R['marks'].items() if k not in ITEMS}
    had = R['marks'].get('hip_bone.obturator_crest')
    if had and had['z'] < others['hip_bone.obturator_groove']['z']:
        zg = had['z']  # slotted by an earlier run
    else:
        zg = others['hip_bone.obturator_groove']['z']
        for m in others.values():
            if m['z'] >= zg:
                m['z'] += 1
    STYLE['hip_bone.obturator_crest'] = (zg, 3, 5)
    top = max(m['z'] for m in others.values())
    for cid in STYLE:
        if cid != 'hip_bone.obturator_crest':
            STYLE[cid] = (max(STYLE[cid][0], top + 1 + list(STYLE).index(cid)),) + STYLE[cid][1:]
    for cid, (part, mk, p, n, note) in geo.items():
        z, k, c = STYLE[cid]
        mk.update({'z': z, 'k': k, 'c': c})
        assert all(mk[lv] for lv in G.LEVELS), cid
        R['marks'][cid] = mk
        rec = {'id': cid, 'part': part, 'kind': ITEMS[cid][1], 'pos': 'G', 'source_label': 'made by tools/leg_extras/build.py',
               'p': r5(p), 'n': [round(float(x), 3) for x in n], 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}}
        if note:
            rec['typical_area'] = True
            rec['note'] = note
        lms.append(rec)
    L['landmarks'] = lms
    write_landmarks(L, 'models/lower_limb/landmarks.json')
    write(R, 'models/lower_limb/landmark_regions.json')
    NL = read('models/lower_limb/named_lines.json')
    NL['lines'] = [l for l in NL['lines'] if l['id'] not in LINES] + list(LINES.values())
    write(NL, 'models/lower_limb/named_lines.json')
    old = read('models/lower_limb/typical_area_patches.json') if os.path.exists(os.path.join(ROOT, 'models/lower_limb/typical_area_patches.json')) else None
    TP = old or {'version': 1, 'section': 'lower_limb', 'rings': RINGS, 'segs': SEGS,
                 'about': "typical areas (landmarks.json typical_area true): per landmark and level a surface patch, v = x,y,z flat (m, manifest frame), the centre then RINGS rings of SEGS points (the last ring the outline); a = the area's half sizes along 'along' and across (m); drawn soft by js/regions.js, lifted along n; made by tools/leg_extras/build.py",
                 'marks': {}}
    TP['marks'].update(PATCHES)
    write(TP, 'models/lower_limb/typical_area_patches.json')
    man = read('models/lower_limb/manifest.json')
    if 'landmarks' in man and isinstance(man['landmarks'], dict) and 'count' in man['landmarks']:
        man['landmarks']['count'] = len(lms)
        with open(os.path.join(ROOT, 'models/lower_limb/manifest.json'), 'w', encoding='utf-8') as f:
            json.dump(man, f, ensure_ascii=False, indent=1)

    # content: sources, facts, cards, questions, the search index, "còn gọi"
    src = read('content/sources.json')
    have = {s['id'] for s in src['sources']}
    src['sources'] += [s for s in SOURCES if s['id'] not in have]
    write(src, 'content/sources.json', spaced=True)
    known = {s['id'] for s in src['sources']}
    F = read('content/lower_limb/facts.json')
    C = read('content/lower_limb/cards.json')
    Q = read('content/lower_limb/questions.json')
    I = read('content/index.json')
    A = read('content/alt_names.json')
    fids = {f[0] for it in ITEMS.values() for f in it[5]}
    F['facts'] = [f for f in F['facts'] if f['id'] not in fids]
    C['cards'] = [c for c in C['cards'] if c['id'] not in ITEMS]
    Q['questions'] = [q for q in Q['questions'] if q['item'] not in ITEMS]
    for cid, (bone, kind, depth, regions, names, facts) in ITEMS.items():
        for fid, vi, en, refs in facts:
            assert len(refs) >= 2 and all(r in known for r in refs), fid
            F['facts'].append({'id': fid, 'about': cid, 'kind': 'identity', 'text': {'vi': vi, 'en': en}, 'depth': depth,
                               'status': 'cross_checked', 'sources': [{'ref': r} for r in refs], 'neighbours': []})
        C['cards'].append({'id': cid, 'type': 'landmark', 'part': bone, 'kind': kind, 'depth': depth, 'regions': regions, 'names': names,
                           'text': {'core': [{'vi': f[1], 'en': f[2], 'facts_in_text': [f[0]]} for f in facts], 'extra': []},
                           'facts': [f[0] for f in facts], 'contains': []})
        bone_vi = {'femur': 'xương đùi', 'hip_bone': 'xương chậu', 'calcaneus': 'xương gót', 'tibia': 'xương chày', 'fibula': 'xương mác'}[bone]
        bone_en = {'femur': 'femur', 'hip_bone': 'hip bone', 'calcaneus': 'calcaneus', 'tibia': 'tibia', 'fibula': 'fibula'}[bone]
        typical = cid.endswith('.nutrient_foramen')  # a typical area is never asked for on the model (selftest rule)
        if not typical:
            Q['questions'].append({'item': cid, 'depth': depth, 'id': f'point_it.identity:{cid}', 'kind': 'point_it', 'template': 'identity', 'facts': [],
                                   'prompt': {'vi': f'Chạm vào: {names["vi"]} ({bone_vi})', 'en': f'Tap: {names["en"]} ({bone_en})'}})
        Q['questions'].append({'item': cid, 'depth': depth, 'id': f'reveal.identity:{cid}', 'kind': 'reveal', 'template': 'identity', 'facts': [facts[0][0]]})
        opts = options(C['cards'], F['facts'], cid, bone, kind)
        if len(opts) == 4 and not typical:
            why = {o: f'f.{o}.identity' for o in opts}
            Q['questions'].append({'item': cid, 'depth': depth, 'id': f'mcq.identity:{cid}', 'kind': 'mcq', 'template': 'identity', 'facts': [facts[0][0]],
                                   'prompt': {'vi': 'Vùng được tô sáng là chi tiết giải phẫu nào?', 'en': 'Which landmark is in the highlighted area?'},
                                   'options': opts, 'why': why})
            accept = [f'{v} {bone_vi}' for v in [names['vi']] + names['vi_alt']] + [f'{names["en"]} of the {bone_en}', f'{names["en"]} of {bone_en}']
            Q['questions'].append({'item': cid, 'depth': depth, 'id': f'name_it.identity:{cid}', 'kind': 'name_it', 'template': 'identity', 'facts': [],
                                   'options': opts, 'accept_text': accept})
        I['entities'][cid] = {'pack': 'lower_limb', 'layer': 'bone', 'vi': names['vi'], 'en': names['en'], 'in3d': True, 'part': bone, 'region': True}
        if names['vi_alt']:
            A['names'][cid] = {'vi': list(names['vi_alt'])}
    write(F, 'content/lower_limb/facts.json')
    write(C, 'content/lower_limb/cards.json')
    write(Q, 'content/lower_limb/questions.json')
    write(I, 'content/index.json', spaced=True)
    write(A, 'content/alt_names.json')
    print('leg extras:', ', '.join(f'{k} {v[0]} {v[1]["mm2"]} mm2' for k, v in geo.items()), '| landmarks', len(lms))


if __name__ == '__main__':
    main()
