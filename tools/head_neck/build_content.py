"""Head and neck muscles (2026-12-18, thread "Add head and neck muscles"): everything the page needs besides the GLBs.

Three member regions, built by tools/muscles (REGION=head / REGION=neck sh tools/muscles/run_all.sh;
REGION=larynx LAYER=cartilage for the cartilages):
  head_muscles       the Muscles layer of the skull: face, eye, scalp, chewing, tongue, suprahyoid
  neck_muscles       the Muscles layer of the vertebral column: superficial neck, infrahyoid, prevertebral, scalene,
                     suboccipital, pharynx, larynx
  larynx_cartilages  the laryngeal cartilages (class bone, layer cartilage; layer_of the vertebral column): their own
                     member since 2026-12-18, so they show with the bones and carry the larynx ligaments
Writes, for each member MID
- models/MID/manifest.json (from build_report.json), landmarks.json / landmark_regions.json / typical_area_patches.json
  (empty until the shared muscle-landmark tool fills them)
- content/MID/{pack,tree,cards,facts,tips,questions,entities,relations}.json, content/MID_spread.json
and: content/packs.json, content/sources.json (new sources), content/alt_names.json ("còn gọi"), content/index.json
(the entities, in3d), the three registry entries in index.html, and the VTT names on the muscle entities other
packs already had (old names kept as "còn gọi"). Idempotent.     python3 tools/head_neck/build_content.py
Names and facts: tools/head_neck/data.py (two sources per fact)."""
import glob, json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
from data import GROUPS, MUSCLES, CARTILAGES, CART_SRC, CART_FACTS  # noqa: E402

HEAD_GROUPS = ['hn_extraocular', 'hn_epicranius', 'hn_eyelid', 'hn_nose', 'hn_mouth', 'hn_mastication', 'hn_tongue', 'hn_suprahyoid']
MEMBER = {g[0]: ('head_muscles' if g[0] in HEAD_GROUPS else 'neck_muscles') for g in GROUPS}
# tree headings: head muscles under "Đầu mặt"; the neck groups under "Cổ" (the skull tree's own "Cổ" heading, so a
# view with the skull joins them under one heading; joined.js joins headings with the same label)
HEADING = {'head': ('head_face', {'vi': 'Đầu mặt', 'en': 'Head and face'}), 'neck': ('neck', {'vi': 'Cổ', 'en': 'Neck'})}
HEADING_OF = {g: ('head' if g in HEAD_GROUPS and g != 'hn_suprahyoid' else 'neck') for g in MEMBER}
MIDS = ('head_muscles', 'neck_muscles', 'larynx_cartilages')
LAYER_OF = {'head_muscles': ['skull'], 'neck_muscles': ['vertebral_column'], 'larynx_cartilages': ['vertebral_column']}
LABEL = {'head_muscles': {'vi': 'Cơ đầu mặt', 'en': 'Muscles of the head'}, 'neck_muscles': {'vi': 'Cơ cổ', 'en': 'Muscles of the neck'},
         'larynx_cartilages': {'vi': 'Các sụn thanh quản', 'en': 'Laryngeal cartilages'}}
