# Bone tissue region (brief 09, release 1c-A, first part): writes every data file of the region "bone_tissue" from
# models_report.json (build_models.py) and facts_research.json (the two-source fact research, 2026-12-17).
#   python3 tools/bone_tissue/build_models.py && python3 tools/bone_tissue/build_content.py   (idempotent)
# Writes: models/bone_tissue/manifest.json, content/bone_tissue/{pack,tree,cards,facts,tips,questions,entities,relations}.json,
#         and adds the region to content/packs.json, content/index.json, content/sources.json, content/alt_names.json
#         and the registry block of index.html.
# Rules kept: a fact shows only with two independent publishers (facts_research.json lists them; facts with fewer
# are not written); the Vietnamese view is Vietnamese only; other Vietnamese names go to "còn gọi" (alt_names.json);
# no made-up memory tips (tips.json is empty); every card is a part drawn on the model (nothing card-only).
import json
import os
import re

HERE = os.path.dirname(__file__)
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
SEC = 'bone_tissue'
J = lambda *p: os.path.join(ROOT, *p)


def read(*p):
    with open(J(*p), encoding='utf-8') as f:
        return json.load(f)


def write(obj, *p):
    os.makedirs(os.path.dirname(J(*p)), exist_ok=True)
    with open(J(*p), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=None, separators=(', ', ': '))
        f.write('\n')


def vi(s):
    # the app spells "tủy", "hủy" (as the other regions do)
    return s.replace('tuỷ', 'tủy').replace('Tuỷ', 'Tủy').replace('huỷ', 'hủy')


