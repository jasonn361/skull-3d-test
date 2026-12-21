"""Split one member region (a layer's pack: content/<id>/, models/<id>/) into several, by the textbook region
each part is taught in (person, 2026-12-19: "follow the textbook"; the trunk muscles had been one set shown
with the spine, the thorax and the pelvis alike). Nothing is rebuilt from the source models: every file is
the old one filtered, so part ids, card ids, facts, landmarks and motions stay exactly as they were (notes,
links and motions keep working). A destination may keep the source's own id (the rest stays where it is).

    python3 tools/regions/split_pack.py SPEC.json      (GT_NODE_MODULES: @gltf-transform/core, for the GLBs)

SPEC: {"src": "trunk_muscles", "dst": {"back_muscles": {"nodes": ["t_back"], "label": {"vi":..,"en":..}}, ...}}
"nodes" are ids of the source tree's top nodes (its textbook regions) or of groups inside them.
Writes content/<dst>/*, content/<dst>_spread.json, models/<dst>/*; fixes content/index.json and packs.json.
The registry entries (index.html) are written by tools/regions/registry.py.
"""
import copy, json, os, shutil, subprocess, sys, tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
LEVELS = ('low', 'medium', 'full')
LM_LAYOUT = {}


def rd(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def wr(p, d, indent=None):
    p = os.path.join(ROOT, p)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8') as f:
        json.dump(d, f, ensure_ascii=False, indent=indent)
        if indent: f.write('\n')


def wr_landmarks(p, d):
    """the soft landmark tool's layout: the header two-space indented, one landmark per line"""
    head = {k: v for k, v in d.items() if k != 'landmarks'}
    lines = ['{'] + ['  %s: %s,' % (json.dumps(k), json.dumps(v, ensure_ascii=False)) for k, v in head.items()]
    rows = ['    ' + json.dumps(x, ensure_ascii=False) for x in d['landmarks']]
    lines.append('  "landmarks": [\n' + ',\n'.join(rows) + '\n  ]')
    lines.append('}')
    with open(os.path.join(ROOT, p), 'w', encoding='utf-8') as f: f.write('\n'.join(lines) + '\n')


def indent_of(p):
    s = open(os.path.join(ROOT, p), encoding='utf-8').read(300)
    return 1 if s.startswith('{\n ') and not s.startswith('{\n  ') else (2 if s.startswith('{\n  ') else None)


def base(pid):
    return pid[:-2] if pid.endswith(('_r', '_l')) else pid


def walk(n, out_parts, out_groups):
    if isinstance(n, str):
        out_parts.add(n)
        return
    if isinstance(n, dict):
        if n.get('kind') == 'group' and n.get('id'): out_groups.add(n['id'])
        if n.get('kind') == 'region' and n.get('id'): out_groups.add(n['id'])
        for c in n.get('children') or []: walk(c, out_parts, out_groups)


def find(nodes, nid):
    for n in nodes:
        if isinstance(n, dict):
            if n.get('id') == nid: return n
            r = find(n.get('children') or [], nid)
            if r: return r
    return None


def prune(nodes, keep_ids):
    """the source tree with only the nodes listed (and their ancestors' shells)"""
    out = []
    for n in nodes:
        if not isinstance(n, dict): continue
        if n.get('id') in keep_ids:
            out.append(copy.deepcopy(n)); continue
        kids = prune(n.get('children') or [], keep_ids)
        if kids:
            m = {k: v for k, v in n.items() if k != 'children'}
            m['children'] = kids
            out.append(m)
    return out


def main(spec_path):
    spec = json.load(open(spec_path, encoding='utf-8'))
    src = spec['src']
    C, M = f'content/{src}', f'models/{src}'
    files = {n: rd(f'{C}/{n}') for n in os.listdir(os.path.join(ROOT, C)) if n.endswith('.json')}
    mfiles = {n: rd(f'{M}/{n}') for n in os.listdir(os.path.join(ROOT, M)) if n.endswith('.json')}
    ind = {n: indent_of(f'{C}/{n}') for n in files}
    mind = {n: indent_of(f'{M}/{n}') for n in mfiles}
    LM_LAYOUT[src] = open(os.path.join(ROOT, M, 'landmarks.json'), encoding='utf-8').read(400).count('\n    {"id"') > 0
    spread = rd(f'content/{src}_spread.json')
    man = mfiles['manifest.json']
    glbs = {lv: man['levels'][lv]['file'] for lv in LEVELS if lv in man['levels']}
    tmp = tempfile.mkdtemp()
    for lv, f in glbs.items(): shutil.copy(os.path.join(ROOT, f), os.path.join(tmp, lv + '.glb'))
    tree = files['tree.json']
    all_parts = {p['id'] for p in man['parts']}
    claimed = {}
    plan = {}
    for dst, d in spec['dst'].items():
        parts, groups = set(), set()
        for nid in d['nodes']:
            n = find(tree['nodes'], nid)
            if n is None: sys.exit(f'{src}: no tree node {nid}')
            walk(n, parts, groups)
        # (a tree may name a part once for both sides: bare id)
        sides = {p for p in all_parts if base(p) in {base(x) for x in parts}}
        parts = sides
        for p in parts:
            if p in claimed: sys.exit(f'{p} in both {claimed[p]} and {dst}')
            claimed[p] = dst
        plan[dst] = (parts, groups)
    left = all_parts - set(claimed)
    if left: sys.exit(f'{src}: parts in no destination: {sorted(left)}')

    index = rd('content/index.json')
    packs = rd('content/packs.json')
    for dst, (parts, groups) in plan.items():
        d = spec['dst'][dst]
        B = {base(p) for p in parts}

        def kept(x):
            if not isinstance(x, str): return False
            if x in parts or x in B or x in groups or x.replace('.', '_') in groups: return True
            return any(x.startswith(b + '.') for b in B)

        Cd, Md = f'content/{dst}', f'models/{dst}'
        out = {}
        t = copy.deepcopy(tree)
        t['section'] = {**t.get('section', {}), 'id': dst}
        t['label'] = d['label']
        t['nodes'] = prune(tree['nodes'], set(d['nodes']))
        out['tree.json'] = t
        cards = [c for c in files['cards.json']['cards'] if kept(c['id'])]
        fids = {f for c in cards for blk in (c.get('text') or {}).values() if isinstance(blk, list) for row in blk if isinstance(row, dict) for f in row.get('facts_in_text') or []}
        out['cards.json'] = {**files['cards.json'], 'cards': cards}
        facts = files['facts.json']
        out['facts.json'] = {**facts, 'facts': [f for f in facts['facts'] if kept(f.get('about')) or f.get('id') in fids],
                             'muscles': [m for m in facts.get('muscles', []) if kept(m if isinstance(m, str) else m.get('id'))]}
        q = files['questions.json']
        out['questions.json'] = {**q, 'questions': [x for x in q['questions'] if kept(x.get('item'))],
                                 'item_names': {k: v for k, v in (q.get('item_names') or {}).items() if kept(k)}}
        r = files['relations.json']
        out['relations.json'] = {**r, 'pack': dst, 'relations': [x for x in r['relations'] if kept(x.get('a'))],
                                 'notes': [x for x in r.get('notes', []) if kept(x.get('a') if isinstance(x, dict) else x)]}
        tp = files['tips.json']
        out['tips.json'] = {**tp, 'parts': {k: v for k, v in tp.get('parts', {}).items() if kept(k)},
                            'checked': {k: v for k, v in tp.get('checked', {}).items() if kept(k)}}
        e = files['entities.json']
        out['entities.json'] = {**e, 'pack': dst, 'entities': [x for x in e['entities'] if kept(x['id'])]}
        if 'subparts.json' in files:
            out['subparts.json'] = {k: v for k, v in files['subparts.json'].items() if kept(k)}
        if 'motions.json' in files:
            mo = files['motions.json']
            out['motions.json'] = {**mo, 'muscles': {k: v for k, v in mo['muscles'].items() if kept(k)},
                                   'labels': {k: v for k, v in mo.get('labels', {}).items() if kept(k)},
                                   'groups': {k: v for k, v in mo.get('groups', {}).items() if k in groups or (v and all(kept(x) for x in v))}}
            for k in mo:
                if k not in out['motions.json']: out['motions.json'][k] = mo[k]
        for n in files:
            if n not in out: out[n] = files[n]
        pk = copy.deepcopy(files['pack.json'])
        pk.update({'id': dst, 'section': dst, 'label': d['label']})
        pk['models'] = {k: v.replace(f'models/{src}/', f'models/{dst}/') for k, v in pk['models'].items()}
        out['pack.json'] = pk
        if dst != src and os.path.isdir(os.path.join(ROOT, Cd)): shutil.rmtree(os.path.join(ROOT, Cd))
        for n, v in out.items(): wr(f'{Cd}/{n}', v, ind.get(n))
        wr(f'content/{dst}_spread.json', spread, 1)
        # models
        lms = mfiles['landmarks.json']
        lm_keep = [x for x in lms['landmarks'] if x.get('part') in parts]
        lm_ids = {x['id'] for x in lm_keep}
        mo = {}
        mo['landmarks.json'] = {**lms, 'section': dst, 'landmarks': lm_keep}
        lr = mfiles['landmark_regions.json']
        mo['landmark_regions.json'] = {**lr, 'section': dst, 'marks': {k: v for k, v in lr['marks'].items() if k in lm_ids}}
        tap = mfiles.get('typical_area_patches.json')
        if tap is not None: mo['typical_area_patches.json'] = {**tap, 'section': dst, 'marks': {k: v for k, v in tap.get('marks', {}).items() if k in lm_ids}}
        br = mfiles.get('build_report.json')
        if br is not None: mo['build_report.json'] = {**br, 'parts': [p for p in br['parts'] if (p.get('id') if isinstance(p, dict) else p) in parts]}
        m2 = copy.deepcopy(man)
        m2['section'] = dst
        m2['parts'] = [p for p in man['parts'] if p['id'] in parts]
        m2['landmarks'] = {'file': f'{Md}/landmarks.json', 'count': len(lm_keep)}
        mins = [min(p['bbox']['min'][i] for p in m2['parts']) for i in range(3)]
        maxs = [max(p['bbox']['max'][i] for p in m2['parts']) for i in range(3)]
        m2['bbox'] = {'min': mins, 'max': maxs}
        os.makedirs(os.path.join(ROOT, Md), exist_ok=True)
        ids_file = os.path.join(tmp, dst + '.ids.json')
        json.dump(sorted(parts), open(ids_file, 'w'))
        for lv, f in glbs.items():
            newf = f.replace(f'models/{src}/', f'models/{dst}/')
            res = subprocess.run(['node', os.path.join(ROOT, 'tools/regions/glb_subset.mjs'), os.path.join(tmp, lv + '.glb'), os.path.join(ROOT, newf), ids_file], capture_output=True, text=True)
            if res.returncode: sys.exit(res.stderr)
            info = json.loads(res.stdout.strip().splitlines()[-1])
            L = m2['levels'][lv]
            L['file'] = newf
            L['bytes'] = info['bytes']
            L['triangles'] = sum(p['triangles'][lv] for p in m2['parts'])
            L['vertices'] = info['vertices']
            L['bbox'] = m2['bbox']
        mo['manifest.json'] = m2
        for n, v in mo.items():
            if n == 'landmarks.json' and LM_LAYOUT.get(src): wr_landmarks(f'{Md}/{n}', v)
            else: wr(f'{Md}/{n}', v, mind.get(n))
        for k, v in index['entities'].items():
            if v.get('pack') == src and kept(k): v['pack'] = dst
        if not any(p['id'] == dst for p in packs['packs']):
            at = next(i for i, p in enumerate(packs['packs']) if p['id'] == src)
            packs['packs'].insert(at + 1, {**packs['packs'][at], 'id': dst, 'url': f'content/{dst}/pack.json'})
        print(dst, len(parts), 'parts', len(cards), 'cards', len(out['questions.json']['questions']), 'questions', len(lm_keep), 'landmarks')
    if src not in spec['dst']:
        packs['packs'] = [p for p in packs['packs'] if p['id'] != src]
        shutil.rmtree(os.path.join(ROOT, C)); shutil.rmtree(os.path.join(ROOT, M))
        os.remove(os.path.join(ROOT, f'content/{src}_spread.json'))
    left = [k for k, v in index['entities'].items() if v.get('pack') == src and src not in spec['dst']]
    if left: sys.exit(f'index entities still in {src}: {left[:5]}')
    wr('content/index.json', index)
    wr('content/packs.json', packs, indent_of('content/packs.json'))


if __name__ == '__main__':
    main(sys.argv[1])