CODED = ['#C0453B', '#A8433A', '#D0644E', '#B8524A', '#9E3B33', '#C95C55', '#B34A3F', '#D17060']
CART_COLOR = '#E4B383'
SUBTYPE = {'common_tendinous_ring': 'ring', 'epicranial_aponeurosis': 'aponeurosis'}
from blood import BLOOD, SOURCES as BLOOD_SOURCES  # noqa: E402
NEW_SOURCES = [
    ('wp-list-muscles', 'List of skeletal muscles of the human body (Wikipedia)', 'wikipedia', 'https://en.wikipedia.org/wiki/List_of_skeletal_muscles_of_the_human_body', 'en'),
    ('tma-extraocular', 'The Extraocular Muscles (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/head/organs/eye/extraocular-muscles/', 'en'),
    ('tma-scalp', 'The Scalp (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/head/areas/scalp/', 'en'),
    ('tma-facial-expression', 'Muscles of Facial Expression (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/head/muscles/facial-expression/', 'en'),
    ('tma-tongue', 'The Tongue: muscles (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/head/muscles/tongue/', 'en'),
    ('tma-posterior-triangle', 'The Posterior Triangle of the Neck (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/neck/areas/posterior-triangle/', 'en'),
    ('tma-suprahyoid', 'The Suprahyoid Muscles (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/neck/muscles/suprahyoid-muscles/', 'en'),
    ('tma-infrahyoid', 'The Infrahyoid Muscles (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/neck/muscles/infrahyoid/', 'en'),
    ('tma-prevertebral', 'The Prevertebral Muscles (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/neck/muscles/prevertebral/', 'en'),
    ('tma-scalene', 'The Scalene Muscles (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/neck/muscles/scalene/', 'en'),
    ('tma-suboccipital', 'The Suboccipital Muscles (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/neck/muscles/suboccipital/', 'en'),
    ('tma-pharynx', 'The Pharynx (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/neck/viscera/pharynx/', 'en'),
    ('tma-larynx-muscles', 'Muscles of the Larynx (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/neck/viscera/larynx/muscles/', 'en'),
    ('tma-larynx-cartilages', 'Laryngeal Cartilages (TeachMeAnatomy)', 'teachmeanatomy', 'https://teachmeanatomy.info/neck/viscera/larynx/laryngealcartilages/', 'en'),
    ('tyh-mat', 'Mắt và thần kinh thị giác - Giải phẫu Y Hà Nội', 'testyhoc', 'https://testyhoc.vn/mat-va-than-kinh-thi-giac-giai-phau-y-ha-noi', 'vi'),
    ('ykhoa-thanh-quan', 'Giải phẫu số 22: thanh quản (ykhoa.org)', 'ykhoa', 'https://ykhoa.org/giai-phau-so-22-thanh-quan', 'vi'),
    ('dt-hau', 'Giải phẫu hầu (dieutri.vn)', 'dieutri', 'https://www.dieutri.vn/giaiphaunguoi/giai-phau-hau', 'vi'),
] + BLOOD_SOURCES


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def write(p, data, compact=False):
    """Our own files: indent 1 (compact=True: one line). A file another tool owns keeps its own layout
    (one line, its separators, with or without a last newline), so the diff shows only what changed."""
    full = os.path.join(ROOT, p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    kw, nl = ({'separators': (',', ':')} if compact else {'indent': 1}), '\n'
    if os.path.exists(full):
        old = open(full, encoding='utf-8').read()
        if old.count('\n') <= 1:
            kw = {'separators': (',', ':')} if old[:40].replace(' ', '') == old[:40] else {}
            nl = '\n' if old.endswith('\n') else ''
    with open(full, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, **kw)
        f.write(nl)


def same(a, b):
    # two names that differ only in dashes (cơ cằm – móng / cơ cằm móng) are one name, not a còn gọi
    n = lambda x: ' '.join(x.replace('–', ' ').replace('-', ' ').split()).lower()
    return n(a) == n(b)


for _m in MUSCLES:
    _m['alt'] = [a for a in _m['alt'] if not same(a, _m['vi'])]


def cap(s):
    return s[:1].upper() + s[1:]


# ---- id checks: every bone end is a real card (a landmark id is turned into its card) ----
card_ids = set()
for f in glob.glob(os.path.join(ROOT, 'content/*/cards.json')):
    if os.path.basename(os.path.dirname(f)) in MIDS:
        continue
    card_ids |= {c['id'] for c in json.load(open(f, encoding='utf-8'))['cards']}
    card_ids |= {e['id'] for e in json.load(open(f.replace('cards.json', 'entities.json'), encoding='utf-8'))['entities']}
lm_card = {}
for f in glob.glob(os.path.join(ROOT, 'models/*/landmarks.json')) + [os.path.join(ROOT, 'models/skull/landmarks.json')]:
    for lm in json.load(open(f, encoding='utf-8')).get('landmarks', []):
        lm_card.setdefault(lm['id'].split('@')[0], lm.get('card', lm['id'].split('@')[0]))
cart_cards = {pid[:-2] if pid.endswith(('_r', '_l')) else pid for pid, *_ in CARTILAGES}


def card_of(b):
    if b in cart_cards or b == 'muscle.common_tendinous_ring':
        return b
    if b == 'common_tendinous_ring':
        return 'muscle.common_tendinous_ring'
        return b
    if b.startswith('larynx.'):                     # a part of a cartilage (the oblique line): the cartilage's card
        return next(c for c in cart_cards if b.startswith(c))
    if b in card_ids:
        return b
    if b in lm_card and lm_card[b] in card_ids:
        return lm_card[b]
    raise SystemExit(f'unknown bone end {b!r}')


GNAME = {g[0]: g for g in GROUPS}
# the region part lists (tools/muscles/regions/<region>_muscle.py), for the multi-piece muscles
import importlib.util as _iu
for _r in ('head', 'neck'):
    _sp = _iu.spec_from_file_location('_regions_' + _r, os.path.join(ROOT, f'tools/muscles/regions/{_r}_muscle.py'))
    _mod = _iu.module_from_spec(_sp); sys.modules['_regions_' + _r] = _mod; _sp.loader.exec_module(_mod)
# Z-Anatomy piece -> (sub id, vi, en): the named parts of a muscle (VI: VTT/YHN wording; ykhoa for the larynx)
SUBNAME = {
    'Orbital part of orbicularis oculi': ('orbital_part', 'phần ổ mắt', 'orbital part'),
    'Palpebral part of orbicularis oculi': ('palpebral_part', 'phần mi', 'palpebral part'),
    'Superficial part of masseter': ('superficial_part', 'phần nông', 'superficial part'),
    'Deep part of masseter': ('deep_part', 'phần sâu', 'deep part'),
    'Superior head of lateral pterygoid muscle': ('superior_head', 'đầu trên', 'superior head'),
    'Inferior head of lateral pterygoid muscle': ('inferior_head', 'đầu dưới', 'inferior head'),
    'Anterior belly of digastric muscle': ('anterior_belly', 'bụng trước', 'anterior belly'),
    'Intermediate tendon of digastric muscle': ('intermediate_tendon', 'gân trung gian', 'intermediate tendon'),
    'Posterior belly of digastric muscle': ('posterior_belly', 'bụng sau', 'posterior belly'),
    'Straight part of cricothyroid muscle': ('straight_part', 'phần thẳng', 'straight part'),
    'Oblique part of cricothyroid muscle': ('oblique_part', 'phần chéo', 'oblique part'),
    'External part of thyro-arytenoid muscle': ('external_part', 'phần ngoài', 'external part'),
    'Thyro-epiglottic part of thyro-arytenoid muscle': ('thyro_epiglottic_part', 'phần giáp nắp', 'thyro-epiglottic part'),
}
mus_by = {m['name']: m for m in MUSCLES}
assert len(mus_by) == len(MUSCLES)

# ---- the other packs' muscle entities: VTT names win, the old name becomes "còn gọi" ----
renamed = []
for f in sorted(glob.glob(os.path.join(ROOT, 'content/*/entities.json'))):
    pack = os.path.basename(os.path.dirname(f))
    if pack in MIDS:
        continue
    E = json.load(open(f, encoding='utf-8'))
    changed = False
    for e in E['entities']:
        m = mus_by.get(e['id'][len('muscle.'):]) if e['id'].startswith('muscle.') else None
        if not m:
            continue
        old = e['names'].get('vi')
        if old != m['vi']:
            alt = [a for a in e['names'].get('vi_alt', []) if not same(a, m['vi'])]
            if old and old not in alt and not same(old, m['vi']):
                alt.insert(0, old)
            e['names']['vi'] = m['vi']
            e['names']['vi_alt'] = alt
            renamed.append((pack, e['id'], old, m['vi']))
            changed = True
        if any(same(a, m['vi']) for a in e['names'].get('vi_alt', [])):
            e['names']['vi_alt'] = [a for a in e['names']['vi_alt'] if not same(a, m['vi'])]; changed = True
        if e['names'].get('en') != m['en']:
            e['names']['en'] = m['en']; changed = True
    if changed:
        write(os.path.relpath(f, ROOT), E)
existing = set()
for f in glob.glob(os.path.join(ROOT, 'content/*/entities.json')):
    if os.path.basename(os.path.dirname(f)) not in MIDS:
        existing |= {e['id'] for e in json.load(open(f, encoding='utf-8'))['entities']}

# ---- per member ----
reg_entries = []
alt_out = {}
index_add = {}
for MID, REGION in (('head_muscles', 'head'), ('neck_muscles', 'neck'), ('larynx_cartilages', 'larynx')):
    report = read(f'models/{MID}/build_report.json')
    parts, cards, facts, rels, ents = [], [], [], [], []
    seen_cards = set()
    for i, p in enumerate(report['parts']):
        pid = p['id']
        cart = next((c for c in CARTILAGES if c[0] == pid), None)
        if cart:
            side = 'R' if pid.endswith('_r') else 'L' if pid.endswith('_l') else 'M'
            parts.append({'id': pid, 'class': 'cartilage', 'layer': 'cartilage', 'side': side, 'en': cap(cart[3]), 'vi': cap(cart[2]),
                          'color': CART_COLOR, 'material': 'bone', 'source_object': ', '.join(p['source_objects']),
                          'triangles': p['triangles'], 'bbox': p['bbox'], 'center': p['center']})
            continue
        base = pid[len('muscle.'):]
        side = 'M'
        if base.endswith(('_r', '_l')):
            side = base[-1].upper(); base = base[:-2]
        m = mus_by[base]
        gi = [g[0] for g in GROUPS].index(m['group'])
        parts.append({'id': pid, 'class': 'muscle', 'layer': 'muscle', 'side': side, 'en': cap(m['en']), 'vi': cap(m['vi']),
                      'color': CODED[(gi * 3 + i // 2) % len(CODED)], 'material': 'muscle', 'source_object': ', '.join(p['source_objects']),
                      'triangles': p['triangles'], 'bbox': p['bbox'], 'center': p['center']})

    # The sources stand for a whole group of muscles (data.py GROUPS). Three ends the textbook (VTT) words otherwise, so it
    # is no source of the card's line there (read 2026-12-22): p. 32 the outer rim of the orbit and the zygomatic bone,
    # p. 36 the skin below the chin alone, p. 36 the spine "of the atlas", which has none (the axis is meant).
    VTT_SAYS_OTHERWISE = {('levator_labii_superioris', 'origin'), ('platysma', 'insertion'), ('obliquus_capitis_inferior', 'origin')}

    # muscle cards, facts, relations
    for m in MUSCLES:
        if MEMBER[m['group']] != MID:
            continue
        eid = 'muscle.' + m['name']
        src = [{'ref': r} for r in GNAME[m['group']][3]]
        rows_core, rows_extra = [], []

        def fact(key, kind, rel, vi, en, about=eid, bones=None, sources=None, status='cross_checked'):
            fid = f'f.{eid}.{key}'
            mine = [s for s in src if not (s['ref'].startswith('vtt-') and (m['name'], key) in VTT_SAYS_OTHERWISE)]
            f = {'id': fid, 'about': about, 'kind': kind, 'relation': rel, 'object': {'vi': m['vi'], 'en': m['en']},
                 'text': {'vi': vi, 'en': en}, 'depth': 'core' if m['core'] else 'extra', 'status': status, 'sources': sources or mine}
            if status != 'cross_checked':      # (shown nowhere: the sources name different things)
                facts.append(f)
                return fid
            if bones is not None:
                f['bones'] = bones
            facts.append(f)
            (rows_core if m['core'] else rows_extra).append({'vi': vi, 'en': en, 'facts_in_text': [fid]})
            return fid
        V, E = cap(m['vi']), cap(m['en'])
        if m['o'][1]:
            fo = fact('origin', 'attachment', 'origin', f'Nguyên ủy: {m["o"][1]}.', f'Origin: {m["o"][2]}.',
                      bones=list(dict.fromkeys(card_of(x) for x in m['o'][0] if x)))
            for b in dict.fromkeys(card_of(x) for x in m['o'][0] if x):
                rels.append({'id': f'r.{eid}.origin.{b}', 'type': 'origin', 'a': eid, 'b': b, 'depth': 'core', 'fact': fo})
        if m['i'][1]:
            fi = fact('insertion', 'attachment', 'insertion', f'Bám tận: {m["i"][1]}.', f'Insertion: {m["i"][2]}.',
                      bones=list(dict.fromkeys(card_of(x) for x in m['i'][0] if x)))
            for b in dict.fromkeys(card_of(x) for x in m['i'][0] if x):
                if any(r['id'] == f'r.{eid}.origin.{b}' for r in rels):
                    continue                 # (both ends on one cartilage/bone: one row is enough)
                rels.append({'id': f'r.{eid}.insertion.{b}', 'type': 'insertion', 'a': eid, 'b': b, 'depth': 'core', 'fact': fi})
        if m['action']:
            fact('action', 'function', 'action', f'Động tác: {m["action"][0]}.', f'Action: {m["action"][1]}.')
        if m['nerve']:
            fact('nerve', 'innervation', 'nerve', f'Thần kinh: {m["nerve"][0]}.', f'Nerve supply: {m["nerve"][1]}.')
        if m['name'] in BLOOD:
            bv, be, bs, st = BLOOD[m['name']]
            fact('blood', 'blood_supply', 'blood_supply', f'Mạch máu: {bv}.', f'Blood supply: {be}.', sources=[{'ref': r} for r in bs], status=st)
        home = HEADING[HEADING_OF[m['group']]][0]
        cards.append({'id': eid, 'type': 'muscle', 'names': {'vi': m['vi'], 'vi_alt': m['alt'], 'en': m['en'], 'vi_draft': m['vi_draft']},
                      'home': home, 'also': [], 'group': m['group'], 'text': {'core': rows_core, 'extra': rows_extra},
                      'facts': [f['id'] for f in facts if f['about'] == eid]})
        if m['name'] in SUBTYPE:                 # (a tendon ring, an aponeurosis: only their function is asked for)
            cards[-1]['subtype'] = SUBTYPE[m['name']]
        if m['alt']:
            alt_out[eid] = {'vi': m['alt']}
        if eid not in existing:
            ents.append({'id': eid, 'layer': 'muscle', 'group': m['group'], 'names': {'vi': m['vi'], 'vi_alt': m['alt'], 'en': m['en']},
                         'vi_status': 'draft' if m['vi_draft'] else 'checked'})
        index_add[eid] = {'pack': MID, 'layer': 'muscle', 'vi': m['vi'], 'en': m['en'], 'in3d': True}
    # group cards
    for gid, gvi, gen, gsrc in GROUPS:
        if MEMBER[gid] != MID:
            continue
        mem = [m for m in MUSCLES if m['group'] == gid]
        fid = f'f.{gid}.members'
        vi = f'{gvi} gồm: ' + ', '.join(m['vi'] for m in mem) + '.'
        en = f'{gen}: ' + ', '.join(m['en'] for m in mem) + '.'
        facts.append({'id': fid, 'about': gid, 'kind': 'identity', 'text': {'vi': vi, 'en': en}, 'depth': 'core', 'status': 'cross_checked',
                      'sources': [{'ref': r} for r in gsrc]})
        cards.append({'id': gid, 'type': 'group', 'names': {'vi': gvi, 'vi_alt': [], 'en': gen, 'vi_draft': False},
                      'home': HEADING[HEADING_OF[gid]][0], 'also': [], 'text': {'core': [{'vi': vi, 'en': en, 'facts_in_text': [fid]}], 'extra': []},
                      'facts': [fid]})
    # cartilage cards
    if MID == 'larynx_cartilages':
        for cid in dict.fromkeys(pid[:-2] if pid.endswith(('_r', '_l')) else pid for pid, *_ in CARTILAGES):
            c = next(x for x in CARTILAGES if x[0].startswith(cid))
            rows = []
            for key, vi, en in CART_FACTS[cid]:
                fid = f'f.{cid}.{key}'
                facts.append({'id': fid, 'about': cid, 'kind': 'identity', 'text': {'vi': vi, 'en': en}, 'depth': 'core', 'status': 'cross_checked',
                              'sources': [{'ref': r} for r in CART_SRC]})
                rows.append({'vi': vi, 'en': en, 'facts_in_text': [fid]})
            cards.append({'id': cid, 'type': 'bone', 'names': {'vi': c[2], 'vi_alt': [], 'en': c[3], 'la': c[4], 'vi_draft': False},
                          'home': 'larynx', 'also': [], 'text': {'core': rows, 'extra': []}, 'facts': [f'f.{cid}.{k}' for k, *_ in CART_FACTS[cid]]})
            ents.append({'id': cid, 'layer': 'bone', 'names': {'vi': c[2], 'vi_alt': [], 'en': c[3]}, 'vi_status': 'checked'})
            index_add[cid] = {'pack': MID, 'layer': 'bone', 'vi': c[2], 'en': c[3], 'in3d': True}
        cards.append({'id': 'larynx', 'type': 'group', 'names': {'vi': 'Các sụn thanh quản', 'vi_alt': [], 'en': 'Laryngeal cartilages', 'vi_draft': False},
                      'home': 'larynx', 'also': [], 'text': {'core': [], 'extra': []}, 'facts': []})

    # tree: headings (region) > layer > groups > muscles
    heads = {}
    for gid, gvi, gen, _ in GROUPS:
        if MEMBER[gid] != MID:
            continue
        h = HEADING_OF[gid]
        heads.setdefault(h, []).append({'kind': 'group', 'id': gid, 'label': {'vi': gvi, 'en': gen},
                                        'children': ['muscle.' + m['name'] for m in MUSCLES if m['group'] == gid]})
    nodes = [{'kind': 'region', 'id': HEADING[h][0], 'label': HEADING[h][1], 'children': [{'kind': 'layer', 'layer': 'muscle', 'children': g}]}
             for h, g in heads.items()]
    if MID == 'larynx_cartilages':
        nodes.append({'kind': 'region', 'id': 'larynx', 'label': {'vi': 'Thanh quản', 'en': 'Larynx'},
                      'children': [{'kind': 'layer', 'layer': 'bone', 'children': [{'kind': 'group', 'id': 'larynx_cartilages', 'card': 'larynx', 'label': {'vi': 'Các sụn thanh quản', 'en': 'Laryngeal cartilages'},
                                                                                    'children': list(dict.fromkeys(pid[:-2] if pid.endswith(('_r', '_l')) else pid for pid, *_ in CARTILAGES))}]}]})
    tree = {'version': 2, 'section': {'id': MID}, 'label': LABEL[MID], 'nodes': nodes}

    # models
    lv = report['levels']
    pal = read('models/lower_limb/landmark_regions.json')['palette']
    leg_man = read('models/lower_limb/manifest.json')
    # (2026-12-19: its own class: a joined view takes the first member's name for a class, so "bone" here named the
    # bones of the whole body "Sụn" whenever the larynx loaded first)
    classes = {'cartilage': {'en': 'Cartilages', 'vi': 'Sụn'}} if MID == 'larynx_cartilages' else {'muscle': {'en': 'Muscles', 'vi': 'Cơ'}}
    manifest = {'version': 2, 'units': 'm', 'up': 'Y', 'section': MID, 'body': 'm', 'data_version': '2026-12-18.1',
                'orientation': leg_man['orientation'], 'bbox': lv['full']['bbox'],
                'levels': {k: {kk: v[kk] for kk in ('file', 'triangles', 'vertices', 'bytes', 'bbox')} for k, v in lv.items()},
                'classes': classes, 'parts': parts, 'vertex_data': report.get('vertex_data'), 'licence': leg_man['licence'],
                'source': report.get('source'), 'landmarks': {'file': f'models/{MID}/landmarks.json', 'count': 0}}
    write(f'models/{MID}/manifest.json', manifest)
    if not os.path.exists(os.path.join(ROOT, f'models/{MID}/landmarks.json')):   # (the landmark tool owns these once it runs)
        write(f'models/{MID}/landmarks.json', {'version': 1, 'section': MID, 'units': 'm', 'frame': 'manifest', 'landmarks': []}, True)
        write(f'models/{MID}/landmark_regions.json', {'version': 1, 'section': MID, 'palette': pal, 'marks': {}}, True)
        write(f'models/{MID}/typical_area_patches.json', {'version': 1, 'section': MID, 'rings': 4, 'segs': 32, 'about': 'none yet', 'marks': {}}, True)

    C = f'content/{MID}/'
    # muscles made of several Z-Anatomy pieces: the pieces become the muscle's landmarks (shared landmark tool)
    sub = {}
    for pid, objs in (__import__('importlib').import_module('_regions_' + REGION).PARTS if REGION != 'larynx' else []):
        if len(objs) > 1 and pid.startswith('muscle.'):
            sub[pid] = [{'id': SUBNAME[o.rsplit('.', 1)[0]][0], 'en': SUBNAME[o.rsplit('.', 1)[0]][2], 'vi': SUBNAME[o.rsplit('.', 1)[0]][1], 'source_object': o} for o in objs]
    write(C + 'subparts.json', sub)   # muscle part id -> its Z-Anatomy pieces (tools/soft_landmarks: they become the muscle's landmarks)
    write(C + 'tree.json', tree)
    write(C + 'cards.json', {'version': 1, 'cards': cards})
    write(C + 'facts.json', {'version': 1, 'facts': facts, 'muscles': []})
    write(C + 'tips.json', {'version': 1, 'about': 'no memory tips yet (a tip needs a real source)', 'parts': {}})
    if not os.path.exists(os.path.join(ROOT, C + 'questions.json')):           # (the question tool owns this once it runs)
        write(C + 'questions.json', {'version': 1, 'item_names': {}, 'questions': []})
    write(C + 'entities.json', {'version': 1, 'pack': MID, 'about': ('Laryngeal cartilages' if REGION == 'larynx' else 'Muscles no other pack names') + ': tools/head_neck/build_content.py', 'entities': ents})
    # (the origins, insertions and nerves of this file are completed by tools/relations/muscles.py: run it after this tool,
    # then names.py, across.mjs and tools/soft_questions/build.py; see tools/relations/README.md)
    write(C + 'relations.json', {'version': 1, 'pack': MID, 'about': 'origins, insertions and nerves of the muscles that no bone or nerve pack says (table: tools/relations/muscle_ends.py, written by muscles.py)', 'relations': rels, 'notes': []})
    write(C + 'pack.json', {'version': 1, 'id': MID, 'section': MID, 'label': LABEL[MID],
                            'files': {k: k + '.json' for k in ('tree', 'cards', 'facts', 'tips', 'questions', 'entities', 'relations')},
                            'features': {'relations': True},
                            'models': {'manifest': f'models/{MID}/manifest.json', 'landmarks': f'models/{MID}/landmarks.json', 'regions': f'models/{MID}/landmark_regions.json'},
                            'vi_draft': any(m['vi_draft'] for m in MUSCLES if MEMBER[m['group']] == MID)})
    # spread: the larynx moves as one piece (the cartilages interlock; so do the small muscles on them)
    units = []
    if MID == 'neck_muscles':
        units = [[p['id'] for p in parts if any(p['id'].startswith(f'muscle.{m["name"]}') for m in MUSCLES if m['group'] == 'hn_larynx')]]
    if MID == 'larynx_cartilages':
        units = [[p['id'] for p in parts]]
    write(f'content/{MID}_spread.json', {'views': [], 'midline': {}, 'groups': [], 'units': units, 'rules': {}})
    layer, stem = ('cartilage', 'cartilages') if MID == 'larynx_cartilages' else ('muscle', 'muscles')
    reg_entries.append({'id': MID, 'status': 'member', 'group': 'head', 'layers': [layer], 'pack': f'content/{MID}/pack.json',
                        'manifest': f'models/{MID}/manifest.json', 'levels': f'models/{MID}/{stem}_{{level}}.glb',
                        'read': ['tree', 'tips', 'cards', 'facts', 'questions'], 'spread': True, 'landmarks': True,
                        'layer_of': LAYER_OF[MID]})
    print(MID, 'parts', len(parts), 'cards', len(cards), 'facts', len(facts), 'relations', len(rels), 'new entities', len(ents))

# packs list
packs = read('content/packs.json')
for MID in MIDS:
    if not any(p['id'] == MID for p in packs['packs']):
        packs['packs'].append({'id': MID, 'url': f'content/{MID}/pack.json'})
write('content/packs.json', packs)
# sources
S = read('content/sources.json')
have = {s['id'] for s in S['sources']}
for sid, title, pub, url, lang in NEW_SOURCES:
    if sid not in have:
        S['sources'].append({'id': sid, 'title': title, 'publisher': pub, 'url': url, 'licence': 'not stated; read and cite only', 'use': 'cite', 'lang': lang})
used = {r for g in GROUPS for r in g[3]} | set(CART_SRC)
missing = used - {s['id'] for s in S['sources']}
assert not missing, missing
write('content/sources.json', S)
# "còn gọi"
A = read('content/alt_names.json')
for k, v in alt_out.items():
    A['names'][k] = {**A['names'].get(k, {}), 'vi': v['vi']}
write('content/alt_names.json', A)
# index of every entity
I = read('content/index.json')
I['entities'].update(index_add)
write('content/index.json', I)
# registry block in index.html
p = os.path.join(ROOT, 'index.html')
s = open(p, encoding='utf-8').read()
mm = re.search(r'var REG = (\{.*?\}); // registry', s)
reg = json.loads(mm.group(1))
old = {r['id']: r for r in reg['regions']}
regions = [r for r in reg['regions'] if r['id'] not in MIDS]
for e in reg_entries:                       # keep fields other tools added (motions, baked lines)
    for k in ('motions', 'baked_lines', 'bones_with'):  # (bones_with: js/mix.js)
        if k in old.get(e['id'], {}):
            e[k] = old[e['id']][k]
    if os.path.exists(os.path.join(ROOT, 'content', e['id'], 'motions.json')):  # tools/head_neck/build_motions.py
        e['motions'] = 'content/%s/motions.json' % e['id']
at = max(i for i, r in enumerate(regions) if r.get('status') == 'member') + 1 if any(r.get('status') == 'member' for r in regions) else len(regions)
reg['regions'] = regions[:at] + reg_entries + regions[at:]
s = s[:mm.start(1)] + json.dumps(reg, ensure_ascii=False, separators=(',', ':')) + s[mm.end(1):]
open(p, 'w', encoding='utf-8').write(s)
print('renamed', renamed)