# id: (vi, en, vi other names, en other names, natural colour, coded colour, group, one VI source only)
# VI names (owner, 2026-12-17: the Võ Trường Toản book decides, else agreement of other sources; nothing is flagged for
# the friend): the Võ Trường Toản lecture's general bone chapter could not be read here; names agreed by HMU (stage-1c
# term research) and a Vietnamese anatomy study handout (docs.google.com 1UyL1z_B4wvU-beBczLLD_ZGSOi5Wznrf) are taken as
# they are; where they differ (marrow cavity: ổ tủy / ống tủy; Vinmec: khoang tủy) the HMU name leads and the others are "còn gọi".
PARTS = {
    'bc_articular_cartilage': ('sụn khớp', 'articular cartilage', [], ['joint cartilage'], '#D8E4E6', '#9FD0E6', 'long', False),
    'bc_periosteum': ('màng xương', 'periosteum', ['màng ngoài xương', 'ngoại cốt mạc'], [], '#E6C3B8', '#E79AA0', 'long', False),
    'bc_compact_bone': ('xương đặc', 'compact bone', ['xương vỏ'], ['cortical bone'], '#EAE0CB', '#E6CD8A', 'long', False),
    'bc_spongy_bone': ('xương xốp', 'spongy bone', ['xương bè'], ['cancellous bone', 'trabecular bone'], '#EEE5D2', '#D9C690', 'long', False),
    'bc_red_marrow': ('tủy đỏ', 'red marrow', [], ['red bone marrow'], '#93302F', '#D9646E', 'long', False),
    'bc_epiphyseal_line': ('đường đầu xương', 'epiphyseal line', [], [], '#E3D8C2', '#BEB4F1', 'long', True),
    'bc_endosteum': ('nội cốt mạc', 'endosteum', [], [], '#E2BFB1', '#EDA7B9', 'long', True),
    'bc_yellow_marrow': ('tủy vàng', 'yellow marrow', [], ['yellow bone marrow'], '#E4C47C', '#EFD36E', 'long', False),
    'bc_nutrient_foramen': ('lỗ nuôi xương', 'nutrient foramen', [], [], '#5A4636', '#5A4636', 'long', False),
    'bc_nutrient_artery': ('động mạch nuôi xương', 'nutrient artery', [], [], '#A8252E', '#C3313E', 'long', True),
    'bc_epiphysis': ('đầu xương', 'epiphysis', [], [], '#7FC6A0', '#7FC6A0', 'long', False),
    'bc_metaphysis': ('hành xương', 'metaphysis', [], [], '#E8A86E', '#E8A86E', 'long', False),
    'bc_diaphysis': ('thân xương', 'diaphysis', [], ['shaft'], '#9C92E0', '#9C92E0', 'long', False),
    'bc_marrow_cavity': ('ổ tủy', 'marrow cavity', ['ống tủy', 'hốc tủy', 'khoang tủy'], ['medullary cavity'], '#E58FB8', '#E58FB8', 'long', True),
    'bc_osteon': ('hệ thống Havers', 'osteon', [], ['Haversian system'], '#EFE2C6', '#E6CD8A', 'compact', False),
    'bc_concentric_lamellae': ('lá xương đồng tâm', 'concentric lamellae', [], [], '#F6ECD3', '#F2D98E', 'compact', False),
    'bc_central_canal': ('ống Havers', 'central canal', [], ['Haversian canal'], '#7A3A3A', '#7A3A3A', 'compact', False),
    'bc_perforating_canal': ('ống Volkmann', 'perforating canal', ['ống xiên'], ["Volkmann's canal"], '#3F5E8C', '#3F5E8C', 'compact', True),
    'bc_osteocyte': ('tế bào xương', 'osteocyte', ['cốt bào'], [], '#7E5592', '#8A5A9A', 'compact', False),
    'bc_interstitial_lamellae': ('lá xương kẽ', 'interstitial lamellae', [], [], '#E0CFB0', '#B6C688', 'compact', True),
    'bc_outer_circumferential_lamellae': ('hệ thống cơ bản ngoài', 'outer circumferential lamellae', [], [], '#E9D7B4', '#EBAE8D', 'compact', False),
    'bc_inner_circumferential_lamellae': ('hệ thống cơ bản trong', 'inner circumferential lamellae', [], ['internal circumferential lamellae'], '#E5D2AE', '#A9C9E8', 'compact', False),
    'bc_cement_line': ('đường xi măng', 'cement line', [], ['reversal line'], '#8B6F4E', '#8B6F4E', 'compact', False),
    'bc_canaliculi': ('vi quản xương', 'canaliculi', ['tiểu quản xương'], [], '#6B4A7A', '#6B4A7A', 'compact', False),
    'bc_canal_vessels': ('mạch máu trong ống Havers và ống Volkmann', 'blood vessels in the central and perforating canals', ['mạch máu trong ống Havers'], [], '#C3313E', '#C3313E', 'compact', False),
    'bc_periosteum_fibrous': ('lớp ngoài của màng xương', 'fibrous layer of the periosteum', ['lớp sợi của màng xương'], [], '#E3A49B', '#E79AA0', 'compact', False),
    'bc_periosteum_cambium': ('lớp trong của màng xương', 'cellular layer of the periosteum', ['lớp tạo xương', 'lớp sinh xương'], ['cambium layer'], '#C98484', '#D77A9A', 'compact', False),
    'bc_sharpey_fibres': ('sợi Sharpey', "Sharpey's fibres", [], ['perforating fibres'], '#F7F2E8', '#F7F2E8', 'compact', True),
    'bc_trabecula': ('bè xương', 'trabecula', [], [], '#F2E6CC', '#D9C690', 'compact', False),
    'bc_outer_table': ('bản ngoài', 'outer table', [], [], '#EFE2C6', '#E6CD8A', 'flat', False),
    'bc_diploe': ('lõi xốp', 'diploë', [], ['diploe'], '#F2E6CC', '#D9C690', 'flat', False),
    'bc_inner_table': ('bản trong', 'inner table', [], [], '#E3D3B3', '#C9B676', 'flat', False),
    'bc_diploic_vein': ('tĩnh mạch tủy xương sọ', 'diploic veins', [], ['diploic vein'], '#4A5E9A', '#4A5E9A', 'flat', True),
    'bc_dura_mater': ('màng não cứng', 'dura mater', ['màng cứng'], [], '#D9D3C7', '#A8B8C8', 'flat', False),
}
# real tissue is not one flat colour: red marrow holds islands of fat, yellow marrow is a little uneven
MOTTLE = {'bc_red_marrow': {'color': '#C68A5A', 'k': 0.5, 'scale': 500},
          'bc_yellow_marrow': {'color': '#CFA764', 'k': 0.35, 'scale': 350}}
