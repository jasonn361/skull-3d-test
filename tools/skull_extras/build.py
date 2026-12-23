"""Skull extras (2026-12-17; brief 10 rest list): skull landmarks that were planned but never built, drawn on the
skull's own meshes and added to the skull's content. Idempotent: removes and re-adds only its own items.

    python3 tools/skull_extras/build.py && python3 tools/skull_questions/build.py

Batches: one module pair per bone group (items_<batch>.py: where on the mesh; content_<batch>.py: names, facts).
Paired items on a midline part (the mandible) paint both sides in one mark, with a name spot on each side."""
import json, os, sys, importlib
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sk import ROOT, LEVELS, load, region_from_field, region_area_mm2, r5, unit  # noqa: E402
import paint  # noqa: E402

BATCHES = ['mandible', 'face', 'base', 'fossa', 'orbit', 'canal', 'alveoli']
# made once, then dropped: hypophysial fossa = the live card sphenoid_bone.sella_turcica (same VI name)
DROPPED = {'sphenoid_bone.hypophysial_fossa'}
LABEL = 'made by tools/skull_extras/build.py'
# drawing order (z, higher on top) and kind of mark (k: 4 spot, 3 line, 0 area wash) per landmark kind
ZK = {'area': (-0.62, 1), 'point': (-0.42, 4), 'line': (-0.05, 3)}
COLOURS = [1, 2, 3, 4, 5, 6, 7, 8, 9, 11]


def path(p):
    return os.path.join(ROOT, p)


def read(p):
    return json.load(open(path(p), encoding='utf-8'))


def write(obj, p, spaced=False):
    with open(path(p), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(', ', ': ') if spaced else (',', ':'))
        f.write('\n')


def write_landmarks(L, p):
    head = {k: v for k, v in L.items() if k != 'landmarks'}
    txt = json.dumps(head, ensure_ascii=False, indent=2)[:-2] + ',\n  "landmarks": [\n'
    rows = [json.dumps(l, ensure_ascii=False) for l in L['landmarks']]
    txt += ',\n'.join('    ' + r for r in rows) + '\n  ]\n}\n'
    open(path(p), 'w', encoding='utf-8').write(txt)


def gather():
    shapes, content, sources, region = {}, {}, [], {}
    for b in BATCHES:
        shapes.update(importlib.import_module(f'items_{b}').shapes())
        c = importlib.import_module(f'content_{b}')
        content.update(c.ITEMS)
        sources += c.SOURCES
        region.update(c.REGION)
    assert set(shapes) == set(content), set(shapes) ^ set(content)
    return shapes, content, sources, region


