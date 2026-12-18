"""Landmarks of the soft-tissue layers (person, 2026-12-18: every muscle and ligament gets a "Mốc" tab like the bones;
nothing card-only, everything painted on the model). One general rule for every region and layer, no per-part code:

  muscles    origin   ("nguyên ủy <muscle>")  the muscle's surface where it lies on the bones it arises from
             insertion ("bám tận <muscle>")   the same, on the bones it ends on
             heads     ("đầu trong <muscle>"...) the head's own surface, from the Z-Anatomy object it was made of
                       (content/<region>/subparts.json: {part id: [{id, vi, en, source_object, depth?}]})
  ligaments  one attachment per bone it holds ("chỗ bám <ligament> vào <bone>"): where it lies on that bone

Which bones: (1) the checked relation rows (content/*/relations.json, type origin / insertion, "a" = the muscle);
a row naming a bone landmark (calcaneus.tuberosity) is narrowed to that landmark's own painted area; a group
(phalanges) means its bones; (2) where no row names one end, attach_extra.json (textbook attachments the rows leave out, and the tendon part a
muscle reaches its bone through: {entity: {origin|insertion: [bone, bone landmark or soft part ids]}}); (3) else
Z-Anatomy's collection "2: Muscular insertions" (<muscle>.or / .er patches, data/za_insertions.json: patch -> the
bone it lies on). A muscle more than 20 mm from all of its bones gets no piece there, and the report says so.

Painting: the muscle's vertices within (its closest gap to those bones + 3 mm) of them; 5 or 8 mm where that is under 25 mm2. Fields per level
(full, medium, low; the light models grow a mm at a time when too coarse), stored like the bones' areas
(models/<dir>/landmark_regions.json marks: {t, g, z, k, c, a, mm2}, models/<dir>/landmarks.json records).
A part on the left (_l, a real part) gets the right's cards with ids "<card>@<part>" (js/twins.js).
Cards (type landmark, depth core) go into content/<region>/cards.json with the checked sentences of their rows.

    python3 tools/soft_landmarks/build.py <registry region id> [...]     e.g. lower_limb_muscles lower_limb_ligaments
    WORK=/tmp/muscles_build (the raw.npz + raw_report.json of tools/muscles, for heads) as in tools/muscles/config.py
Idempotent: records and cards it made (source_label / source = TAG) are replaced on every run."""
import json, os, re, sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'pelvis'))
from geom import region_from_field, region_area_mm2, field_of_mark, r5  # noqa: E402

TAG = 'made by tools/soft_landmarks/build.py'
LEVELS = ('full', 'medium', 'low')
GAP_MAX, BANDS, MIN_MM2 = 0.02, (0.003, 0.005, 0.008, 0.012), 25.0
Z, K = 0.7, 2


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def write(obj, p):
    with open(os.path.join(ROOT, p), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))


def write_pretty(obj, p):
    with open(os.path.join(ROOT, p), 'w', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)


def write_landmarks(L, p):
    head = {k: v for k, v in L.items() if k != 'landmarks'}
    lines = ['{'] + [f'  {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)},' for k, v in head.items()] + ['  "landmarks": [']
    rows = [json.dumps(l, ensure_ascii=False) for l in L['landmarks']]
    lines += ['    ' + r + (',' if i < len(rows) - 1 else '') for i, r in enumerate(rows)] + ['  ]', '}']
    with open(os.path.join(ROOT, p), 'w', encoding='utf-8') as f:
        f.write('\n'.join(lines) + '\n')


def registry():
    s = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    return json.loads(re.search(r'var REG = (\{.*?\}); // registry', s).group(1))


REG = {r['id']: r for r in registry()['regions']}


def model_paths(rid):
    """(levels pattern, folder of manifest/landmarks) of a registry region."""
    r = REG[rid]
    levels = r.get('levels') or f'models/{rid}/{rid}_{{level}}.glb'
    man = r.get('manifest') or f'models/{rid}/manifest.json'
    return levels, os.path.dirname(man)


MESH = {}