GROUPS = [
    ('long', 'bc_long_bone_model', ('Xương dài cắt dọc', 'Long bone cut lengthwise'), ('xương dài (cắt dọc)', 'long bone (cut lengthwise)')),
    ('compact', 'bc_compact_bone_model', ('Xương đặc phóng to', 'Compact bone, enlarged'), ('xương đặc và xương xốp', 'compact and spongy bone')),
    ('flat', 'bc_flat_bone_model', ('Xương dẹt: vòm sọ', 'Flat bone: skull vault'), ('xương dẹt (vòm sọ)', 'flat bone (skull vault)')),
]
REGION_CARD = 'bc_bone_tissue'
LABEL = {'vi': 'Cấu tạo xương', 'en': 'Inside bone'}
# research facts not used, and why (owner's rules)
SKIP_FACTS = {
    # name things the model does not draw (nothing card-only)
    'f.bc_canal_vessels.nerves': 'nerve fibres are not drawn',
    'f.bc_diploic_vein.drainage': 'dural venous sinuses and emissary veins are not drawn',
    'f.bc_dura_mater.sinuses': 'dural venous sinuses are not drawn',
}
KIND = {'origin': 'structure'}
# parts drawn bigger than real so they can be seen: the card says so (coordinator/owner rule 2026-12-17: every inside
# view accurate; enlargements stated)
WIDE = {'vi': 'Trên xương đùi, phần này được vẽ dày hơn thực tế để dễ nhìn.',
        'en': 'On the femur this is drawn thicker than real so that it can be seen.'}
BLOCK = {'vi': 'Khối xương đặc được vẽ phóng to khoảng 90 lần.',
         'en': 'The compact bone block is drawn about 90 times larger than real.'}
VAULT = {'vi': 'Lát vòm sọ được vẽ to gấp 1,8 lần kích thước thật.',
         'en': 'The skull vault slice is drawn 1.8 times larger than real.'}
SCALE_NOTE = {
    'bc_spongy_bone': {'vi': 'Trên xương đùi, các bè xương được vẽ to và thưa hơn thực tế khoảng 3 lần để dễ nhìn.',
                       'en': 'On the femur the trabeculae are drawn about 3 times thicker and further apart than real so that they can be seen.'},
    'bc_periosteum': WIDE, 'bc_endosteum': WIDE, 'bc_epiphyseal_line': WIDE,
    'bc_compact_bone_model': BLOCK, 'bc_flat_bone_model': VAULT,
}
# parts best seen on the block's top face (the cross-section of the osteons)
PROXIMAL_FRAME = ['bc_spongy_bone', 'bc_red_marrow', 'bc_epiphyseal_line', 'bc_articular_cartilage']
TOP_VIEW = {'bc_osteon', 'bc_concentric_lamellae', 'bc_central_canal', 'bc_osteocyte', 'bc_interstitial_lamellae',
            'bc_cement_line', 'bc_canaliculi', 'bc_canal_vessels'}
# a research fact reworded to leave out a thing the model does not draw (the cut keeps what both sources say)
REWORD = {
    'f.bc_osteocyte.identity': {'vi': 'Tế bào xương là tế bào trưởng thành của mô xương.',
                                'en': 'The osteocyte is the mature cell of bone tissue.'},
}