def main():
    M = load()
    shapes, content, sources, region = gather()
    ids = set(shapes)
    rm = ids | DROPPED
    L = read('models/skull/landmarks.json')
    R = {lv: read(f'models/skull/landmark_regions_{lv}.json') for lv in LEVELS}
    old = [l for l in L['landmarks'] if l['card'] not in rm]
    new = []
    grown = []
    made = set()
    for i, (cid, spec) in enumerate(sorted(shapes.items())):
        kind = spec['kind']
        z, k = ZK[kind]
        k = spec.get('k', k)   # a wide area (a fossa over several bones) is a zone: a wash under the others
        z = round(z + 0.001 * i, 4)
        parts = paint.pieces(spec)
        for part, s in parts:
            eid = cid if len(parts) == 1 else f'{cid}@{part}'
            anchors = paint.anchors(s)
            mark = {'z': z, 'k': k, 'a': [[*r5(p), *[round(float(x), 3) for x in unit(n)]] for p, n in anchors], 'c': COLOURS[i % len(COLOURS)]}
            mark['mm2'] = int(round(paint.expected_mm2(s)))
            for lv in LEVELS:
                if 'band' in s:
                    # a notch or a ridge: drawn as a line on that level's surface (as the skull's other drawn lines)
                    reg = paint.drawn(s, lv)
                else:
                    # painted; on a level with too few vertices there the shape grows (by whole triangles) until it
                    # covers at least 0.6 of its own area, as the skull's other painted points do
                    f = paint.field(s, lv)
                    for grow in np.arange(0, 0.0035, 0.0005):
                        g = np.where(f < 0.0039, f - grow, f)
                        reg = region_from_field(M[lv][part], g, soft_mm=3.0)
                        if reg and region_area_mm2(M[lv][part], g) >= 0.6 * mark['mm2']:
                            break
                    if grow > 0:
                        grown.append(f'{eid}:{lv}+{grow * 1000:.1f}mm')
                assert reg, (eid, lv)
                if 'tube' in s:   # a canal inside the bone: its true course, drawn as a tube seen through the bone
                    reg = {**reg, 'tube': [[round(float(x), 5) for p in line for x in p] for line in s['tube']], 'r': s.get('tube_r', 1.0)}
                R[lv]['marks'][eid] = {**mark, lv: reg}
            p, n = anchors[0]
            n = s.get('view', n)  # the side the camera looks from when it is selected
            new.append({'id': eid, 'card': cid, 'part': part, 'kind': kind, 'pos': 'G', 'source_label': LABEL,
                        'p': r5(p), 'n': [round(float(x), 3) for x in unit(n)], 'raw_gap_mm': 0.0, 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}, **({'region': 'line'} if 'band' in s else {})})
            made.add(eid)
    for lv in LEVELS:
        for k in list(R[lv]['marks']):
            if k.split('@')[0] in rm and k not in made:
                del R[lv]['marks'][k]
    # the skull's own entries first, then the teeth (as before)
    cut = next(i for i, l in enumerate(old) if l['part'].startswith('tooth_'))
    L['landmarks'] = old[:cut] + new + old[cut:]
    write_landmarks(L, 'models/skull/landmarks.json')
    for lv in LEVELS:
        write(R[lv], f'models/skull/landmark_regions_{lv}.json')

    # content
    src = read('content/sources.json')
    have = {s['id'] for s in src['sources']}
    src['sources'] += [s for s in sources if s['id'] not in have]
    write(src, 'content/sources.json', spaced=True)
    known = {s['id']: s for s in src['sources']}
    F = read('content/skull/facts.json')
    C = read('content/skull/cards.json')
    E = read('content/skull/entities.json')
    I = read('content/index.json')
    A = read('content/alt_names.json')
    F['facts'] = [f for f in F['facts'] if f['about'] not in rm or not f['id'].startswith('f.x.')]
    C['cards'] = [c for c in C['cards'] if c['id'] not in rm]
    ent = {e['id']: e for e in E['entities']}
    for cid, (depth, names, facts) in content.items():
        part = shapes[cid]['part']
        fids = []
        for kind, vi, en, refs in facts:
            pubs = {known[r]['publisher'] for r in refs}
            assert len(pubs) >= 2, (cid, kind, 'needs two independent publishers')
            fid = f'f.x.{cid}.{kind}'
            fids.append((fid, vi, en))
            F['facts'].append({'id': fid, 'about': cid, 'kind': kind, 'text': {'vi': vi, 'en': en}, 'depth': depth,
                               'status': 'cross_checked', 'sources': [{'ref': r} for r in refs], 'neighbours': []})
        C['cards'].append({'id': cid, 'type': 'landmark', 'part': base_of(part),
                           'kind': shapes[cid]['kind'], 'depth': depth, 'regions': [r for r in [region[base_of(part)]] if r],
                           'names': names, 'text': {'core': [{'vi': vi, 'en': en, 'facts_in_text': [fid]} for fid, vi, en in fids], 'extra': []},
                           'facts': [f[0] for f in fids], 'contains': []})
        e = ent.get(cid)
        if e is None:
            E['entities'].append({'id': cid, 'layer': 'bone', 'part': base_of(part), 'names': {'vi': names['vi'], 'vi_alt': names['vi_alt'], 'en': names['en']},
                                  'vi_status': 'draft' if names.get('vi_draft') else 'checked'})
        I['entities'][cid] = {'pack': 'skull', 'layer': I['entities'].get(cid, {}).get('layer', 'bone'), 'vi': names['vi'], 'en': names['en'], 'in3d': True, 'part': base_of(part), 'region': True}
        if names['vi_alt']:
            A['names'].setdefault(cid, {})['vi'] = list(names['vi_alt'])
    for cid in DROPPED:   # made by an earlier run, then dropped (a duplicate of a live card)
        E['entities'] = [e for e in E['entities'] if e['id'] != cid]
        I['entities'].pop(cid, None)
        A['names'].pop(cid, None)
    write(F, 'content/skull/facts.json')
    write(C, 'content/skull/cards.json')
    write(E, 'content/skull/entities.json')
    write(I, 'content/index.json', spaced=True)
    write(A, 'content/alt_names.json', spaced=True)
    print('grown:', ', '.join(grown))
    print('skull extras:', len(new), 'landmarks;', ', '.join(f"{l['id']} {R['full']['marks'][l['id']]['mm2']} mm2" for l in new))


def base_of(part):
    """the card's part: a paired bone's card names the bone (temporal_bone_r -> temporal_bone)"""
    return part[:-2] if part.endswith(('_r', '_l')) else part


if __name__ == '__main__':
    main()