def meshes(rid, lv):
    key = (rid, lv)
    if key not in MESH:
        pat, _ = model_paths(rid)
        path = os.path.join(ROOT, pat.format(level=lv))
        out = {}
        if os.path.exists(path):
            scene = trimesh.load(path, process=False)
            for name, g in scene.geometry.items():
                out[name] = {'v': np.asarray(g.vertices, dtype=np.float64), 'f': np.asarray(g.faces, dtype=np.int64),
                             'n': np.asarray(g.vertex_normals, dtype=np.float64), 'mesh': g}
        MESH[key] = out
    return MESH[key]


BONE_REGIONS = [k for k, r in REG.items() if (r.get('status') == 'ready' and set(r.get('layers', [])) & {'bone'}
                or r.get('status') == 'member' and 'cartilage' in r.get('layers', []))   # (the larynx cartilages paint like bones)
                and k not in ('bone_tissue',) and not r.get('members')]


def bone_home(part):
    for rid in BONE_REGIONS:
        if part in meshes(rid, 'full'):
            return rid
    return None


# ---------------------------------------------------------------- which bones
def content_id(part):
    return part[:-2] if part.endswith(('_r', '_l')) else part


def bone_index():
    """content id -> bone part ids (both sides), group/tree node id -> content ids under it, and
    Z-Anatomy object name -> bone part id."""
    parts, za = {}, {}
    for rid in BONE_REGIONS:
        _, folder = model_paths(rid)
        mp = os.path.join(ROOT, folder, 'manifest.json') if rid != 'skull' else os.path.join(ROOT, REG[rid]['manifest'])
        if not os.path.exists(mp):
            continue
        for p in read(os.path.relpath(mp, ROOT)).get('parts', []):
            parts.setdefault(content_id(p['id']), set()).add(p['id'])
            if p.get('source_object'):
                za[p['source_object']] = p['id']
    groups = {}

    def walk(node):
        if isinstance(node, str):
            return [node]
        kids = []
        for c in node.get('children', []):
            kids += walk(c)
        if node.get('id'):
            groups[node['id']] = kids
        if node.get('card'):
            groups[node['card']] = kids
        return kids
    for rid in BONE_REGIONS:
        p = os.path.join(ROOT, 'content', rid, 'tree.json')
        if os.path.exists(p):
            for n in read(f'content/{rid}/tree.json').get('nodes', []):
                walk(n)
    return parts, groups, za


PARTS_OF, GROUPS, ZA_BONE = bone_index()


def resolve(b, side, depth=0):
    """A relation's "b" -> [(bone part id, landmark id or None)] on the muscle's side."""
    if depth > 4:
        return []
    cid, mark = (b.split('.', 1)[0], b) if '.' in b and b not in PARTS_OF else (b, None)   # (cartilage.costal_2: a part id with a dot)
    if mark:   # a part id with a dot and a landmark after it (larynx.thyroid_cartilage.superior_horn)
        cid = next((b[:i] for i in [j for j, ch in enumerate(b) if ch == '.'][::-1] if b[:i] in PARTS_OF), cid)
    if cid in PARTS_OF:
        ids = PARTS_OF[cid]
        pick = [p for p in ids if p.endswith('_' + side)] or [p for p in ids if not p.endswith(('_r', '_l'))] or sorted(ids)
        return [(p, mark) for p in pick]
    out = []
    for k in GROUPS.get(b, []):
        out += resolve(k, side, depth + 1)
    if not out:   # a plural name of a set of bones: phalanges -> *phalanx*, metatarsals -> metatarsal_*
        stem = {'phalanges': 'phalanx'}.get(b, b[:-1] if b.endswith('s') else b)
        for cid2 in PARTS_OF:
            if stem in cid2 and not cid2.endswith('_hand') == ('hand' in b):
                out += resolve(cid2, side, depth + 1)
    return out


RELS = {}
for name in sorted(os.listdir(os.path.join(ROOT, 'content'))):
    p = os.path.join(ROOT, 'content', name, 'relations.json')
    if os.path.isfile(p):
        for r in read(f'content/{name}/relations.json').get('relations', []):
            if r.get('type') in ('origin', 'insertion'):
                RELS.setdefault(r['a'], []).append({**r, '_region': name})
FACTS = {}


def fact(region, fid):
    if region not in FACTS:
        p = os.path.join(ROOT, 'content', region, 'facts.json')
        FACTS[region] = {f['id']: f for f in read(f'content/{region}/facts.json').get('facts', [])} if os.path.exists(p) else {}
    return FACTS[region].get(fid)


