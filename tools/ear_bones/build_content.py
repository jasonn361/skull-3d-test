"""The app's files of the member region ear_bones, from data.py and models/ear_bones/build_report.json.

    python3 tools/ear_bones/build_content.py

Writes  models/ear_bones/manifest.json (+ empty landmark files the first time: landmarks.py owns them)
        content/ear_bones/{pack,tree,cards,facts,tips,entities,relations,questions}.json, content/ear_bones_spread.json
and adds the region to content/{packs,sources,index,alt_names,textbook_regions}.json, tools/latin_names/manual.json
and the registry (index.html, test.html).
Stops (exit 1) when a fact has fewer than two sources, or a source or a card it names does not exist. Idempotent.
Order: README.md."""
import hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import data as D  # noqa: E402

MID, C = D.MEMBER, f'content/{D.MEMBER}/'
THINGS = {**D.BONES, **D.LANDMARKS, **D.JOINTS, **D.GROUPS}
LM_SOURCES = [D.VTT, D.YHN, D.TA]


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def write(p, data):
    """A new file: indent 1. A shared file keeps the layout it has, so a diff shows only what changed."""
    full = os.path.join(ROOT, p)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    kw, nl = {'indent': 1}, '\n'
    if os.path.exists(full):
        old = open(full, encoding='utf-8').read()
        if old.count('\n') <= 1:
            kw = {'separators': (',', ':')} if old[:40].replace(' ', '') == old[:40] else {}
        nl = '\n' if old.endswith('\n') else ''
    with open(full, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, **kw)
        f.write(nl)


def cap(s):
    return s[:1].upper() + s[1:]


def names(d):
    return {'vi': d['vi'], 'vi_alt': list(d.get('alt_vi', [])), 'en': d['en']}


