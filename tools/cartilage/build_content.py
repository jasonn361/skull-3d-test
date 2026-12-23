"""Content of a cartilage member region (thread "Add the missing cartilage", 2026-12-21), from its data file
tools/cartilage/data_<name>.py and the model report tools/muscles wrote (models/<member>/build_report.json).

    python3 tools/cartilage/build_content.py nose          (data_nose.py -> member nose_cartilages)

Writes  models/<member>/manifest.json (+ empty landmark files the first time; tools/cartilage/landmarks.py owns them)
        content/<member>/{pack,tree,cards,facts,tips,entities,relations,subparts}.json (+ questions.json the first time;
        tools/soft_questions owns it), content/<member>_spread.json
and adds the member to content/packs.json, content/sources.json, content/index.json, content/alt_names.json,
content/textbook_regions.json, tools/latin_names/manual.json and the registry (index.html).
Stops (exit 1) when a fact has fewer than two sources, a source id is unknown, a relation names a card that does not
exist, or the model's parts and the data's cards differ. Idempotent. Landmark cards (made by landmarks.py) are kept.
Order: tools/cartilage/README.md.

    python3 tools/cartilage/build_content.py joints_lower_limb   (data_joints_lower_limb.py -> lower_limb_joint_cartilages)

A member of joint-surface cartilage (tools/cartilage/articular.py) differs in four ways, each asked for by its data
file: TREE_JOIN (its tree nodes carry "join": true, js/joined.js lists its parts inside the ligament member's joint
groups), AFTER (its place in the registry: after that member), SHELLS (each model part gets "on": the bone each run of
its points lies on, from models/<member>/shells.json; js/muscle_motion.js turns it with that bone; a part on several
bones also gets "on_lines": the bone each of its listed border lines lies on), NO_LANDMARKS (its
parts are listed in tools/soft_landmarks/attach_extra.json as parts without landmarks, with the reason), and
"bone_facts" on a card (checked facts of the base region's pack shown as extra lines, as the ligament cards do)."""
import importlib.util, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
LM_TAG = 'made by tools/cartilage/landmarks.py'


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def write(p, data, compact=False):
    """Our own files: indent 1 (compact: one line). A shared file keeps the layout it has (one line or indented,
    its separators, its last newline), so a diff shows only what changed."""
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


def cap(s):
    return s[:1].upper() + s[1:]


def bare(pid):
    return pid[:-2] if pid.endswith(('_r', '_l')) else pid