ZA = json.load(open(os.path.join(HERE, 'data', 'za_insertions.json'), encoding='utf-8'))
EXTRA = json.load(open(os.path.join(HERE, 'attach_extra.json'), encoding='utf-8'))


SOFT_ENDS = ('muscle.', 'lig.', 'larynx.')  # ends that are parts of the soft layers' models, not of a bone region


def attachments(entity, part, sources):
    """{'origin': [(bone part, landmark id or None)], 'insertion': [...]}, and where each came from."""
    side = part[-1] if part.endswith(('_r', '_l')) else 'r'
    out, how, facts = {'origin': [], 'insertion': []}, {}, {'origin': [], 'insertion': []}
    for r in RELS.get(entity, []):
        if r['b'].startswith(SOFT_ENDS[2:]):   # a cartilage kept in a soft layer's model (the larynx): a part there
            c = '.'.join(r['b'].split('.')[:2])
            sd = side if part.endswith(('_r', '_l')) else ('r' if r['type'] == 'origin' else 'l')  # (a midline muscle between a pair)
            got = [(c + '_' + sd if c.endswith('arytenoid_cartilage') else c, None)]
        else:
            got = resolve(r['b'], side)
        out[r['type']] += got
        how[r['type']] = 'relations'
        f = fact(r['_region'], r.get('fact'))
        if f and f.get('status') == 'cross_checked' and f['id'] not in [x['id'] for x in facts[r['type']]]:
            facts[r['type']].append(f)
    for kind in ('origin', 'insertion'):
        if not out[kind] and EXTRA.get(entity, {}).get(kind):
            for b in EXTRA[entity][kind]:
                out[kind] += resolve(b, side) if not b.startswith(SOFT_ENDS) else [(b if b.endswith(('_r', '_l')) else f'{b}_{side}', None)]
            how[kind] = 'textbook table'
    for kind, suf in (('origin', '.or'), ('insertion', '.er')):
        if out[kind]:
            continue
        for src in sources:
            base = re.sub(r'\.[rl]$', '', src)
            for patch, bone in ZA.items():
                if re.sub(r'\.(or|er)\d*$', '', patch) == base and patch[len(base):].startswith(suf):
                    sb = re.sub(r'\.[rl]$', '.' + side, bone)
                    if sb in ZA_BONE:
                        out[kind].append((ZA_BONE[sb], None))
                        how[kind] = 'Z-Anatomy'
    for k in out:   # one entry per (bone, landmark)
        seen, keep = set(), []
        for x in out[k]:
            if x not in seen:
                seen.add(x); keep.append(x)
        out[k] = keep
    return out, how, facts


