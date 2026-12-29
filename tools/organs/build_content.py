"""The chest organs: everything the page needs besides the GLBs (built by tools/organs and
LAYER=organ REGION=thorax|neck sh tools/muscles/run_all.sh).   python3 tools/organs/build_content.py [member ...]
Another set of organs has its own data.py, landmark_data.py, landmark_facts.py, english.py and pieces.py in a folder of its
own: ORGANS=belly python3 tools/organs/build_content.py [member ...]   (tools/organs/belly).

Writes, for each member (data.py MEMBERS: the organs of one body system in one region, a layer of that region with a
switch of its own; never a region of its own in the picker)
- models/<member>/manifest.json (+ empty landmarks/regions/patches that tools/organs/landmarks.py fills)
- content/<member>/{pack,tree,cards,facts,tips,questions,entities,relations}.json and content/<member>_spread.json
- its registry entry in index.html / test.html, content/packs.json, content/index.json (for tools/latin_names),
  content/textbook_regions.json (the "textbook" gate), the new sources in content/sources.json, the "còn gọi" and
  English alternates in content/alt_names.json, the Latin in tools/latin_names/manual.json, and in
  content/relation_types.json the relation types of organs (ORGAN_TYPES).

Names, groups, facts and relations: tools/organs/data.py (two sources for every fact); the landmarks' lines:
landmark_facts.py. One card per organ, type "organ" whatever its system (tools/layer_check.py reads the info block by
card type: an organ's is its "function" fact); the layer, the part's class and the card's place line are the system's
(names: content/layers.json). Idempotent, but it writes cards.json without the landmarks' new text: run
landmarks.py after it."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
if os.environ.get('ORGANS'):
    sys.path.insert(0, os.path.join(HERE, os.environ['ORGANS']))
import data as D  # noqa: E402
import landmark_data as LD  # noqa: E402
import landmark_facts as LF  # noqa: E402
import english as EN  # noqa: E402
from pieces import PLACE  # noqa: E402

MIDS = sys.argv[1:] or list(D.MEMBERS)


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def exists(p):
    return os.path.exists(os.path.join(ROOT, p))


def write(p, data, compact=False):
    full = os.path.join(ROOT, p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, 'w', encoding='utf-8') as f:
        if compact: json.dump(data, f, ensure_ascii=False, separators=(',', ':'))
        else: json.dump(data, f, ensure_ascii=False, indent=1)
        f.write('\n')


FORMS = [(kw, tail) for kw in ({}, {'indent': 1}, {'indent': 2}, {'separators': (',', ':')}) for tail in ('', '\n')]


def shared(p):
    """A file other tools write too (content/index.json, packs.json, sources.json, ...): its data and a writer that keeps
    the layout the file has now (one line or indented, with or without a last newline), so a rerun changes only our rows."""
    text = open(os.path.join(ROOT, p), encoding='utf-8').read()
    data = json.loads(text)
    form = next(((kw, tail) for kw, tail in FORMS if json.dumps(data, ensure_ascii=False, **kw) + tail == text), None)
    if form is None:
        raise SystemExit(f'{p}: layout not recognised; not written')

    def put(new):
        out = json.dumps(new, ensure_ascii=False, **form[0]) + form[1]
        if out != text:
            open(os.path.join(ROOT, p), 'w', encoding='utf-8').write(out)
    return data, put


def as_ta(la):
    """a Latin name as Terminologia Anatomica writes it: a first word that is an abbreviation (Lig., Mm.) in small letters. Only so does
    tools/latin_names/build.py find it there and spell it out on the cards"""
    return la[0].lower() + la[1:] if la and re.match(r'(Ligg|Lig|Mm|M|Aa|A|Vv|V|Nn|N|Rr|R)\. ', la) else la


def write_manual(p, data):
    """tools/latin_names/manual.json: one key per line."""
    rows = [f'{json.dumps(k, ensure_ascii=False)}: {json.dumps(v, ensure_ascii=False)}' for k, v in data.items()]
    with open(os.path.join(ROOT, p), 'w', encoding='utf-8') as f:
        f.write('{\n' + ',\n'.join(rows) + '\n}\n')


def cap(s):
    return s[0].upper() + s[1:] if s else s


def short(eid):
    return eid.replace('.', '_')


def entity_of(pid):
    return re.sub(r'_[rl]$', '', pid) if re.sub(r'_[rl]$', '', pid) in D.NAMES and pid not in D.NAMES else pid


# the look of each organ: (natural colour, colour in the colour-coded look)
LOOK = {
    'organ.right_ventricle': ('#B5574E', '#C8463C'), 'organ.left_ventricle': ('#AE4F47', '#A83228'),
    'organ.right_atrium': ('#C06B5F', '#DD6E60'), 'organ.left_atrium': ('#BA6358', '#D65A4E'),
    'organ.tricuspid_valve': ('#E8D9C4', '#E9C46A'), 'organ.mitral_valve': ('#E8D9C4', '#F4A261'),
    'organ.pulmonary_valve': ('#E8D9C4', '#8AB17D'), 'organ.aortic_valve': ('#E8D9C4', '#E76F51'),
    'organ.pericardium': ('#D9C7B8', '#C9ADA7'),
    # (the airway in violets: a blue or a green would lie too near its cartilage rings' light blue, tests/tissue_colours.mjs)
    'organ.trachea_thoracic': ('#DCD3C2', '#B9A6D3'), 'organ.trachea_cervical': ('#DCD3C2', '#B9A6D3'),
    'organ.right_main_bronchus': ('#DCD3C2', '#A78FC9'), 'organ.left_main_bronchus': ('#DCD3C2', '#A78FC9'),
    'organ.right_superior_lobar_bronchus': ('#D8CEBB', '#7F63AE'), 'organ.right_middle_lobar_bronchus': ('#D8CEBB', '#9579BE'),
    'organ.right_inferior_lobar_bronchus': ('#D8CEBB', '#61468F'), 'organ.left_superior_lobar_bronchus': ('#D8CEBB', '#7F63AE'),
    'organ.left_inferior_lobar_bronchus': ('#D8CEBB', '#61468F'),
    'organ.right_lung_superior_lobe': ('#DDAAA0', '#E5989B'), 'organ.right_lung_middle_lobe': ('#D49C94', '#FFB4A2'),
    'organ.right_lung_inferior_lobe': ('#C98F88', '#B5838D'), 'organ.left_lung_superior_lobe': ('#DDAAA0', '#E5989B'),
    'organ.left_lung_inferior_lobe': ('#C98F88', '#B5838D'),
    'organ.pleura': ('#BCCAD6', '#9DB4C0'),
    'organ.oesophagus_thoracic': ('#C98B79', '#B08968'), 'organ.oesophagus_cervical': ('#C98B79', '#B08968'),
    'organ.thymus': ('#E3C6A8', '#DDB892'),
}
RINGED = 'trachea', 'main_bronchus'       # (their rings of cartilage are marked in their points: finer.py)
# relation types: the organ ends this layer adds to the shared list, and the three types only organs have
ORGAN_TYPES = {
    'passes_through': {'a': ['nerve', 'vessel', 'muscle', 'organ'], 'b': ['bone', 'space', 'muscle'], 'phrase_a': {'vi': 'đi qua {b}', 'en': 'passes through {b}'},
                       'phrase_b': {'vi': 'đi qua', 'en': 'passes through'}},
    'opens_into': {'a': ['organ'], 'b': ['organ'], 'phrase_a': {'vi': 'thông với {b}', 'en': 'opens into {b}'}, 'phrase_b': {'vi': 'thông vào đây', 'en': 'opens here'}},
    'ventilates': {'a': ['organ'], 'b': ['organ'], 'phrase_a': {'vi': 'dẫn khí vào {b}', 'en': 'carries air to {b}'}, 'phrase_b': {'vi': 'dẫn khí vào đây', 'en': 'carries air here'}},
    'wraps': {'a': ['organ'], 'b': ['organ'], 'phrase_a': {'vi': 'bọc {b}', 'en': 'covers {b}'}, 'phrase_b': {'vi': 'được bọc bởi {a}', 'en': 'covered by {a}'}},
    'branch_of': {'a': ['nerve', 'vessel', 'organ'], 'b': ['nerve', 'vessel', 'organ'], 'phrase_a': {'vi': 'nhánh của {b}', 'en': 'branch of {b}'},
                  'phrase_b': {'vi': 'cho nhánh {a}', 'en': 'gives off {a}'}},
    'continuation_of': {'a': ['vessel', 'organ'], 'b': ['vessel', 'organ'], 'phrase_a': {'vi': 'chạy tiếp theo {b}', 'en': 'continuation of {b}'},
                        'phrase_b': {'vi': 'tiếp tục thành {a}', 'en': 'continues as {a}'}},
}
LOOK.update(getattr(D, 'LOOK', {}))
ORGAN_TYPES.update(getattr(D, 'TYPES', {}))
LAYERS = {l['id']: l for l in read('content/layers.json')['layers']}
# each language with sentences and sources of its own (belly/data.py LOCALIZED): the language of every source
LOCALIZED = getattr(D, 'LOCALIZED', False)
LANG = {s['id']: s.get('lang', 'en') for s in [*read('content/sources.json')['sources'], *D.SOURCES]}
# rows of the parts list that one language alone has: (heading or member, row): its languages (js/joined.js treeIn)
LISTED = getattr(D, 'LISTED', {})
LICENCE = getattr(D, 'LICENCE', 'Models derived from Z-Anatomy (CC BY-SA 4.0) and BodyParts3D, (c) The Database Center for Life Science (CC BY-SA 2.1 Japan). '
                                'Modified; the pericardium and the pleura are built on them. Shared under CC BY-SA 4.0 '
                                '(https://creativecommons.org/licenses/by-sa/4.0/). Full credits: credits.html')


def build(MID):
    M, P = D.MEMBERS[MID], D.PLACES[PLACE[MID]]
    layer = M['layer']
    system = {'en': LAYERS[layer]['en'], 'vi': LAYERS[layer]['vi']}
    report = read(f'models/{MID}/build_report.json')
    bone_man = read(f'models/{P["bone_region"]}/manifest.json' if exists(f'models/{P["bone_region"]}/manifest.json') else 'models/manifest.json')
    names = {e: v for e, v in D.NAMES.items() if D.MEMBER[e] == MID}
    rows = [r for r in LD.ROWS[PLACE[MID]] if entity_of(r[1] if isinstance(r[1], str) else r[1][0]) in names]      # (the landmarks)
    facts, cards, entities, relations, problems = [], [], [], [], []

    def fact(fid, about, kind, vi, en, sources, depth='core', **extra):
        text = {lang: t for lang, t in (('vi', vi), ('en', en)) if t}            # (None: a language whose books do not teach it)
        if len(set(sources)) < 2:
            problems.append(f'{fid}: fewer than two sources')
        problems.extend(f'{fid}: fewer than two sources in {lang}' for lang in text if LOCALIZED and len({s for s in sources if LANG.get(s) == lang}) < 2)
        f = {'id': fid, 'about': about, 'kind': kind, 'text': text, 'depth': depth, 'status': 'cross_checked',
             'sources': [{'ref': s} for s in sources], **({'langs': list(text)} if len(text) == 1 else {}), **extra}
        facts.append(f)
        return f

    def line(f):
        return {**f['text'], 'facts_in_text': [f['id']], **({'langs': f['langs']} if 'langs' in f else {})}

    # ---------------------------------------------------------------- parts, cards, facts
    parts, seen = [], set()
    for p in report['parts']:
        pid = p['id']
        eid = entity_of(pid)
        if eid not in names:
            problems.append(f'{pid}: no name in data')
            continue
        vi, alt, en, alt_en, la = names[eid]
        natural, coded = LOOK[eid]
        pair = pid[-1].upper() if pid != eid else None                          # (one name for both: the side behind it)
        side = pair or D.side_of(eid)
        part = {'id': pid, 'class': layer + '_system', 'layer': layer, **({'side': side} if side else {}), **({'sac': True} if eid in D.SACS else {}),
                'en': cap(en) + ({'R': ' (right)', 'L': ' (left)'}.get(pair, '')), 'vi': cap(vi) + ({'R': ' (phải)', 'L': ' (trái)'}.get(pair, '')),
                'color': coded, 'natural': natural, 'material': 'organ', **({'marked': 'cartilage'} if any(w in eid for w in RINGED) else {}),
                'source_object': '; '.join(re.sub(r'^built:', '', x) for x in p['source_objects']),
                'triangles': p['triangles'], 'bbox': p['bbox'], 'center': p['center']}
        parts.append(part)
        if eid in seen:          # (both sides real: one card, one set of facts)
            continue
        seen.add(eid)
        entities.append({'id': eid, 'layer': 'organ', 'names': {'vi': vi, 'en': en, **({'vi_alt': alt} if alt else {})}, 'vi_status': 'checked'})
        core = []
        if eid in D.FUNCTION:
            t = D.FUNCTION[eid]
            core.append(line(fact(f'f.{MID}.{short(eid)}.function', eid, 'function', t[0], t[1], t[2], t[3])))
        else:
            problems.append(f'{eid}: no function fact')
        for k, vi_, en_, src, depth in D.MORE.get(eid, []):
            core.append(line(fact(f'f.{MID}.{short(eid)}.{k}', eid, 'identity', vi_, en_, src, depth)))
        cards.append({'id': eid, 'type': 'organ', 'names': {'vi': vi, 'vi_alt': alt, 'en': en, 'vi_draft': False},
                      'home': P['region_node'][0], 'also': [], 'text': {'core': core, 'extra': []}})
    for eid in names:
        if eid not in seen:
            problems.append(f'{eid}: named in data but not a part of the model')

    # organ -> organ
    for a, typ, b in D.LINKS:
        if a in seen and b in seen:
            relations.append({'id': f'r.{a}.{typ}.{b}', 'type': typ, 'a': a, 'b': b, 'depth': 'core', 'fact': f'f.{MID}.{short(a)}.function'})
    by_id = {c['id']: c for c in cards}
    for a, b, k, vi_, en_, src in D.BORDERS:
        if a not in seen:
            continue
        f = fact(f'f.{MID}.{short(a)}.next_to_{k}', a, 'relation', vi_, en_, list(src))
        relations.append({'id': f'r.{a}.borders.{b}', 'type': 'borders', 'a': a, 'b': b, 'depth': 'core', 'fact': f['id']})
        by_id[a]['text']['extra'].append(line(f))
    for low, up in D.CONTINUES:          # said from the lower piece (the thorax's member holds the row)
        if low in seen:
            relations.append({'id': f'r.{low}.continuation_of.{up}', 'type': 'continuation_of', 'a': low, 'b': up, 'depth': 'core',
                              'fact': f'f.{MID}.{short(low)}.function'})
            if up not in seen:            # the piece in the other member: known here by name only
                vi, alt, en, alt_en, la = D.NAMES[up]
                entities.append({'id': up, 'layer': 'organ', 'names': {'vi': vi, 'en': en}, 'vi_status': 'checked'})

    for a, typ, b, fid in D.RELATED:     # what the facts above and the landmarks' facts already say about another part
        if a in seen:
            relations.append({'id': f'r.{a}.{typ}.{b}', 'type': typ, 'a': a, 'b': b, 'depth': 'core', 'fact': fid})

    # the textbook headings' cards
    every = {g[0]: g for g in D.GROUPS}

    def leaves(x):
        return [x] if x not in every else [e for c in every[x][4] for e in leaves(c)]
    groups = {gid: g for gid, g in every.items() if set(leaves(gid)) <= set(names)}
    for gid, gvi, gen, gla, members in groups.values():
        vi_, en_, src, depth = D.GROUP_FACTS[gid]
        f = fact(f'f.{MID}.{gid}', gid, 'identity', vi_, en_, src, depth)
        cards.append({'id': gid, 'type': 'group', 'names': {'vi': cap(gvi), 'vi_alt': [], 'en': cap(gen), 'vi_draft': False},
                      'home': P['region_node'][0], 'also': [], 'text': {'core': [line(f)], 'extra': []}})

    # the landmarks' lines (their cards come from tools/organs/landmarks.py, which reads these facts)
    for row in rows:
        if not LF.LINES.get(row[0]):
            problems.append(f'{row[0]}: a landmark without a line')
        for i, (vi_, en_, src, depth) in enumerate(LF.LINES.get(row[0], [])):
            fact(f'f.{row[0]}.{"identity" if not i else "more" if i == 1 else f"more{i}"}', row[0], 'relation' if i else 'identity', vi_, en_, src, depth)

    only = {f['id']: f['langs'] for f in facts if 'langs' in f}
    for r in relations:                                                          # (what one language alone says is a row of that language)
        if r['fact'] in only:
            r['langs'] = only[r['fact']]

    # ---------------------------------------------------------------- models
    lv = report['levels']
    manifest = {
        'version': 2, 'units': 'm', 'up': 'Y', 'section': MID, 'body': 'm', 'data_version': '2026-12-22.1',
        'orientation': bone_man['orientation'], 'bbox': lv['full']['bbox'],
        'levels': {k: {kk: v[kk] for kk in ('file', 'triangles', 'vertices', 'bytes', 'bbox')} for k, v in lv.items()},
        'classes': {layer + '_system': system},
        'parts': parts, 'vertex_data': report.get('vertex_data'),
        'licence': LICENCE,
        'source': report.get('source'),
        'landmarks': {'file': f'models/{MID}/landmarks.json', 'count': 0},
    }
    old_man = read(f'models/{MID}/manifest.json') if exists(f'models/{MID}/manifest.json') else {}
    if old_man.get('landmarks', {}).get('count') and exists(f'models/{MID}/landmarks.json'):
        manifest['landmarks']['count'] = old_man['landmarks']['count']
    write(f'models/{MID}/manifest.json', manifest)
    palette_file = next(f for f in ('models/thorax/landmark_regions.json', 'models/thorax/landmark_regions_full.json') if exists(f))
    for fn, empty in (('landmarks.json', {'version': 1, 'section': MID, 'units': 'm', 'frame': 'manifest', 'landmarks': []}),
                      ('landmark_regions.json', {'version': 1, 'section': MID, 'palette': read(palette_file)['palette'], 'marks': {}}),
                      ('typical_area_patches.json', {'version': 1, 'section': MID, 'rings': 4, 'segs': 32,
                                                     'about': 'none (every organ landmark is a painted area of the organ)', 'marks': {}})):
        if not exists(f'models/{MID}/{fn}'):
            write(f'models/{MID}/{fn}', empty, True)

    # ---------------------------------------------------------------- tree, pack, registry
    def node(x, under):
        langs = LISTED.get((under, x))
        if x not in groups:
            return {'part': x, 'langs': langs} if langs else x
        g = groups[x]
        return {'kind': 'group', 'id': x, 'label': {'vi': cap(g[1]), 'en': cap(g[2])}, **({'langs': langs} if langs else {}), 'children': [node(c, x) for c in g[4]]}

    def listed(x, under, lang):
        if lang not in LISTED.get((under, x), ('vi', 'en')):
            return []
        return [x] if x not in every else [e for c in every[x][4] for e in listed(c, x, lang)]
    for lang in ('vi', 'en'):
        placed = [e for x in D.TOP[MID] for e in listed(x, MID, lang)]
        problems += [f'{eid}: listed {placed.count(eid)} times in the tree ({lang})' for eid in seen if placed.count(eid) != 1]
    tree = {'version': 2, 'section': {'id': MID}, 'label': M['label'],
            'nodes': [{'kind': 'region', 'id': P['region_node'][0], 'label': P['region_node'][1],
                       'children': [{'kind': 'layer', 'layer': layer, 'children': [node(x, MID) for x in D.TOP[MID]]}]}]}
    C = f'content/{MID}/'
    old_cards = read(C + 'cards.json')['cards'] if exists(C + 'cards.json') else []
    keep = [c for c in old_cards if c.get('source') and c['id'] not in {x['id'] for x in cards}]   # landmark cards from the landmark tool
    write(C + 'tree.json', tree)
    write(C + 'cards.json', {'version': 1, 'cards': cards + keep})
    said_in_english.update(EN.add(facts))
    write(C + 'facts.json', {'version': 1, 'facts': facts})
    tips = {'version': 1, 'about': f'Memory tips for the {M["label"]["en"].lower()}. A tip needs a real source; where none was found the sources searched are listed under "checked".',
            'parts': {}, 'checked': {}}
    real = D.tips(MID, {f['id'] for f in facts}) if hasattr(D, 'tips') else {}
    for c in cards:
        if c['type'] != 'organ':
            continue
        if c['id'] in real:
            tips['parts'][c['id']] = {'names': {'vi': c['names']['vi'], 'vi_alt': c['names']['vi_alt'], 'en': c['names']['en']}, 'no_rule_line': False, 'tips': real[c['id']]}
        else:
            tips['checked'][c['id']] = list(dict.fromkeys([x['ref'] for f in facts if f['about'] == c['id'] for x in f['sources']] + D.TIPS_CHECKED))
    write(C + 'tips.json', tips)
    if not exists(C + 'questions.json'):
        write(C + 'questions.json', {'version': 1, 'item_names': {}, 'questions': []})
    write(C + 'entities.json', {'version': 1, 'pack': MID, 'about': f'The {M["label"]["en"].lower()} (tools/organs/build_content.py {MID}).', 'entities': entities})
    write(C + 'relations.json', {'version': 1, 'pack': MID,
                                 'about': 'organ -> organ, bone or muscle (branch_of, ventilates: the bronchial tree; continuation_of: the two pieces of a tube split at the neck border; opens_into, covers, passes_through, borders); facts in facts.json',
                                 'relations': relations, 'notes': []})
    write(C + 'pack.json', {'version': 1, 'id': MID, 'section': MID, 'label': tree['label'],
                            'files': {k: k + '.json' for k in ('tree', 'cards', 'facts', 'tips', 'questions', 'entities', 'relations')},
                            'features': {'relations': True},
                            'models': {'manifest': f'models/{MID}/manifest.json', 'landmarks': f'models/{MID}/landmarks.json', 'regions': f'models/{MID}/landmark_regions.json'},
                            'vi_draft': False})
    write(f'content/{MID}_spread.json', {'views': [], 'midline': {}, 'groups': [], 'units': [], 'rules': {}})

    packs, put = shared('content/packs.json')
    if not any(p['id'] == MID for p in packs['packs']):
        packs['packs'].append({'id': MID, 'url': f'content/{MID}/pack.json'})
    put(packs)

    for page in ('index.html', 'test.html'):
        p = os.path.join(ROOT, page)
        s = open(p, encoding='utf-8').read()
        m = re.search(r'var REG = (\{.*?\}); // registry', s)
        if not m: continue
        reg = json.loads(m.group(1))
        member = {'id': MID, 'status': 'member', 'group': P['group'], 'layers': [layer], 'pack': f'content/{MID}/pack.json',
                  'manifest': f'models/{MID}/manifest.json', 'levels': f'models/{MID}/organs_{{level}}.glb',
                  'read': ['tree', 'tips', 'cards', 'facts', 'questions'], 'spread': True, 'landmarks': True, 'layer_of': [P['bone_region']]}
        old = next((r for r in reg['regions'] if r['id'] == MID), None)
        if old == member:
            print(page, MID, 'registry unchanged')
            continue
        regions = [r for r in reg['regions'] if r['id'] != MID]
        before = [m for m in PLACE if PLACE[m] == PLACE[MID]]
        before = before[:before.index(MID)] + getattr(D, 'BEFORE', ['heart_vessels'] if MID != 'thorax_heart' else [])      # (in the order of the layers)
        after = [i for i, r in enumerate(regions) if r['id'] in (*P['after'], *before)]
        at = max(after) + 1
        reg['regions'] = regions[:at] + [member] + regions[at:]
        s = s[:m.start(1)] + json.dumps(reg, ensure_ascii=False, separators=(',', ':')) + s[m.end(1):]
        open(p, 'w', encoding='utf-8').write(s)
        print(page, MID, 'registry ok')

    # the textbook gate: which region this layer belongs to and its exact parts
    TBK, put = shared('content/textbook_regions.json')
    TBK['members'][MID] = {'region': P['bone_region'], 'layer': layer, 'textbook': M['textbook'], 'parts': sorted(seen)}
    put(TBK)

    # sources
    S, put = shared('content/sources.json')
    have = {x['id'] for x in S['sources']}
    used = {x['ref'] for f in facts for x in f['sources']} | {x['ref'] for t in tips['parts'].values() for tip in t['tips'] for x in tip['origin']['sources']}
    for s in D.SOURCES + LF.SOURCES + EN.SOURCES:
        if s['id'] in used and s['id'] not in have:
            S['sources'].append({'id': s['id'], 'title': s['title'], 'publisher': s['publisher'], 'url': s['url'],
                                 'licence': s.get('licence') or ('CC BY-SA 4.0' if s['publisher'] == 'wikipedia' else 'not stated; read and cite only'),
                                 'use': 'cite', 'lang': s.get('lang', 'en')})
    missing = sorted(used - {x['id'] for x in S['sources']})
    if missing:
        problems.append('sources not in content/sources.json: ' + ', '.join(missing))
    put(S)

    # content/index.json (tools/latin_names reads it), alternates, Latin
    I, put = shared('content/index.json')
    for e in entities:
        if e['id'] in seen:
            I['entities'][e['id']] = {'pack': MID, 'layer': 'organ', 'vi': e['names']['vi'], 'en': e['names']['en'], 'in3d': True}
    for cid, on, vi, alt, en, alt_en, la, *_ in rows:                      # the landmarks have Latin names and "còn gọi" too
        I['entities'][cid] = {'pack': MID, 'layer': 'organ', 'vi': vi, 'en': en, 'in3d': True, 'part': entity_of(on if isinstance(on, str) else on[0]), 'region': True}
    put(I)
    have = {f['id'] for f in facts}
    for r in relations:                                                          # (both ends known by name, the fact one of ours)
        problems += [f'{r["id"]}: {x} is not in content/index.json' for x in (r['a'], r['b']) if x not in I['entities']]
        if r['fact'] not in have:
            problems.append(f'{r["id"]}: no fact {r["fact"]}')
    A, put = shared('content/alt_names.json')
    for eid, alt, alt_en in [(e, v[1], v[3]) for e, v in names.items()] + [(r[0], r[3], r[5]) for r in rows]:
        row = {**A['names'].get(eid, {}), **({'vi': alt} if alt else {}), **({'en': alt_en} if alt_en else {})}
        if row: A['names'][eid] = row
    put(A)
    man_la = read('tools/latin_names/manual.json')
    for eid, (vi, alt, en, alt_en, la) in names.items():
        man_la[eid] = as_ta(la)
    for gid, gvi, gen, gla, members in groups.values():
        man_la[gid] = as_ta(gla)
    for row in rows:
        man_la[row[0]] = as_ta(row[6])
    write_manual('tools/latin_names/manual.json', dict(sorted(man_la.items())))
    print(MID, 'parts', len(parts), '| facts', len(facts), '| relations', len(relations), '| cards', len(cards))
    return problems


RT, put_rt = shared('content/relation_types.json')
for k, v in ORGAN_TYPES.items():
    old = RT['types'].get(k, {})
    RT['types'][k] = {**v, **old, 'a': sorted(set(old.get('a', [])) | set(v['a']), key=(old.get('a', []) + v['a']).index),
                      'b': sorted(set(old.get('b', [])) | set(v['b']), key=(old.get('b', []) + v['b']).index)}
put_rt(RT)
said_in_english = set()
problems = [p for mid in MIDS for p in build(mid)]
if set(MIDS) == set(D.MEMBERS):
    problems += [f'english.py: no fact answers to {k}' for k in EN.ALSO if k not in said_in_english]
if problems:
    print('PROBLEMS')
    print('\n'.join('  ' + p for p in problems))
    sys.exit(1)