def main():
    R = json.load(open(os.path.join(HERE, 'facts_research.json'), encoding='utf-8'))
    # second research round (2026-12-17, accuracy pass): parts added after the audit
    R2 = json.load(open(os.path.join(HERE, 'facts_research_2.json'), encoding='utf-8'))
    known = {x['id']: x for x in R['sources']}
    ren = {}
    for x in R2['sources']:
        if x['id'] in known:
            if known[x['id']]['url'] == x['url']:
                continue
            ren[x['id']] = x['id'] + '-2'
            x = dict(x, id=x['id'] + '-2')
        R['sources'].append(x)
    for f in R2['facts']:
        f = dict(f, sources=[ren.get(q, q) for q in f['sources']], text=dict(f['text'], vi=f['text']['vi'].replace('Tĩnh mạch lõi xốp', 'Tĩnh mạch tủy xương sọ')))
        R['facts'].append(f)
    rep = json.load(open(os.path.join(HERE, 'models_report.json')))
    pub = {s['id']: s['publisher'] for s in R['sources']}

    # ---------------- facts (two publishers or more)
    facts = []
    for f in R['facts']:
        if f['id'] in SKIP_FACTS:
            continue
        pubs = {pub[s] for s in f['sources']}
        if len(pubs) < 2:
            continue
        text = dict(REWORD.get(f['id'], f['text']))
        # names as the part cards now spell them (the textbooks' pair "hệ thống cơ bản ngoài/trong"; "vi quản xương")
        text['vi'] = vi(text['vi']).replace('Lá chu vi ngoài', 'Hệ thống cơ bản ngoài').replace('tiểu quản xương', 'vi quản xương')
        facts.append({'id': f['id'], 'about': f['about'], 'kind': KIND.get(f['kind'], f['kind']), 'text': text, 'depth': f['depth'], 'status': 'cross_checked',
                      'sources': [{'ref': 'bt-' + s} for s in f['sources']], 'neighbours': [],
                      'review': {'publishers': sorted(pubs), 'xcheck': {'status': 'cross_checked', 'why': 'two or more publishers state it (research 2026-12-17, tools/bone_tissue/facts_research.json)', 'date': '2026-12-17'}}})
    by_about = {}
    for f in facts:
        by_about.setdefault(f['about'], []).append(f)

    # ---------------- cards
    def card(cid, ctype, names):
        names = dict(names)  # stored lower case like every other name; the page capitalises it where it stands alone (tools/caps)
        fs = by_about.get(cid, [])
        assert any(f['depth'] == 'core' for f in fs), cid
        text = {'core': [], 'extra': []}
        for f in fs:
            text[f['depth']].append({'vi': f['text']['vi'], 'en': f['text']['en'], 'facts_in_text': [f['id']]})
        out = {'id': cid, 'type': ctype, 'names': names, 'home': SEC, 'also': [], 'text': text, 'facts': [f['id'] for f in fs]}
        note = SCALE_NOTE.get(cid) or (BLOCK if PARTS.get(cid, [None] * 7)[6] == 'compact' else VAULT if PARTS.get(cid, [None] * 7)[6] == 'flat' else None)
        if note:
            out['scale_note'] = note
        return out

    cards = []
    for pid, (nvi, nen, alt_vi, alt_en, *_rest) in PARTS.items():
        one_src = _rest[-1]
        cards.append(card(pid, 'part', {'vi': nvi, 'vi_alt': alt_vi, 'en': nen, 'vi_draft': one_src}))
    for g, cid, _label, (nvi, nen) in GROUPS:
        cards.append(card(cid, 'group', {'vi': nvi, 'en': nen, 'vi_draft': False}))
    cards.append(card(REGION_CARD, 'group', {'vi': 'mô xương', 'en': 'bone tissue', 'vi_draft': False}))

    # ---------------- questions: tap it, and name it (options from the same piece)
    questions = []
    for g, cid, _l, _n in GROUPS:
        ids = [p for p, v in PARTS.items() if v[6] == g]
        for i, pid in enumerate(ids):
            opts = [pid] + [ids[(i + k) % len(ids)] for k in (1, 3, 5)][:3]
            opts = list(dict.fromkeys(opts))[:4]
            questions.append({'item': pid, 'depth': 'core', 'id': f'point_it.identity:{pid}', 'kind': 'point_it', 'template': 'identity', 'facts': []})
            questions.append({'item': pid, 'depth': 'core', 'id': f'name_it.identity:{pid}', 'kind': 'name_it', 'template': 'identity', 'facts': [], 'options': opts})

    # ---------------- tree
    groups = []
    for g, cid, (lvi, len_), _n in GROUPS:
        groups.append({'kind': 'group', 'id': cid, 'label': {'vi': lvi, 'en': len_}, 'card': cid,
                       'children': [p for p, v in PARTS.items() if v[6] == g]})
    tree = {'version': 2, 'section': {'id': SEC}, 'label': LABEL, 'nodes': [
        {'kind': 'region', 'id': SEC, 'label': LABEL, 'card': REGION_CARD, 'find': ['mô xương', 'cấu tạo xương', 'bone tissue'],
         'children': [{'kind': 'layer', 'layer': 'bone', 'children': groups}]}]}

    # ---------------- manifest
    base = read('models/pelvis/manifest.json')
    m = {k: base[k] for k in ('version', 'units', 'up', 'orientation', 'anime_look', 'ui_text')}
    m['section'] = SEC
    m['data_version'] = '2026-12-17.1'
    m['classes'] = {'bone': {'en': 'Bone tissue', 'vi': 'Mô xương'}}
    m['vertex_data'] = {'about': 'Code-made models (tools/bone_tissue/build_models.py): _SNORMAL is the plain normal and _AUX is 1, 1, 1, 1 (no baked shadow, no border lines from distance); COLOR_0 white.'}
    m['licence'] = 'Made from code for this site (tools/bone_tissue). CC BY-SA 4.0 (https://creativecommons.org/licenses/by-sa/4.0/).'
    full = rep['full']['parts']
    lo = [min(p['bbox']['min'][i] for p in full.values()) for i in range(3)]
    hi = [max(p['bbox']['max'][i] for p in full.values()) for i in range(3)]
    m['bbox'] = {'min': lo, 'max': hi}
    m['levels'] = {lv: {'file': f'models/{SEC}/{SEC}_{lv}.glb', 'triangles': rep[lv]['triangles'], 'bytes': rep[lv]['bytes'], 'bbox': m['bbox']} for lv in ('low', 'medium', 'full')}
    parts = []
    for pid, (nvi, nen, _a, _b, nat, cod, g, _o) in PARTS.items():
        b = full[pid]['bbox']
        # names as titles: sentence case (owner, 2026-12-17: capitalisation rules in both languages; proper names such as
        # Havers, Volkmann, Sharpey keep their capital)
        cap = lambda x: x[:1].upper() + x[1:]
        parts.append({'id': pid, 'class': 'bone', 'side': 'none', 'en': cap(nen), 'vi': cap(nvi), 'color': cod, 'natural': nat, **({'mottle': MOTTLE[pid]} if pid in MOTTLE else {}), 'material': 'bone',
                      'source_object': 'code (tools/bone_tissue)', 'triangles': {lv: rep[lv]['parts'][pid]['triangles'] for lv in ('low', 'medium', 'full')},
                      'bbox': b, 'center': [round((b['min'][i] + b['max'][i]) / 2, 6) for i in range(3)], 'layer': 'bone', 'piece': g})
    m['parts'] = parts
    m['excluded'] = []
    m['notes_v2'] = ('Inside bone (brief 09, release 1c-A, first part): three code-made pieces in one scene, each layer a part: a long bone '
                     'cut lengthwise (no particular bone: a generic adult long bone), a wedge of compact bone enlarged, and a slice of '
                     'the skull vault enlarged. The periosteum, endosteum and red marrow are one part each across the pieces.')
    write(m, 'models', SEC, 'manifest.json')

    pack = {'version': 1, 'id': SEC, 'section': SEC, 'label': LABEL,
            'files': {'tree': 'tree.json', 'cards': 'cards.json', 'facts': 'facts.json', 'tips': 'tips.json', 'questions': 'questions.json',
                      'entities': 'entities.json', 'relations': 'relations.json'},
            'features': {}, 'models': {'manifest': f'models/{SEC}/manifest.json'}, 'vi_draft': True}
    write(pack, 'content', SEC, 'pack.json')
    write(tree, 'content', SEC, 'tree.json')
    write({'version': 1, 'cards': cards}, 'content', SEC, 'cards.json')
    write({'version': 1, 'facts': facts, 'muscles': []}, 'content', SEC, 'facts.json')
    write({'version': 1, 'about': 'No memory tips yet: only real, sourced tips are shown (owner, 2026-12-08).', 'parts': {}}, 'content', SEC, 'tips.json')
    write({'version': 1, 'item_names': {}, 'questions': questions}, 'content', SEC, 'questions.json')
    write({'version': 1, 'pack': SEC, 'entities': []}, 'content', SEC, 'entities.json')
    write({'version': 1, 'pack': SEC, 'relations': [], 'notes': []}, 'content', SEC, 'relations.json')

    # ---------------- shared files
    src = read('content/sources.json')
    have = {s['id'] for s in src['sources']}
    for s in R['sources']:
        sid = 'bt-' + s['id']
        if sid not in have:
            src['sources'].append({'id': sid, 'title': s['title'], 'publisher': s['publisher'], 'url': s['url'],
                                   'licence': 'CC BY-SA 4.0; read and cite' if s['publisher'] == 'wikipedia' else 'not stated; read and cite only',
                                   'use': 'cite', 'lang': s['lang']})
    write(src, 'content', 'sources.json')
    packs = read('content/packs.json')
    if not any(p['id'] == SEC for p in packs['packs']):
        packs['packs'].append({'id': SEC, 'url': f'content/{SEC}/pack.json'})
    write(packs, 'content', 'packs.json')
    idx = read('content/index.json')
    for c in cards:
        row = {'pack': SEC, 'layer': 'bone', 'vi': c['names']['vi'], 'en': c['names']['en'], 'in3d': c['type'] == 'part'}
        if c['type'] == 'group':
            row['group'] = True
        idx['entities'][c['id']] = row
    write(idx, 'content', 'index.json')
    alt = read('content/alt_names.json')
    for pid, (nvi, nen, alt_vi, alt_en, *_r) in PARTS.items():
        row = {}
        if alt_vi:
            row['vi'] = alt_vi
        if alt_en:
            row['en'] = alt_en
        if row:
            alt['names'][pid] = row
        else:
            alt['names'].pop(pid, None)
    write(alt, 'content', 'alt_names.json')

    # registry block in index.html
    p = J('index.html')
    s = open(p, encoding='utf-8').read()
    mt = re.search(r'var REG = (\{.*?\}); // registry', s)
    reg = json.loads(mt.group(1))
    entry = {'id': SEC, 'status': 'ready', 'label': LABEL, 'vi_draft': True, 'group': 'tissue', 'layers': ['bone'],
             'pack': f'content/{SEC}/pack.json', 'read': ['tree', 'tips', 'cards', 'facts', 'questions'],
             'features': ['review'], 'cases': ['review'], 'spread_off': True, 'select_focus': True,
             'view': {'focusFit': 'sphere', 'focusSphereFill': 0.6, 'focusMinRadius': 0.01, 'focusMinDistance': 0.05, 'minDistance': 0.03, 'focusMaxDistance': 2.4,
                      'framingCases': ['bc_compact_bone', 'bc_osteon', 'bc_nutrient_foramen'],
                      # a picked layer is seen from where its cut face shows (the bone and the vault from the front, the block from its corner)
                      # parts spread over the pieces: framed on the femur's upper end, where they show best
                      'partBox': {p: [-0.05, 0.34, -0.09, 0.05, 0.46, 0.01] for p in PROXIMAL_FRAME},
                      'partView': {p: ('back' if p == 'bc_nutrient_foramen' else 'top' if p in TOP_VIEW else {'long': 'front', 'compact': 'home', 'flat': 'front'}[v[6]]) for p, v in PARTS.items()}},
             'review': {'skip_kinds': [], 'skip_ids': []}}
    regs = [r for r in reg['regions'] if r['id'] != SEC] + [entry]
    reg['regions'] = regs
    if 'tissue' not in reg['groups']:
        reg['groups'].append('tissue')
    s = s[:mt.start(1)] + json.dumps(reg, ensure_ascii=False, separators=(',', ':')) + s[mt.end(1):]
    open(p, 'w', encoding='utf-8').write(s)
    print(f'cards {len(cards)}, facts {len(facts)}, questions {len(questions)}, sources {len(R["sources"])}')


if __name__ == '__main__':
    main()