# ---------------------------------------------------------------- painting
def target_points(bone, mark):
    """Points of the bone's surface (dense: the full model's vertices and face centres), narrowed to the landmark's
    painted area when the row names one."""
    home = bone_home(bone)
    if home is None:
        return None
    m = meshes(home, 'full')[bone]
    pts = np.vstack([m['v'], m['v'][m['f']].mean(axis=1)])
    if mark:
        _, folder = model_paths(home)
        if os.path.exists(os.path.join(ROOT, folder, 'landmark_regions.json')):
            marks = read(os.path.join(folder, 'landmark_regions.json'))['marks']
        else:   # the skull keeps one file per level (models/skull/landmark_regions_<level>.json), same mark shape
            marks = read(f'models/{home}/landmark_regions_full.json')['marks']
        key = mark if mark in marks else (f'{mark}@{bone}' if f'{mark}@{bone}' in marks else None)
        if key and 'l' in marks[key].get('full', {}):   # a line mark (a ridge, a line): its points
            l = np.array([x for seg in marks[key]['full']['l'] for x in seg]).reshape(-1, 6)[:, :3]
            return np.vstack([l, pts[np.min(np.linalg.norm(pts[:, None, :] - l[None, ::max(1, len(l) // 50), :], axis=2), axis=1) < 0.004]])
        if key and 't' in marks[key].get('full', {}):
            f = field_of_mark(m, marks[key]['full'])
            inside = np.nonzero(f < 0)[0]
            if len(inside):
                vin = m['v'][inside]
                tri = m['f'][(f[m['f']] < 0).any(axis=1)]
                pts = np.vstack([vin, m['v'][tri].mean(axis=1)])
    return pts


def soft_points(rid_list, part):
    for rid in rid_list:
        m = meshes(rid, 'full').get(part)
        if m is None and part.endswith(('_r', '_l')):   # an unpaired soft part (linea alba, a sphincter)
            m = meshes(rid, 'full').get(part[:-2])
        if m is not None:
            return np.vstack([m['v'], m['v'][m['f']].mean(axis=1)])
    return None


def field_to(points, mv):
    from scipy.spatial import cKDTree
    d, _ = cKDTree(points).query(mv)
    return d


def paint(rid, part, targets, others):
    """{lv: field} of the part's surface lying on the targets ([(bone part, mark)]), or None, and the gap (m)."""
    fulls = meshes(rid, 'full')[part]
    pts = []
    for bone, mark in targets:
        p = target_points(bone, mark) if not bone.startswith(SOFT_ENDS) else soft_points(others, bone)
        if p is not None and part.endswith('_l') and bone.endswith('_r'):   # a bone with only its right side built (the arm): mirror it
            p = p * np.array([-1.0, 1.0, 1.0])
        if p is not None:
            pts.append(p)
    if not pts:
        return None, None
    P = np.vstack(pts)
    d0 = field_to(P, fulls['v'])
    gap = float(d0.min())
    if gap > GAP_MAX:
        return None, gap
    d = {lv: field_to(P, meshes(rid, lv)[part]['v']) for lv in LEVELS}
    for band in BANDS:   # (a sliver too small to see or tap: the band grows)
        f = {lv: d[lv] - (gap + band) for lv in LEVELS}
        if region_area_mm2(fulls, f['full']) >= MIN_MM2:
            break
    return f, gap


def source_split(work, part):
    """Per full-model vertex: the index of the Z-Anatomy object (of the part's source list) it came from."""
    raw = np.load(os.path.join(work, 'raw.npz'))
    rep = json.load(open(os.path.join(work, 'raw_report.json')))[part]
    v = raw[part + '__v']
    owner = np.concatenate([np.full(o['vertices'], i) for i, o in enumerate(rep)])
    return v, owner, [o['object'] for o in rep]


def head_fields(rid, part, obj, work):
    from scipy.spatial import cKDTree
    v, owner, names = source_split(work, part)
    if obj not in names:
        return None
    k = names.index(obj)
    tree = cKDTree(v)
    out = {}
    for lv in LEVELS:
        mv = meshes(rid, lv)[part]['v']
        _, i = tree.query(mv)
        mine = owner[i] == k
        # the field: inside where the nearest source vertex is the head's own (- 1 mm), outside elsewhere (+ 1 mm)
        out[lv] = np.where(mine, -0.001, 0.001)
    return out


def store(rid, part, f_by_lv, ci):
    """The mark (all levels) and the record's point/normal for one painted piece; None when empty."""
    mkd = {'z': Z, 'k': K, 'c': ci % 12}
    for lv in LEVELS:
        m = meshes(rid, lv)[part]
        f = f_by_lv[lv]
        reg = region_from_field(m, f, soft_mm=1.0)
        grow = 0
        while lv != 'full' and not reg and grow < 6:
            grow += 1
            reg = region_from_field(m, f - grow * 0.001, soft_mm=1.0)
        if not reg:
            return None, None
        mkd[lv] = reg
    mf = meshes(rid, 'full')[part]
    inside = np.nonzero(f_by_lv['full'] < 0)[0]
    if not len(inside):
        return None, None
    c = mf['v'][inside].mean(axis=0)
    vi = inside[np.argmin(np.linalg.norm(mf['v'][inside] - c, axis=1))]
    p, n = mf['v'][vi], mf['n'][vi] / (np.linalg.norm(mf['n'][vi]) + 1e-12)
    mkd['a'] = [[*r5(p), *[round(float(x), 3) for x in n]]]
    mkd['mm2'] = round(region_area_mm2(mf, f_by_lv['full']), 1)
    return mkd, (p, n)


def said(f):
    return {'vi': f['text']['vi'], 'en': f['text']['en'], 'facts_in_text': [f['id']]}


def lower_first(s):
    return s[0].lower() + s[1:] if s else s


# ---------------------------------------------------------------- one region
def build(rid, work):
    reg = REG[rid]
    _, folder = model_paths(rid)
    man = read(reg['manifest'])
    others = [rid] + [k for k, r in REG.items() if r.get('status') == 'member' and r.get('layer_of') == reg.get('layer_of') and k != rid]
    Cf = read(f'content/{rid}/cards.json')
    Cf['cards'] = [c for c in Cf['cards'] if c.get('source') != TAG]
    C = {c['id']: c for c in Cf['cards']}
    subp_path = os.path.join(ROOT, 'content', rid, 'subparts.json')
    SUB = read(f'content/{rid}/subparts.json') if os.path.exists(subp_path) else {}
    L = read(os.path.join(folder, 'landmarks.json'))
    R = read(os.path.join(folder, 'landmark_regions.json'))
    L['landmarks'] = [l for l in L['landmarks'] if l.get('source_label') != TAG]
    mine = set()
    cards, report, ci = {}, [], 0
    for p in man['parts']:
        part, layer = p['id'], p.get('layer') or reg['layers'][0]
        entity = content_id(part)
        mc = C.get(entity)
        mvi, men = (mc['names']['vi'], mc['names']['en']) if mc else (p.get('vi', entity), p.get('en', entity))
        sources = p.get('source_object') or []
        sources = sources if isinstance(sources, list) else [x.strip() for x in sources.split(', ')]
        pieces = []   # (card id, names, depth, field, facts, how)
        # (an aponeurosis kept in the muscle layer, card type "aponeurosis": attachments as a ligament's, "chỗ bám")
        if layer == 'muscle' and (mc or {}).get('type') != 'aponeurosis':
            att, how, facts = attachments(entity, part, sources)
            for kind, vi_word, en_word in (('origin', 'nguyên ủy', 'origin'), ('insertion', 'bám tận', 'insertion')):
                if not att[kind]:
                    report.append(f'{part}: no {kind} named anywhere')
                    continue
                f, gap = paint(rid, part, att[kind], others)
                if f is None and EXTRA.get(entity, {}).get(kind):   # (it reaches its bone through a tendon of its own part)
                    side = part[-1] if part.endswith(('_r', '_l')) else 'r'
                    alt = []
                    for b in EXTRA[entity][kind]:
                        alt += resolve(b, side) if not b.startswith(('muscle.', 'lig.')) else [(b if b.endswith(('_r', '_l')) else f'{b}_{side}', None)]
                    f, gap = paint(rid, part, alt, others)
                    how[kind] = 'textbook table'
                if f is None:
                    report.append(f'{part}: {kind} bones not touched (gap {gap and round(gap * 1000, 1)} mm): {att[kind]}')
                    continue
                pieces.append((f'{entity}.{kind}', (f'{vi_word} {lower_first(mvi)}', f'{en_word} of {lower_first(men)}'), 'core', f,
                               facts[kind], how.get(kind)))
        else:   # ligaments, capsules, membranes: one piece per bone they hold
            side = part[-1] if part.endswith(('_r', '_l')) else 'r'
            names = sorted({b for pl in PARTS_OF.values() for b in pl if b.endswith('_' + side) or not b.endswith(('_r', '_l'))})
            allowed = EXTRA.get(entity, {}).get('attachments')
            for bone in names:
                if allowed is not None and content_id(bone) not in allowed:
                    continue
                home = bone_home(bone)
                if home is None:
                    continue
                bm = meshes(home, 'full')[bone]
                lo, hi = bm['v'].min(0) - GAP_MAX, bm['v'].max(0) + GAP_MAX
                mv = meshes(rid, 'full')[part]['v']
                if not ((mv >= lo) & (mv <= hi)).all(axis=1).any():
                    continue
                targets = [(bone, None)]
                if not part.endswith(('_r', '_l')) and bone.endswith('_r') and bone[:-2] + '_l' in PARTS_OF.get(content_id(bone), ()):
                    targets.append((bone[:-2] + '_l', None))   # (a midline ligament between a pair of bones, the pubic symphysis: both sides)
                f, gap = paint(rid, part, targets, others)
                if f is None or gap > 0.003:
                    continue
                bc = C.get(content_id(bone)) or {}
                bvi, ben = bone_names(content_id(bone))
                pieces.append((f'{entity}.attachment_{content_id(bone)}',
                               (f'chỗ bám {lower_first(mvi)} vào {bvi}', f'attachment of {lower_first(men)} to the {ben}'),
                               'core', f, [], 'contact'))
        for h in SUB.get(part, []) + SUB.get(entity, []):
            f = head_fields(rid, part, h['source_object'], work)
            if f is None:
                report.append(f'{part}: head {h["id"]}: object {h["source_object"]} not in the part')
                continue
            vi = h['vi'] if lower_first(mvi) in h['vi'] else f'{h["vi"]} {lower_first(mvi)}'
            en = h['en'] if lower_first(men) in h['en'] else f'{h["en"]} of {lower_first(men)}'
            pieces.append((f'{entity}.{h["id"]}', (vi, en), h.get('depth', 'core'), f, [], 'Z-Anatomy object'))
        for cid, (vi, en), depth, f, facts, how in pieces:
            mkd, pn = store(rid, part, f, ci)
            ci += 5
            if mkd is None:
                report.append(f'{part}: {cid}: empty on a level')
                continue
            lid = cid if part.endswith('_r') or not part.endswith(('_r', '_l')) else f'{cid}@{part}'
            R['marks'][lid] = mkd
            mine.add(lid)
            p_, n_ = pn
            L['landmarks'].append({'id': lid, 'card': cid, 'part': part, 'kind': 'area', 'pos': 'G', 'source_label': TAG,
                                   'p': r5(p_), 'n': [round(float(x), 3) for x in n_], 'lod_gap_mm': {'medium': 0.0, 'low': 0.0}})
            if cid not in cards:
                cards[cid] = {'id': cid, 'type': 'landmark', 'part': entity, 'kind': 'area', 'depth': depth,
                              'regions': [mc['home']] if mc and mc.get('home') else [],
                              'names': {'vi': vi, 'vi_alt': [], 'en': en, 'vi_draft': False},
                              'text': {'core': [said(x) for x in facts[:3]], 'extra': []},
                              'facts': [x['id'] for x in facts[:3]], 'source': TAG, 'found_by': how}
            report.append(f'{part}: {cid} {mkd["mm2"]} mm2 ({how})')
    for k in [k for k in R['marks'] if k not in mine and k.split('@')[0].startswith(tuple(content_id(p['id']) + '.' for p in man['parts']))]:
        if not any(l['id'] == k for l in L['landmarks']):
            del R['marks'][k]
    Cf['cards'] += list(cards.values())
    write_landmarks(L, os.path.join(folder, 'landmarks.json'))
    write(R, os.path.join(folder, 'landmark_regions.json'))
    write(Cf, f'content/{rid}/cards.json')
    if isinstance(man.get('landmarks'), dict) and 'count' in man['landmarks']:
        man['landmarks']['count'] = len(L['landmarks'])
        write_pretty(man, reg['manifest'])
    return report, len(cards)


BONE_CARDS = {}


def bone_names(cid):
    if not BONE_CARDS:
        for rid in BONE_REGIONS:
            p = os.path.join(ROOT, 'content', rid, 'cards.json')
            if os.path.exists(p):
                for c in read(f'content/{rid}/cards.json')['cards']:
                    BONE_CARDS.setdefault(c['id'], c)
    c = BONE_CARDS.get(cid)
    if not c:
        return cid.replace('_', ' '), cid.replace('_', ' ')
    return lower_first(c['names']['vi']), lower_first(c['names']['en'])


def main():
    ids = [a for a in sys.argv[1:] if not a.startswith('-')]
    work = os.environ.get('WORK')
    for rid in ids:
        if not work:
            sys.path.insert(0, os.path.join(HERE, '..', 'muscles'))
            layer = REG[rid]['layers'][0]
            os.environ.setdefault('LAYER', layer)
            region = rid.rsplit('_', 1)[0]
            os.environ.setdefault('REGION', region)
            import config   # noqa: E402
            w = config.WORK
        else:
            w = work
        report, n = build(rid, w)
        print(f'{rid}: {n} landmark cards')
        print('\n'.join('  ' + r for r in report))


if __name__ == '__main__':
    main()