def load(name):
    spec = importlib.util.spec_from_file_location('data_' + name, os.path.join(HERE, f'data_{name}.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def main(name):
    D = load(name)
    MID = D.MEMBER
    problems = []
    report = read(f'models/{MID}/build_report.json')
    shells = read(f'models/{MID}/shells.json') if getattr(D, 'SHELLS', False) else None

    # ---- sources: add the new ones, then every id used must be there
    S = read('content/sources.json')
    have = {s['id'] for s in S['sources']}
    for sid, title, pub, url, lang, lic in D.SOURCES:
        if sid not in have:
            S['sources'].append({'id': sid, 'title': title, 'publisher': pub, 'url': url, 'licence': lic, 'use': 'cite', 'lang': lang})
            have.add(sid)

    def refs(ids, what, least=2):
        ids = list(dict.fromkeys(ids))
        for r in ids:
            if r not in have:
                problems.append(f'{what}: unknown source {r}')
        if len(ids) < least:
            problems.append(f'{what}: {len(ids)} source(s), needs {least}')
        return [{'ref': r} for r in ids]

    # ---- model parts (the manifest) against the data's cards
    parts = []
    for p in report['parts']:
        pid = p['id']
        d = D.PARTS.get(bare(pid))
        if not d:
            problems.append(f'model part {pid} has no card in the data file'); continue
        part = {'id': pid, 'class': D.PART['class'], 'layer': D.PART['layer'],
                'side': 'R' if pid.endswith('_r') else 'L' if pid.endswith('_l') else 'M',
                'en': cap(d['en']), 'vi': cap(d['vi']), 'color': d.get('color', D.PART['color'])}
        if d.get('natural') or D.PART.get('natural'):
            part['natural'] = d.get('natural') or D.PART['natural']
        part.update({'material': D.PART['material'], 'source_object': ', '.join(p['source_objects']),
                     'triangles': p['triangles'], 'bbox': p['bbox'], 'center': p['center']})
        if shells:
            # the bone each run of the part's points lies on, level by level (the points of one bone lie one after the
            # other in the model file): on one bone at every level, only that bone's id
            runs = {lv: shells['levels'][lv]['pieces'][pid] for lv in ('low', 'medium', 'full')}
            for lv, rr in runs.items():
                if sum(n for _, n in rr) != p['vertices'][lv]:
                    problems.append(f'{pid} {lv}: shells.json counts {sum(n for _, n in rr)} points, the model has {p["vertices"][lv]}')
            bones = {b for rr in runs.values() for b, _ in rr}
            if len({sum(n for _, n in rr) for rr in runs.values()}) < len({json.dumps(rr) for rr in runs.values()}):
                problems.append(f'{pid}: two levels have the same number of points but different runs')
            part['on'] = bones.pop() if len(bones) == 1 else runs
            if isinstance(part['on'], dict):
                # (a part on several bones: which bone each of its listed border lines lies on, in their order in
                # models/<member>/baked_lines.json, so each line moves with its own bone)
                part['on_lines'] = shells['lines'][pid]
        parts.append(part)
    modelled = {bare(p['id']) for p in parts}
    for cid in D.PARTS:
        if cid not in modelled:
            problems.append(f'card {cid} has no model part')

    # ---- cards, facts, relations, entities
    C = f'content/{MID}/'
    old_cards = read(C + 'cards.json')['cards'] if os.path.exists(os.path.join(ROOT, C + 'cards.json')) else []
    kept = [c for c in old_cards if c.get('source') == LM_TAG]          # the landmark tool's cards
    known = set()
    for f in os.listdir(os.path.join(ROOT, 'content')):
        if f == MID or not os.path.exists(os.path.join(ROOT, 'content', f, 'cards.json')):
            continue
        known |= {c['id'] for c in read(f'content/{f}/cards.json')['cards']}
        if os.path.exists(os.path.join(ROOT, 'content', f, 'entities.json')):
            known |= {e['id'] for e in read(f'content/{f}/entities.json')['entities']}
    known |= set(D.PARTS) | set(getattr(D, 'LANDMARKS', {}))

    cards, facts, rels, ents, index_add, latin, alt = [], [], [], [], {}, {}, {}
    INDEX_LAYER = getattr(D, 'INDEX_LAYER', D.ENTITY_LAYER)

    def rows_of(cid, rows, object_names):
        core, extra, fids = [], [], []
        for key, kind, depth, vi, en, src in rows:
            fid = f'f.{cid}.{key}'
            fact = {'id': fid, 'about': cid, 'kind': kind, 'text': {'vi': vi, 'en': en}, 'depth': depth, 'status': 'cross_checked',
                    'sources': refs(src, fid), 'neighbours': []}
            if kind == 'attachment':
                fact = {**fact, 'relation': 'attachment', 'object': object_names}
            elif kind == 'function':
                fact = {**fact, 'relation': None, 'object': object_names}
            facts.append(fact)
            (core if depth == 'core' else extra).append({'vi': vi, 'en': en, 'facts_in_text': [fid]})
            fids.append(fid)
        return core, extra, fids

    base_facts = {f['id']: f for f in read(f'content/{D.BASE}/facts.json')['facts']} if any(d.get('bone_facts') for d in D.PARTS.values()) else {}
    for cid, d in D.PARTS.items():
        core, extra, fids = rows_of(cid, d['facts'], {'vi': d['vi'], 'en': d['en']})
        for fid in d.get('bone_facts', []):          # a checked fact of the base region's pack, as an extra line
            f = base_facts.get(fid)
            if not f or f.get('status') != 'cross_checked' or len(f.get('sources', [])) < 2:
                problems.append(f'{cid}: {fid} is not a checked fact of content/{D.BASE}'); continue
            extra.append({'vi': f['text']['vi'], 'en': f['text']['en'], 'facts_in_text': [fid]})
        names = {'vi': d['vi'], 'vi_alt': list(d.get('alt_vi', [])), 'en': d['en'], 'vi_draft': bool(d.get('draft'))}
        if d.get('la'):
            names = {'vi': d['vi'], 'vi_alt': list(d.get('alt_vi', [])), 'en': d['en'], 'la': d['la'], 'vi_draft': bool(d.get('draft'))}
        card = {'id': cid, 'type': D.CARD_TYPE, 'names': names, 'home': D.HOME[cid], 'also': [],
                'text': {'core': core, 'extra': extra}, 'facts': fids}
        if d.get('subtype'):
            card['subtype'] = d['subtype']
        cards.append(card)
        ents.append({'id': cid, 'layer': D.ENTITY_LAYER, 'names': {'vi': d['vi'], 'vi_alt': list(d.get('alt_vi', [])), 'en': d['en']},
                     'vi_status': 'draft' if d.get('draft') else 'checked'})
        index_add[cid] = {'pack': MID, 'layer': INDEX_LAYER, 'vi': d['vi'], 'en': d['en'], 'in3d': True}
        latin[cid] = d.get('la')
        if d.get('alt_vi') or d.get('alt_en'):
            alt[cid] = {k: v for k, v in (('vi', d.get('alt_vi')), ('en', d.get('alt_en'))) if v}
        keys = {k for k, *_ in d['facts']}
        for target, key in d.get('rel', []):
            if target not in known:
                problems.append(f'{cid}: relation target {target} is not a card')
            if key not in keys:
                problems.append(f'{cid}: relation fact {key} is not one of its facts')
            rels.append({'id': f'r.{cid}.{target}', 'type': getattr(D, 'REL_TYPE', 'attaches_to'), 'a': cid, 'b': target, 'depth': 'core', 'fact': f'f.{cid}.{key}'})

    G = getattr(D, 'GROUP', None)
    if G:
        core, extra, fids = rows_of(G['id'], G['facts'], {'vi': G['vi'], 'en': G['en']})
        cards.append({'id': G['id'], 'type': 'group', 'names': {'vi': G['vi'], 'vi_alt': [], 'en': G['en'], 'vi_draft': False},
                      'home': D.HOME[G['id']], 'also': [], 'text': {'core': core, 'extra': extra}, 'facts': fids})
        ents.append({'id': G['id'], 'layer': D.ENTITY_LAYER, 'names': {'vi': G['vi'].lower(), 'vi_alt': [], 'en': G['en'].lower()}, 'vi_status': 'checked'})
        index_add[G['id']] = {'pack': MID, 'layer': INDEX_LAYER, 'vi': G['vi'].lower(), 'en': G['en'].lower(), 'in3d': False, 'group': True}
        latin[G['id']] = G.get('la')
    for lid, l in getattr(D, 'LANDMARKS', {}).items():
        latin[lid] = l.get('la')
        if l.get('alt_vi'):
            alt[lid] = {'vi': l['alt_vi']}
        refs(l['sources'], lid, least=1)

    # ---- tips: from the checked facts; "checked" = the sources looked at where there is none
    tips, checked = {}, {}
    for cid, d in D.PARTS.items():
        t = getattr(D, 'TIPS', {}).get(cid)
        if not t:
            checked[cid] = list(D.TIPS_SEARCHED); continue
        fids = [f'f.{cid}.{k}' for k in t['facts']]
        origin = ({'type': 'name-meaning', 'label': 'Nghĩa của tên'} if t.get('origin') == 'name-meaning'
                  else {'type': 'from-facts', 'label': 'Mẹo nhớ', 'facts': fids})
        tips[cid] = {'names': {'vi': d['vi'], 'vi_alt': list(d.get('alt_vi', [])), 'en': d['en']}, 'no_rule_line': False, 'tips': [{
            'id': f'{cid}.t1', 'subject': cid, 'kind': t.get('kind', 'name'), 'rating': 'clean', 'langs': ['vi', 'en'],
            'origin': {**origin, 'sources': refs(t['sources'], f'tip {cid}'), 'wording_copied': False},
            'text': {'vi': t['vi'], 'en': t['en']}, 'why': {'vi': t['why_vi'], 'en': t['why_en']},
            'refers_to': fids + [cid], 'checked': {'vi_reader': None, 'status': 'checked'}}]}

    # ---- tree
    def kids(children):
        return [c for c in children]
    nodes = []
    join = {'join': True} if getattr(D, 'TREE_JOIN', False) else {}       # (js/joined.js: into the earlier member's nodes)
    for h in D.TREE:
        groups = [{'kind': 'group', 'id': g['id'], 'label': g['label'], **({'card': g['card']} if g.get('card') else {}), **join, 'children': kids(g['children'])}
                  for g in h.get('groups', [])]
        nodes.append({'kind': 'region', 'id': h['id'], 'label': h['label'],
                      'children': [{'kind': 'layer', 'layer': D.TREE_LAYER, **join, 'children': groups + kids(h.get('children', []))}]})
    listed = []
    for h in D.TREE:
        for g in h.get('groups', []):
            listed += g['children']
        listed += h.get('children', [])
    if sorted(listed) != sorted(D.PARTS):
        problems.append(f'tree lists {sorted(listed)}, the cards are {sorted(D.PARTS)}')

    if problems:
        print('\n'.join('PROBLEM ' + p for p in problems)); sys.exit(1)

    # ---- models
    lv = report['levels']
    base_man = read('models/lower_limb/manifest.json')
    old_man = read(f'models/{MID}/manifest.json') if os.path.exists(os.path.join(ROOT, f'models/{MID}/manifest.json')) else {}
    manifest = {'version': 2, 'units': 'm', 'up': 'Y', 'section': MID, 'body': 'm', 'data_version': getattr(D, 'DATA_VERSION', '2026-12-21.1'),
                'orientation': base_man['orientation'], 'bbox': lv['full']['bbox'],
                'levels': {k: {kk: v[kk] for kk in ('file', 'triangles', 'vertices', 'bytes', 'bbox')} for k, v in lv.items()},
                'classes': D.CLASSES, 'parts': parts, 'vertex_data': report.get('vertex_data'), 'licence': base_man['licence'],
                'source': report.get('source'), 'landmarks': old_man.get('landmarks') or {'file': f'models/{MID}/landmarks.json', 'count': 0}}
    write(f'models/{MID}/manifest.json', manifest)
    if not os.path.exists(os.path.join(ROOT, f'models/{MID}/landmarks.json')):
        pal = read('models/lower_limb/landmark_regions.json')['palette']
        write(f'models/{MID}/landmarks.json', {'version': 1, 'section': MID, 'units': 'm', 'frame': 'manifest', 'landmarks': []}, True)
        write(f'models/{MID}/landmark_regions.json', {'version': 1, 'section': MID, 'palette': pal, 'marks': {}}, True)
        write(f'models/{MID}/typical_area_patches.json', {'version': 1, 'section': MID, 'rings': 4, 'segs': 32, 'about': 'none yet', 'marks': {}}, True)

    # ---- the pack
    for c in kept:                                   # landmark cards: names follow the data file
        l = getattr(D, 'LANDMARKS', {}).get(c['id'])
        if l:
            c['names'] = {'vi': l['vi'], 'vi_alt': list(l.get('alt_vi', [])), 'en': l['en'], 'vi_draft': bool(l.get('draft'))}
            c['sources'] = [{'ref': r} for r in l['sources']]
            index_add[c['id']] = {'pack': MID, 'layer': INDEX_LAYER, 'vi': l['vi'], 'en': l['en'], 'in3d': True, 'part': c['part'], 'region': True}
    kept = [c for c in kept if c['id'] in getattr(D, 'LANDMARKS', {})]
    write(C + 'subparts.json', {})
    write(C + 'tree.json', {'version': 2, 'section': {'id': MID}, 'label': D.LABEL, 'nodes': nodes})
    write(C + 'cards.json', {'version': 1, 'cards': cards + kept})
    write(C + 'facts.json', {'version': 1, 'facts': facts, 'muscles': []})
    write(C + 'tips.json', {'version': 1, 'about': f'memory tips made from the checked facts (tools/cartilage/data_{name}.py); "checked": the sources looked at where none was found',
                            'parts': tips, 'checked': checked})
    if not os.path.exists(os.path.join(ROOT, C + 'questions.json')):
        write(C + 'questions.json', {'version': 1, 'item_names': {}, 'questions': []})
    write(C + 'entities.json', {'version': 1, 'pack': MID, 'about': f'{D.LABEL["en"]}: tools/cartilage/build_content.py', 'entities': ents})
    write(C + 'relations.json', {'version': 1, 'pack': MID, 'about': 'what each cartilage is attached to (its checked facts)', 'relations': rels, 'notes': []})
    write(C + 'pack.json', {'version': 1, 'id': MID, 'section': MID, 'label': D.LABEL,
                            'files': {k: k + '.json' for k in ('tree', 'cards', 'facts', 'tips', 'questions', 'entities', 'relations')},
                            'features': {'relations': True},
                            'models': {'manifest': f'models/{MID}/manifest.json', 'landmarks': f'models/{MID}/landmarks.json', 'regions': f'models/{MID}/landmark_regions.json'},
                            'vi_draft': any(d.get('draft') for d in D.PARTS.values())})
    # (the spread: a joint sheet goes with the bones it lies on, by the model list's "on", js/riders.js; nose and ears are pieces
    # of their own)
    write(f'content/{MID}_spread.json', {'views': [], 'midline': {}, 'groups': [], 'units': [], 'rules': {}})

    # ---- shared lists
    packs = read('content/packs.json')
    if not any(p['id'] == MID for p in packs['packs']):
        packs['packs'].append({'id': MID, 'url': f'content/{MID}/pack.json'})
        write('content/packs.json', packs)
    with open(os.path.join(ROOT, 'content/sources.json'), 'w', encoding='utf-8') as f:      # (the file's own layout)
        f.write(json.dumps(S, ensure_ascii=False, indent=1) + '\n')
    I = read('content/index.json')
    I['entities'] = {k: v for k, v in I['entities'].items() if v.get('pack') != MID}
    I['entities'].update(index_add)
    write('content/index.json', I, compact=True)
    A = read('content/alt_names.json')
    for k, v in alt.items():
        A['names'][k] = {**A['names'].get(k, {}), **v}
    write('content/alt_names.json', A)
    T = read('content/textbook_regions.json')
    T['members'][MID] = {'region': D.BASE, 'layer': D.REG_LAYER, 'textbook': D.TEXTBOOK, 'parts': list(D.PARTS)}
    write('content/textbook_regions.json', T)
    if getattr(D, 'NO_LANDMARKS', None):              # parts with no landmark of their own (tools/layer_check.py reads the list)
        AE = read('tools/soft_landmarks/attach_extra.json')
        note = ' A joint-surface cartilage (cart.*, tools/cartilage): [] as well: ' + D.NO_LANDMARKS + '.'
        if note not in AE['_about']:
            AE['_about'] += note
        for cid in D.PARTS:
            AE[cid] = {'attachments': []}
        write('tools/soft_landmarks/attach_extra.json', AE)
    RT = read('content/relation_types.json')         # the closed list: this layer may be the 'a' end of the types we use
    changed = False
    for t in sorted({r['type'] for r in rels}):
        if D.ENTITY_LAYER not in RT['types'][t]['a']:
            RT['types'][t]['a'].append(D.ENTITY_LAYER); changed = True
    if changed:
        write('content/relation_types.json', RT)
    man = read('tools/latin_names/manual.json')
    man.update(latin)
    with open(os.path.join(ROOT, 'tools/latin_names/manual.json'), 'w', encoding='utf-8') as f:   # (one sorted key per line)
        f.write('{\n' + ',\n'.join(json.dumps(k, ensure_ascii=False) + ': ' + json.dumps(v, ensure_ascii=False) for k, v in sorted(man.items())) + '\n}\n')

    # ---- registry (index.html; test.html when it has one)
    for page in ('index.html', 'test.html'):
        p = os.path.join(ROOT, page)
        s = open(p, encoding='utf-8').read()
        mm = re.search(r'var REG = (\{.*?\}); // registry', s)
        if not mm:
            continue
        reg = json.loads(mm.group(1))
        old = next((r for r in reg['regions'] if r['id'] == MID), {})
        entry = {'id': MID, 'status': 'member', 'group': next(r for r in reg['regions'] if r['id'] == D.BASE)['group'], 'layers': [D.REG_LAYER],
                 'pack': f'content/{MID}/pack.json', 'manifest': f'models/{MID}/manifest.json',
                 'levels': f'models/{MID}/{D.MODEL_STEM}_{{level}}.glb', 'read': ['tree', 'tips', 'cards', 'facts', 'questions'],
                 'spread': True, 'landmarks': True, 'layer_of': list(D.LAYER_OF)}
        if os.path.exists(os.path.join(ROOT, f'models/{MID}/{D.MODEL_STEM}_full.mo.glb')):   # (tools/ethmoid_model/make_mo.mjs)
            entry['packed'] = True
        for k in ('motions', 'baked_lines', 'bones_with', 'was'):          # fields other tools add
            if k in old:
                entry[k] = old[k]
        regions = [r for r in reg['regions'] if r['id'] != MID]
        before, after = getattr(D, 'BEFORE', None), getattr(D, 'AFTER', None)
        if before and any(r['id'] == before for r in regions):
            at = next(i for i, r in enumerate(regions) if r['id'] == before)
        elif after and any(r['id'] == after for r in regions):
            at = next(i for i, r in enumerate(regions) if r['id'] == after) + 1
        else:
            at = max(i for i, r in enumerate(regions) if r['id'] == D.BASE or D.BASE in (r.get('layer_of') or [])) + 1
        reg['regions'] = regions[:at] + [entry] + regions[at:]
        if getattr(D, 'WITH_BASE', False):                                 # the region opened by itself brings it too (js/sections.js, "with")
            base = next(r for r in regions if r['id'] == D.BASE)
            if MID not in base.get('with', []):
                base['with'] = base.get('with', []) + [MID]
        new = s[:mm.start(1)] + json.dumps(reg, ensure_ascii=False, separators=(',', ':')) + s[mm.end(1):]
        if new != s:
            open(p, 'w', encoding='utf-8').write(new)
    print(MID, 'parts', len(parts), '| cards', len(cards), '+', len(kept), 'landmark cards | facts', len(facts), '| relations', len(rels), '| tips', len(tips))


if __name__ == '__main__':
    if len(sys.argv) != 2:
        sys.exit('usage: build_content.py <data name>   (tools/cartilage/data_<name>.py)')
    main(sys.argv[1])