def main():
    problems = []
    S = read('content/sources.json')
    have = {s['id'] for s in S['sources']}
    for sid, title, pub, url, lang, lic in D.SOURCES:
        if sid not in have:
            S['sources'].append({'id': sid, 'title': title, 'publisher': pub, 'url': url, 'licence': lic, 'use': 'adapt' if pub == 'wikipedia' else 'cite', 'lang': lang})
            have.add(sid)

    def refs(ids, what, least=2):
        problems.extend(f'{what}: unknown source {r}' for r in ids if r not in have)
        if len(set(ids)) < least:
            problems.append(f'{what}: {len(set(ids))} source(s), needs {least}')
        return [{'ref': r} for r in ids]

    index = read('content/index.json')
    known = {k for k, v in index['entities'].items() if v.get('pack') != MID} | set(THINGS)

    def need(cid, what):
        if cid not in known:
            problems.append(f'{what}: {cid} is not a card')

    # ---- facts and the lines of the cards
    facts, lines = [], {}
    for cid, d in THINGS.items():
        core, extra = [], []
        for key, kind, depth, vi, en, src in d['facts']:
            fid = f'f.{cid}.{key}'
            facts.append({'id': fid, 'about': cid, 'kind': kind, 'text': {'vi': vi, 'en': en}, 'depth': depth, 'status': 'cross_checked',
                          'sources': refs(src, fid), 'neighbours': []})
            (core if depth == 'core' else extra).append({'vi': vi, 'en': en, 'facts_in_text': [fid]})
        lines[cid] = (core, extra, [f'f.{cid}.{r[0]}' for r in d['facts']])
    fact = {f['id']: f for f in facts}

    # ---- cards, entities, index, Latin, other names
    cards, ents, idx, latin, alt = [], [], {}, {}, {}
    lm_file = f'models/{MID}/landmarks.json'
    painted = {l['card']: l['kind'] for l in read(lm_file)['landmarks']} if os.path.exists(os.path.join(ROOT, lm_file)) else {}
    for cid, d in THINGS.items():
        core, extra, fids = lines[cid]
        nm = {**names(d), 'vi_draft': False}
        if d.get('la'):
            nm['la'] = d['la']
        latin[cid] = d.get('la')
        if d.get('alt_vi') or d.get('alt_en'):
            alt[cid] = {k: v for k, v in (('vi', d.get('alt_vi')), ('en', d.get('alt_en'))) if v}
        text = {'core': core, 'extra': extra}
        if cid in D.BONES:
            cards.append({'id': cid, 'type': 'bone', 'names': nm, 'home': 'ear', 'also': [], 'text': text, 'facts': fids})
            idx[cid] = {'pack': MID, 'layer': 'bone', 'vi': d['vi'], 'en': d['en'], 'in3d': True}
        elif cid in D.GROUPS:
            if cid == 'auditory_ossicles':
                text['extra'] = extra + [dict(D.MODEL_NOTE)]
            cards.append({'id': cid, 'type': 'group', 'names': nm, 'home': 'ear', 'also': [], 'text': text, 'facts': fids})
            idx[cid] = {'pack': MID, 'layer': 'bone', 'vi': d['vi'], 'en': d['en'], 'in3d': False, 'group': True}
        else:
            joint = cid in D.JOINTS
            part = d['part'] if joint else cid.split('.')[0]
            if cid in painted:                       # (a card without its place on the model is never shown)
                cards.append({'id': cid, 'type': 'landmark', 'part': part, 'kind': painted[cid], 'depth': d.get('depth', 'core'), 'regions': ['ear'],
                              'names': nm, 'text': text, 'facts': fids, 'sources': refs(LM_SOURCES, cid, 1)})
                idx[cid] = {'pack': MID, 'layer': 'joint' if joint else 'bone', 'vi': d['vi'], 'en': d['en'], 'in3d': True, 'region': True,
                            **({} if joint else {'part': part})}
            elif painted:
                problems.append(f'{cid} is not painted on the model')
        ents.append({'id': cid, 'layer': 'joint' if cid in D.JOINTS else 'bone', **({'kind': d['kind']} if cid in D.JOINTS else {}),
                     **({'part': cid.split('.')[0]} if cid in D.LANDMARKS else {}), 'names': names(d), 'vi_status': 'checked'})

    # ---- relations: each joint on both of its ends, the bones' own rows too
    rels = []

    def row(kind, a, b, f, depth='core', **more):
        need(a, 'relation'); need(b, 'relation')
        rels.append({'id': f'r.{a}.{kind}.{b}', 'type': kind, 'a': a, 'b': b, **more, 'text': f['text'], 'depth': depth, 'status': 'cross_checked', 'sources': f['sources']})
    for jid, j in D.JOINTS.items():
        for end in j['ends']:
            row('articulates_at', end, jid, fact[f'f.{jid}.identity'])

    for m, d in D.MUSCLES.items():
        known.add(m)
        ents.append({'id': m, 'layer': 'muscle', 'names': names(d), 'vi_status': 'checked'})
        row('insertion', m, d['to'], fact[d['fact']]); row('innervated_by', m, d['nerve'], fact[d['fact']])

    # ---- tips
    tips = {}
    for cid, t in D.TIPS.items():
        tips[cid] = {'names': names(D.BONES[cid]), 'no_rule_line': False, 'tips': [{
            'id': f'{cid}.t1', 'subject': cid, 'kind': 'name', 'rating': 'clean', 'langs': ['vi', 'en'],
            'origin': {'type': 'name-meaning', 'label': 'Nghĩa của tên', 'sources': refs(t['sources'], f'tip {cid}'), 'wording_copied': False},
            'text': {'vi': t['vi'], 'en': t['en']}, 'why': {'vi': t['why_vi'], 'en': t['why_en']},
            'refers_to': [f'f.{cid}.{k}' for k in t['facts']] + [cid], 'checked': {'vi_reader': None, 'status': 'checked'}}]}

    # ---- questions
    def mixed(key, seq):
        return sorted(seq, key=lambda x: hashlib.md5(f'{key}|{x}'.encode()).hexdigest())

    def nm_of(x):
        d = THINGS.get(x) or index['entities'][x]
        return {'vi': d['vi'], 'en': d['en']}
    qs, bones = [], list(D.BONES)
    for b in bones:
        base = {'item': b, 'depth': 'core'}
        qs.append({**base, 'id': f'name_it.identity:{b}', 'kind': 'name_it', 'template': 'identity', 'options': [b] + [x for x in bones if x != b] + ['temporal_bone'], 'facts': []})
        qs.append({**base, 'id': f'point_it.identity:{b}', 'kind': 'point_it', 'template': 'identity', 'facts': []})
    marks = [c for c in list(D.LANDMARKS) + list(D.JOINTS) if c in painted]
    for m in marks:
        d = THINGS[m]
        base = {'item': m, 'depth': d.get('depth', 'core')}
        bone = d.get('part') or m.split('.')[0]
        # wrong choices: the same bone's other places, then the other bones'; never a joint beside the end it lies on
        near = D.JOINTS[m]['ends'] if m in D.JOINTS else [j for j, v in D.JOINTS.items() if m in v['ends']]
        rest = [x for x in marks if x != m and x not in near]
        same = mixed(m, [x for x in rest if x in D.LANDMARKS and x.startswith(bone + '.')])
        opts = (same + mixed(m, [x for x in rest if x not in same and x in D.LANDMARKS]))[:3]
        f0 = lambda x: f"f.{x}.{THINGS[x]['facts'][0][0]}"
        qs.append({**base, 'id': f'point_it.identity:{m}', 'kind': 'point_it', 'template': 'identity', 'facts': []})
        qs.append({**base, 'id': f'mcq.identity:{m}', 'kind': 'mcq', 'template': 'identity',
                   'prompt': {'vi': 'Vùng được tô sáng là chi tiết giải phẫu nào?', 'en': 'Which landmark is in the highlighted area?'},
                   'options': [m] + opts, 'facts': [f0(m)], 'why': {x: f0(x) for x in [m] + opts}})
    for item, fid, vi, en, opts in D.MCQ:
        if item in D.LANDMARKS and item not in painted:
            continue
        for o in opts:
            need(o, f'question {fid}')
        kind = 'articulation' if fact[fid]['kind'] == 'articulation' else 'attachment'
        qs.append({'item': item, 'depth': fact[fid]['depth'], 'id': f'mcq.{kind}:{item}:{fid}', 'kind': 'mcq', 'template': kind, 'fact': fid, 'facts': [fid],
                   'prompt': {'vi': vi, 'en': en}, 'options': opts, 'option_names': {o: nm_of(o) for o in opts}, 'answer': opts[0], 'why': {opts[0]: fid}})
    for item, fid, vi, en, ans in D.FILL:
        if item in D.LANDMARKS and item not in painted:
            continue
        d = THINGS[ans]
        qs.append({'item': item, 'depth': 'core', 'id': f'fill.identity:{item}', 'kind': 'fill', 'template': 'identity', 'fact': fid, 'facts': [fid],
                   'text': {'vi': vi, 'en': en}, 'accept_text': [d['vi'], *d.get('alt_vi', []), d['en'], *d.get('alt_en', [])]})

    if problems:
        print('\n'.join('PROBLEM ' + p for p in problems)); sys.exit(1)

    # ---- the model
    rep, base = read(f'models/{MID}/build_report.json'), read('models/lower_limb/manifest.json')
    parts = [{'id': p['id'], 'class': 'ossicle', 'layer': 'bone', 'side': p['id'][-1].upper(), 'en': cap(D.BONES[p['id'][:-2]]['en']) + (', right' if p['id'].endswith('_r') else ', left'),
              'vi': cap(D.BONES[p['id'][:-2]]['vi']) + (' phải' if p['id'].endswith('_r') else ' trái'), 'color': D.COLOR[p['id'][:-2]], 'material': 'bone', 'close': 0.09,
              'source_object': ', '.join(p['source_objects']), 'triangles': p['triangles'], 'bbox': p['bbox'], 'center': p['center']} for p in rep['parts']]
    if not os.path.exists(os.path.join(ROOT, lm_file)):
        pal = read('models/lower_limb/landmark_regions.json')['palette']
        write(lm_file, {'version': 1, 'section': MID, 'units': 'm', 'frame': 'manifest', 'landmarks': []})
        write(f'models/{MID}/landmark_regions.json', {'version': 1, 'section': MID, 'palette': pal, 'marks': {}})
        write(f'models/{MID}/typical_area_patches.json', {'version': 1, 'section': MID, 'rings': 4, 'segs': 32, 'about': 'none yet', 'marks': {}})
    write(f'models/{MID}/manifest.json', {'version': 2, 'units': 'm', 'up': 'Y', 'section': MID, 'body': 'm', 'data_version': '2026-12-22.1', 'orientation': base['orientation'],
          'bbox': rep['levels']['full']['bbox'], 'levels': rep['levels'], 'classes': D.CLASSES, 'parts': parts, 'vertex_data': rep.get('vertex_data'), 'licence': D.LICENCE,
          'source': rep['source'], 'landmarks': {'file': lm_file, 'count': len(read(lm_file)['landmarks'])}})

    # ---- the pack
    label = lambda k: {'vi': cap(D.GROUPS[k]['vi']), 'en': cap(D.GROUPS[k]['en'])}
    tree = {'version': 2, 'section': {'id': MID}, 'label': D.LABEL, 'nodes': [{'kind': 'region', 'id': 'ear', 'label': {'vi': 'Tai', 'en': 'Ear'}, 'children': [
        {'kind': 'layer', 'layer': 'bone', 'children': [{'kind': 'group', 'id': 'middle_ear', 'card': 'middle_ear', 'label': label('middle_ear'), 'children': [
            {'kind': 'group', 'id': 'auditory_ossicles', 'card': 'auditory_ossicles', 'label': label('auditory_ossicles'),
             'children': [b + s for b in bones for s in ('_r', '_l')]}]}]}]}]}
    write(C + 'tree.json', tree)
    write(C + 'cards.json', {'version': 1, 'cards': cards})
    write(C + 'facts.json', {'version': 1, 'facts': facts, 'muscles': []})
    write(C + 'tips.json', {'version': 1, 'about': 'what the names mean (tools/ear_bones/data.py)', 'parts': tips, 'checked': {}})
    write(C + 'questions.json', {'version': 1, 'item_names': {}, 'questions': qs})
    write(C + 'entities.json', {'version': 1, 'pack': MID, 'about': 'tools/ear_bones/build_content.py', 'entities': ents})
    write(C + 'relations.json', {'version': 1, 'pack': MID, 'about': 'the joints of the ear bones (their checked facts)', 'relations': rels, 'notes': []})
    write(C + 'pack.json', {'version': 1, 'id': MID, 'section': MID, 'label': D.LABEL, 'files': {k: k + '.json' for k in ('tree', 'cards', 'facts', 'tips', 'questions', 'entities', 'relations')},
                            'features': {'relations': True}, 'models': {'manifest': f'models/{MID}/manifest.json', 'landmarks': lm_file, 'regions': f'models/{MID}/landmark_regions.json'}, 'vi_draft': False})
    write(f'content/{MID}_spread.json', {'views': [], 'midline': {}, 'units': [], 'rules': {},
          # (as a tooth with its jaw: they go where the temporal bone round them goes)
          'groups': [{'base': 'temporal_bone' + x, 'members': [b + x for b in bones]} for x in ('_r', '_l')]})

    # ---- shared lists
    packs = read('content/packs.json')
    if not any(p['id'] == MID for p in packs['packs']):
        packs['packs'].append({'id': MID, 'url': C + 'pack.json'}); write('content/packs.json', packs)
    write('content/sources.json', S)
    index['entities'] = {k: v for k, v in index['entities'].items() if v.get('pack') != MID}
    index['entities'].update(idx); write('content/index.json', index)
    A = read('content/alt_names.json')
    for k, v in alt.items():
        A['names'][k] = v
    write('content/alt_names.json', A)
    T = read('content/textbook_regions.json')
    T['members'][MID] = {'region': D.BASE, 'layer': 'bone', 'textbook': D.TEXTBOOK, 'parts': bones}
    write('content/textbook_regions.json', T)
    man = read('tools/latin_names/manual.json'); man.update(latin)
    with open(os.path.join(ROOT, 'tools/latin_names/manual.json'), 'w', encoding='utf-8') as f:   # (one sorted key per line)
        f.write('{\n' + ',\n'.join(json.dumps(k, ensure_ascii=False) + ': ' + json.dumps(v, ensure_ascii=False) for k, v in sorted(man.items())) + '\n}\n')

    # ---- registry
    for page in ('index.html', 'test.html'):
        p = os.path.join(ROOT, page)
        s = open(p, encoding='utf-8').read()
        mm = re.search(r'var REG = (\{.*?\}); // registry', s)
        if not mm:
            continue
        reg = json.loads(mm.group(1))
        old = next((r for r in reg['regions'] if r['id'] == MID), {})
        entry = {'id': MID, 'status': 'member', 'group': 'head', 'layers': ['bone'], 'pack': C + 'pack.json', 'manifest': f'models/{MID}/manifest.json',
                 'levels': f'models/{MID}/{D.MODEL_STEM}_{{level}}.glb', 'read': ['tree', 'tips', 'cards', 'facts', 'questions'], 'spread': True, 'landmarks': True, 'layer_of': [D.BASE], 'packed': True}
        if 'baked_lines' in old:
            entry['baked_lines'] = old['baked_lines']
        regions = [r for r in reg['regions'] if r['id'] != MID]
        at = next(i for i, r in enumerate(regions) if r['id'] == 'larynx_cartilages')
        reg['regions'] = regions[:at] + [entry] + regions[at:]
        # the skull opened by itself brings them too (js/sections.js sectionFromRegion)
        base = next(r for r in regions if r['id'] == D.BASE)
        base['with'] = [x for x in base.get('with', []) if x != MID] + [MID]
        new = s[:mm.start(1)] + json.dumps(reg, ensure_ascii=False, separators=(',', ':')) + s[mm.end(1):]
        if new != s:
            open(p, 'w', encoding='utf-8').write(new)
    print(MID, 'parts', len(parts), '| cards', len(cards), '| landmarks', len(painted), '| facts', len(facts), '| relations', len(rels), '| questions', len(qs))


if __name__ == '__main__':
    main()
