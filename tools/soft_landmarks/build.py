"""Landmarks of the soft-tissue layers (person, 2026-12-18: every muscle and ligament gets a "Mốc" tab like the bones;
nothing card-only, everything painted on the model). One general rule for every region and layer, no per-part code:

  muscles    origin   ("nguyên ủy <muscle>")  the muscle's surface where it lies on the bones it arises from
             insertion ("bám tận <muscle>")   the same, on the bones it ends on
             heads     ("đầu trong <muscle>"...) the head's own surface, from the Z-Anatomy object it was made of
                       (content/<region>/subparts.json: {part id: [{id, vi, en, source_object, depth?, facts?, own_name?}]}; facts:
                       the muscle's checked facts that speak of this head, the sentences of its card)
  ligaments  one attachment per bone it holds ("chỗ bám <ligament> vào <bone>"): where it lies on that bone

Which bones: (1) the checked relation rows (content/*/relations.json, type origin / insertion, "a" = the muscle);
a row naming a bone landmark (calcaneus.tuberosity) is narrowed to that landmark's own painted area; a group
(phalanges) means its bones; (2) where no row names one end, attach_extra.json (textbook attachments the rows leave out, and the tendon part a
muscle reaches its bone through: {entity: {origin|insertion: [bone, bone landmark or soft part ids, or "skin"]}}); (3) else
Z-Anatomy's collection "2: Muscular insertions" (<muscle>.or / .er patches, data/za_insertions.json: patch -> the
bone it lies on). A muscle more than 20 mm from all of its bones gets no piece there, and the report says so.

Painting: the muscle's vertices within (its closest gap to those bones + 3 mm) of them; 5 or 8 mm where that is under 25 mm2. Fields per level
(full, medium, low; the light models grow a mm at a time when too coarse), stored like the bones' areas
(models/<dir>/landmark_regions.json marks: {t, g, z, k, c, a, mm2}, models/<dir>/landmarks.json records). Tables further
down name the muscles for which that rule is wrong (flat ones, those with a slip for every rib or vertebra ...).
After painting, tools/landmark_levels/levels.py <region> lays the light models' areas as the full model has them.
A part on the left (_l, a real part) gets the right's cards with ids "<card>@<part>" (js/twins.js).
Cards (type landmark, depth core) go into content/<region>/cards.json with the checked sentences of their rows.

    python3 tools/soft_landmarks/build.py <registry region id> [...]     e.g. lower_limb_muscles lower_limb_ligaments
    python3 tools/soft_landmarks/build.py lower_limb_muscles --only muscle.lumbricals_r[,...]     these parts alone; every
                                          other landmark, card and painted area of the region stays as it is. A card of a
                                          named part keeps its place and names; its sentences are those of its rows now
    python3 tools/soft_landmarks/build.py lower_limb_muscles --only muscle.adductor_hallucis_r:origin     that end alone
                                          (":heads": the heads alone)
    python3 tools/soft_landmarks/build.py lower_limb_muscles --say       paints nothing: origin and insertion cards that say
                                          nothing take the muscle's own checked line on that end, a head's card its facts
    python3 tools/soft_landmarks/build.py lower_limb_muscles --pins      paints nothing: the names of the areas in the table LOOK
                                          go to the side they are best seen from
    WORK=/tmp/muscles_build (the raw.npz + raw_report.json of tools/muscles, for heads) as in tools/muscles/config.py
Idempotent: records and cards it made (source_label / source = TAG) are replaced on every run."""
import json, os, re, sys
import numpy as np
import trimesh

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(HERE, '..', 'pelvis'))
from geom import region_from_field, region_area_mm2, field_of_mark, r5  # noqa: E402
sys.path.insert(0, HERE)
import attach_names  # noqa: E402  (the names of the attachment landmarks: no model work, so it has its own check)

TAG = 'made by tools/soft_landmarks/build.py'
HEAD = 'Z-Anatomy object'   # how a muscle's head was found (its own object in the source)
LEVELS = ('full', 'medium', 'low')
GAP_MAX, BANDS, MIN_MM2 = 0.02, (0.003, 0.005, 0.008, 0.012), 25.0
LEAST = 0.4    # of the area the full model shows, the least a lighter model shows
HELD = 0.0031   # a ligament holds a bone of its textbook list when it comes this near to it (m)
Z, K = 0.7, 2


def read(p):
    return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))


def write(obj, p):
    """in the layout the file has already (one line, one line with spaces, or indented), so that a change shows as what it is"""
    p = os.path.join(ROOT, p); was = open(p, encoding='utf-8').read() if os.path.exists(p) else ''
    layout = {'indent': 1} if was.startswith('{\n') else {} if re.match(r'\{"\w+": ', was) else {'separators': (',', ':')}
    with open(p, 'w', encoding='utf-8') as f:
        f.write(json.dumps(obj, ensure_ascii=False, **layout) + was[len(was.rstrip('\n')):])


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


# the regions with the bones and cartilages a soft part is attached to: one rule, in attach_names.py (no inside
# view among them: 2026-12-22, only bone_tissue was left out by name, so cut_flat_bone had come in)
BONE_REGIONS = attach_names.bone_regions()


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
# (the ends the relation rows name as a run of neighbours, tools/relations/muscles.py: {"set.rib.5_12": [its bones, or places on them]})
SETS = {e['id']: e['members'] for name in sorted(os.listdir(os.path.join(ROOT, 'content')))
        if os.path.isfile(os.path.join(ROOT, 'content', name, 'entities.json'))
        for e in read(f'content/{name}/entities.json').get('entities', []) if e['id'].startswith('set.')}


def resolve(b, side, depth=0):
    """A relation's "b" -> [(bone part id, landmark id or None)] on the muscle's side."""
    if depth > 4:
        return []
    if b in SETS:
        return [x for k in SETS[b] for x in resolve(k, side, depth + 1)]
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


def away(ids, home):
    """True when a region the muscle is a layer of shows none of these facts: they stand neither in the muscle's own pack nor with that region's bones"""
    of = REG[home].get('layer_of') or []; of = [of] if isinstance(of, str) else of
    return bool(ids) and any(not any(fact(r, i) for i in ids for r in (home, one)) for one in of or [home])


def attachments(entity, part, sources, home=None):
    """{'origin': [(bone part, landmark id or None)], 'insertion': [...]}, and where each came from.
    home: the muscle's own pack, for the sentence of an end that no row leads to."""
    paired = part.endswith(('_r', '_l')); side = part[-1] if paired else 'r'
    out, how, facts = {'origin': [], 'insertion': []}, {}, {'origin': [], 'insertion': []}; bare = set()
    for r in RELS.get(entity, []):
        if r['b'].startswith(SOFT_ENDS[2:]):   # a cartilage kept in a soft layer's model (the larynx): a part there
            c = '.'.join(r['b'].split('.')[:2])
            sd = side if part.endswith(('_r', '_l')) else ('r' if r['type'] == 'origin' else 'l')  # (a midline muscle between a pair)
            got = [(c + '_' + sd if c.endswith('arytenoid_cartilage') else c, None)]
        else:
            got = resolve(r['b'], side) + ([] if paired else resolve(r['b'], 'l'))   # (a muscle of the middle line: the bones of both sides)
        out[r['type']] += got
        how[r['type']] = 'relations'
        f = fact(r['_region'], r.get('fact'))
        if f and f.get('status') == 'cross_checked' and f['id'] not in [x['id'] for x in facts[r['type']]]:
            facts[r['type']].append(f)
        elif not f:
            bare.add(r['type'])
    # an end that no row leads to (the skin, a fascia: the textbook table says where its area lies) still has the muscle's own
    # checked sentence on that end, and its card says it; so does an end with a row that has no sentence of its own (the
    # latissimus: a sentence on the iliac crest, none on the spinous processes and the ribs), or whose sentences all stand
    # with bones the muscle's own view does not have (its insertion on the humerus: the card had only its name to say there)
    for kind in ('origin', 'insertion'):
        if home and (not facts[kind] or kind in bare or away([x['id'] for x in facts[kind]], home)):
            fact(home, None)   # (reads the pack's facts)
            facts[kind] += [f for f in FACTS[home].values() if f.get('about') == entity and f.get('kind') == 'attachment'
                            and f.get('relation') == kind and f.get('status') == 'cross_checked' and f['id'] not in [x['id'] for x in facts[kind]]]
    for kind in ('origin', 'insertion'):
        if (not out[kind] or entity in EACH_BODY) and EXTRA.get(entity, {}).get(kind):   # (a row may name one bone as an example)
            for b in EXTRA[entity][kind]:
                out[kind] += [(SKIN, None)] if b == SKIN else resolve(b, side) if not b.startswith(SOFT_ENDS) else [(b if b.endswith(('_r', '_l')) else f'{b}_{side}', None)]
            how[kind] = how.get(kind, 'textbook table')
    # an end on a soft part of which the textbook names some joints (attach_extra.json, "origin_at"): those pieces of it too
    for kind in ('origin', 'insertion'):
        for soft, joints in EXTRA.get(entity, {}).get(kind + '_at', {}).items():
            for bones in joints:
                out[kind].append((f'{soft}_{side}', 'at:' + ','.join(b for x in bones for b, _ in resolve(x, side))))
            how.setdefault(kind, 'textbook table')
    for kind in ('origin', 'insertion'):
        out[kind] += [(f'{soft}_{side}', OVER) for soft in EXTRA.get(entity, {}).get(kind + '_over', [])]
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
        key = next((k for k in (f'{mark}@{bone}', mark) if k in marks), None)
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


def soft_points(rid_list, part, at=None):
    """The points of a soft part. at ("at:bone,bone"): of a part drawn as one piece for each joint, only the pieces that lie
    at these bones (the plantar ligaments of the toe joints: a textbook names the joints of toes 3 to 5)."""
    for rid in rid_list:
        m = meshes(rid, 'full').get(part)
        if m is None and part.endswith(('_r', '_l')):   # an unpaired soft part (linea alba, a sphincter)
            m = meshes(rid, 'full').get(part[:-2])
        if m is None:
            continue
        v, f = m['v'], m['f']
        if at:
            from scipy.spatial import cKDTree
            named = at[3:].split(',')
            bones = meshes(bone_home(named[0]), 'full')
            trees = {k: cKDTree(b['v']) for k, b in bones.items()}
            keep = []
            for piece in trimesh.graph.connected_components(m['mesh'].face_adjacency, nodes=np.arange(len(f))):
                centre = v[np.unique(f[piece])].mean(axis=0)
                if min(trees, key=lambda k: trees[k].query(centre)[0]) in named:   # (the bone it lies nearest to)
                    keep.append(piece)
            if not keep:
                return None
            f = f[np.concatenate(keep)]
            v = v[np.unique(f)]
            return np.vstack([v, m['v'][f].mean(axis=1)])
        return np.vstack([v, v[f].mean(axis=1)])
    return None


def field_to(points, mv):
    from scipy.spatial import cKDTree
    d, _ = cKDTree(points).query(mv)
    return d


# muscles made of several separate bodies, each with bones of its own (one per toe, finger or pair of vertebrae): each body
# is painted by its own closest gap, or only the body that lies closest would get an area
EACH_BODY = {'muscle.lumbricals', 'muscle.palmar_interossei', 'muscle.intertransversarii', 'muscle.interspinales', 'muscle.articularis_genus', 'muscle.palmaris_brevis'}
# the muscles of the chest wall: a row of slips, each from one rib (or vertebra) of the row down to the next one or the one after.
# A slip arises from the first bone of the row it touches and ends on the last one, whatever else it lies on in between
ROW_BY_ROW = {'muscle.external_intercostals', 'muscle.internal_intercostals', 'muscle.innermost_intercostals', 'muscle.subcostales',
              'muscle.levatores_costarum'}
# flat muscles lie on more bones than they are fastened to (the external oblique on all the ribs below its slips), and are fastened
# by their rim: a band as wide as `band` along the rim, wherever it runs closer than `reach` to a bone of the row (m). A row that
# names a place on a bone: closer than that to the bone, and no farther than PLACE from the place
AT_RIM = {'muscle.external_oblique': (0.006, 0.005), 'muscle.internal_oblique': (0.006, 0.005), 'muscle.transversus_abdominis': (0.006, 0.005),
          'muscle.diaphragm': (0.016, 0.006), 'muscle.pyramidalis': (0.006, 0.003), 'muscle.transversus_thoracis': (0.0055, 0.004),
          'muscle.pectoralis_major': (0.005, 0.006)}
# (a flat muscle with a rounded border, where no edge is sharp: its rim is the outline of the whole muscle as seen from that side,
# without the borders its heads have over one another)
OUTLINE = {'muscle.pectoralis_major': (0, 0, 1)}
# (a dome with a rounded border and no sharp rim: its rim is its lowest ring; the bones it lies on flat, painted by touch as in
# paint(), and how deep past the closest gap the touch reaches, m: the crura of the diaphragm are 5 to 7 mm thick, both faces count)
DOMES = {'muscle.diaphragm': ('vertebra_l', 0.0085)}
PLACE = 0.015
# regions whose muscles are drawn as sheets with triangles of 6 to 20 mm: the edge of a painted area is stored to the scale of
# the triangles (region_from_field span), or a band a few mm wide gets teeth
SHEETS = {'thorax_muscles'}
# muscles whose heads are closed bodies of their own in the app's model: the heads, from the highest body to the lowest. (Every
# other head is read off the raw source, see head_fields. The atlas has the names of the trapezius' upper and lower part the wrong
# way round: the upper fibres, which run down to the clavicle, are the descending part, TA98 A04.3.01.002)
HEAD_BODIES = {'muscle.pectoralis_major': ('clavicular_head', 'sternocostal_head', 'abdominal_part'),
               'muscle.trapezius': tuple(f'muscle.trapezius.{h}' for h in ('descending_part', 'transverse_part', 'ascending_part')),
               'muscle.levator_ani': tuple(f'muscle.levator_ani.{h}' for h in ('tendinous_arch', 'iliococcygeus', 'pubococcygeus', 'puboanalis'))}
# bodies of that kind that lie on one another and come through each other by turns: a place belongs to the body that shows most
# round it on that face of the muscle, within about this many metres (see head_shown)
MIXED = {'muscle.trapezius': 0.012, 'muscle.levator_ani': 0.005}
# (slips that pass over other bones of their row on the way: only the tip on each bone, the place farthest from the other end)
TIPS = {('muscle.transversus_thoracis', 'insertion'): 0.007}
# (the same for muscles that lie on the ribs on their way to their other end: on each rib only the slip's tip, the part within this many
# metres of the place farthest from the other end; there both faces of the slip count, ON_BOTH past its closest gap)
FREE_END = {('muscle.serratus_anterior', 'origin'): 0.022, ('muscle.pectoralis_minor', 'origin'): 0.024}
ON_BOTH = 0.006
# (a muscle of closed bodies that cover one another: on each rib only the body that lies closest to it, elsewhere every one of them,
# each this far past its own closest gap)
BY_BODY = {'muscle.latissimus_dorsi': 0.004}
# (its tendon hangs over the inner lip of the iliac crest: by the usual band the area had a gap there)
WIDER = {('muscle.quadratus_lumborum', 'origin'): 0.0055}
# the flat muscles of the back arise from the spinous processes and the ligaments between them (VTT p. 67 to 69: "mỏm gai và dây chằng
# gian gai"), so their whole border on the middle line is their origin: a band `BORDER` wide on both faces, as far as the border keeps
# closer to the middle line than MIDLINE (m)
SPINE_BORDER = {f'muscle.{m}' for m in ('trapezius', 'latissimus_dorsi', 'rhomboid_major', 'rhomboid_minor', 'serratus_posterior_superior',
                'serratus_posterior_inferior', 'splenius_capitis', 'splenius_cervicis')}
MIDLINE, BORDER = 0.005, 0.006
OCCIPUT = 0.03       # (and along the upper border of the trapezius, which lies this near to the occipital bone's places in the row)
# muscles with a slip for every bone of a row: each bone the muscle comes closer to than NEAR has a patch of its own, by the muscle's
# closest gap to that bone. By one gap for the whole row only the bones it lies closest to had one
EACH_BONE = {f'muscle.{m}' for m in ('levator_scapulae', 'splenius_capitis', 'splenius_cervicis', 'serratus_posterior_superior', 'serratus_posterior_inferior',
             'latissimus_dorsi', 'iliocostalis', 'longissimus', 'spinalis', 'semispinalis', 'multifidus', 'rotatores', 'quadratus_lumborum',
             'serratus_anterior', 'pectoralis_minor')}
NEAR = 0.007
# (its whole end lies on the skull, on the mastoid process and behind it on the occipital bone, below the lateral part of the nuchal line)
WHOLE_BONE = {('muscle.splenius_capitis', 'insertion')}
# (the lumbar slips of multifidus end on the transverse processes in the model, as VTT p. 70 has it, and only pass over the mammillary
# processes the row names)
INSTEAD = {('muscle.multifidus', 'origin'): ('.mammillary_process', '.transverse_process')}
# (the way from origin to insertion, the share of a body's length its origin can take): the foot's lumbricals lie along the
# tendons they arise from, but arise only where these part; an intertransversarius or interspinalis joins one vertebra to the one
# above, and every vertebra but the last has both; the bundles of articularis genus lie on the femur all the way
REACH = {'muscle.lumbricals': ((0, 0, 1), 0.4), 'muscle.intertransversarii': ((0, 1, 0), 0.5), 'muscle.interspinales': ((0, 1, 0), 0.45), 'muscle.articularis_genus': ((0, -1, 0), 0.25),
         'muscle.palmaris_brevis': ((0.96, -0.14, -0.23), 0.25)}
# (muscles thinner than the usual band, which would take both their faces whole: an end is what lies within this many metres of the
# cartilage's surface, past the closest gap: the face on the cricoid's plate, the edge on its arch, the tips on the muscular process)
CLOSE = {('muscle.posterior_crico_arytenoid', 'origin'): 0.0006, ('muscle.posterior_crico_arytenoid', 'insertion'): 0.0025,
         ('muscle.lateral_crico_arytenoid', 'origin'): 0.0007, ('muscle.lateral_crico_arytenoid', 'insertion'): 0.0025}
# muscles that a tool of the app's own shapes, which keeps the line every body of theirs starts and ends on (tools/ear_muscles/ends.json):
# an end is what lies within this many metres of that line. They lie on the bone far past their origin, arise from a fascia that the
# app does not show, or are a few millimetres long, so that the usual band would take them whole
BY_LINE = {**{(f'muscle.auricularis_{m}', 'origin'): r for m, r in (('superior', 0.0055), ('posterior', 0.0045), ('anterior', 0.004))},
           **{(f'muscle.auricularis_{m}', 'insertion'): r for m, r in (('superior', 0.0045), ('posterior', 0.0035), ('anterior', 0.0035))},
           ('muscle.tensor_tympani', 'origin'): 0.0055, ('muscle.tensor_tympani', 'insertion'): 0.0009,
           ('muscle.stapedius', 'origin'): 0.004, ('muscle.stapedius', 'insertion'): 0.0006}
LINED = {m for m, _ in BY_LINE}
# an end in the skin, which the app does not show (attach_extra.json: "skin"): the last part of every body along that way, this
# share of its length
SKIN, IN_SKIN = 'skin', 0.18
# an end on a sheath that the app does not show (attach_extra.json, "origin_over"): where the muscle lies on what the sheath covers
OVER = 'over'


def bodies(m):
    """per vertex of a mesh: the number of the separate body it belongs to"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, same = np.unique(np.round(m['v'], 6), axis=0, return_inverse=True); f = same.ravel()[m['f']]
    e = np.vstack([f[:, :2], f[:, 1:]]); n = int(same.max()) + 1
    return connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)[1][same.ravel()]


def body_of(rid, part, lv):
    """per vertex: the number of the separate body it belongs to on the full model (the nearest one on lighter levels)"""
    from scipy.spatial import cKDTree
    m = meshes(rid, 'full')[part]; lab = bodies(m)
    return lab if lv == 'full' else lab[cKDTree(m['v']).query(meshes(rid, lv)[part]['v'])[1]]


def rim_of(rid, part, lv='full'):
    """points along the muscle's rim, about 1 mm apart: the open or sharp edges of the model, where the two faces of a flat
    muscle meet (OUTLINE: where its face towards that side turns into its other face, on the outline of the whole)"""
    m = meshes(rid, lv)[part]
    _, first, same = np.unique(np.round(m['v'], 6), axis=0, return_index=True, return_inverse=True)
    v, f = m['v'][first], same.ravel()[m['f']]
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)
    e = np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1); of = np.tile(np.arange(len(f)), 3)
    order = np.lexsort((e[:, 1], e[:, 0])); e, of = e[order], of[order]
    twin = np.zeros(len(e), bool); twin[:-1] = (e[:-1] == e[1:]).all(axis=1)
    k = np.nonzero(twin)[0]; side = OUTLINE.get(content_id(part))
    sharp = k[(n[of[k]] @ side > 0) != (n[of[k + 1]] @ side > 0)] if side else k[(n[of[k]] * n[of[k + 1]]).sum(axis=1) < 0.2]
    alone = ~twin; alone[1:] &= ~twin[:-1]
    e = e[np.concatenate([sharp, np.nonzero(alone)[0]])]
    n = max(2, int(np.linalg.norm(v[e[:, 0]] - v[e[:, 1]], axis=1).max() / 0.001) + 1)
    R = np.concatenate([v[e[:, 0]] * (1 - t) + v[e[:, 1]] * t for t in np.linspace(0, 1, n)])
    if not side:
        return R
    import shapely      # (seen from that side the muscle is one flat shape: the points in the middle of it go)
    flat = np.delete(np.arange(3), np.argmax(np.abs(side)))
    whole = shapely.union_all(shapely.make_valid(shapely.polygons(v[f][:, :, flat]))).buffer(0.0002).buffer(-0.0002)
    return R[shapely.distance(whole.boundary, shapely.points(R[:, flat])) < 0.0005]


def lowest_ring(rid, part, lv='full'):
    """points along the border of a dome that has no sharp rim: where its face towards the hollow under it turns into its face
    away from it (as the edge of a bowl is seen from a point inside it)"""
    m = meshes(rid, lv)[part]
    _, first, same = np.unique(np.round(m['v'], 6), axis=0, return_index=True, return_inverse=True)
    v, f = m['v'][first], same.ravel()[m['f']]
    n = np.zeros_like(v); fn = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    for k in range(3):
        np.add.at(n, f[:, k], fn)
    lo, hi = v.min(0), v.max(0); c = np.array([(lo[0] + hi[0]) / 2, lo[1] + 0.3 * (hi[1] - lo[1]), (lo[2] + hi[2]) / 2])
    g = (n * (v - c)).sum(axis=1) / np.maximum(np.linalg.norm(n, axis=1) * np.linalg.norm(v - c, axis=1), 1e-15)
    out = []; down = n[:, 1] / np.maximum(np.linalg.norm(n, axis=1), 1e-15)
    for t in f[(g[f] > 0).any(axis=1) & (g[f] <= 0).any(axis=1)]:      # the line crosses this triangle: from one of its edges to another
        if down[t].mean() > -0.3 and v[t][:, 2].mean() < c[2]:         # (the fold beside the spine, not the lower border; in front the
            continue                                                   # border climbs steeply to the xiphoid process)
        a, b = [v[i] + (v[j] - v[i]) * g[i] / (g[i] - g[j]) for i, j in zip(t, np.roll(t, -1)) if (g[i] > 0) != (g[j] > 0)]
        out.append(a + (b - a) * np.linspace(0, 1, max(2, int(np.linalg.norm(b - a) / 0.001) + 1))[:, None])
    return np.concatenate(out)


def without_scraps(m, f, P, least=60.0):
    """f without the scraps (up to `least` mm2) of paint on the face turned away from the bones (their points P): the touch only
    just comes through there, where a crus is at its thickest"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    from scipy.spatial import cKDTree
    far = ((P[cKDTree(P).query(m['v'])[1]] - m['v']) * m['n']).sum(axis=1) < 0
    _, same = np.unique(np.round(m['v'], 6), axis=0, return_inverse=True); same = same.ravel(); n = int(same.max()) + 1
    k = np.zeros(n, bool); k[same[far & (f < 0)]] = True; t = same[m['f']]; e = np.vstack([t[:, :2], t[:, 1:], t[:, [2, 0]]]); e = e[k[e].all(axis=1)]
    lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)[1][same]
    out = f.copy()
    for b in np.unique(lab[k[same]]):
        here = lab == b
        if shown_mm2(m, np.where(here, f, 0.001)) < least:
            out[here] = np.maximum(out[here], 0.0002)
    return out


def paint_rim(rid, part, targets, others, kind, points):
    """paint() for a flat muscle (AT_RIM); points(bone, mark): the target's points on this muscle's side"""
    entity = content_id(part); reach, band = AT_RIM[entity]; flat, deep = DOMES.get(entity, (None, 0)); ring = lowest_ring if flat else rim_of
    R = ring(rid, part); on = np.zeros(len(R), bool); gap = GAP_MAX; touch = []
    for bone, mark in targets:
        whole = points(bone, mark if mark == OVER else None)
        if whole is None:
            continue
        if flat and bone.startswith(flat):
            touch.append(points(bone, mark)); continue
        d = field_to(whole, R); gap = min(gap, float(d.min())); here = d < reach
        if mark and mark != OVER:
            here &= field_to(points(bone, mark), R) < PLACE
        if (entity, kind) in TIPS and here.any():
            away = field_to(np.vstack([points(*t) for t in attachments(entity, part, [])[0]['origin' if kind == 'insertion' else 'insertion']]), R)
            tip = R[np.argmax(np.where(here, away, -1))]; here &= np.linalg.norm(R - tip, axis=1) < TIPS[entity, kind]
        on |= here
    f = None
    if on.any():      # the band lies along each level's own rim: the part of it beside the fastened part of the full model's
        from scipy.spatial import cKDTree     # (a dome's light models are too coarse to find their border on: the full model's)
        f = {}
        for lv in LEVELS:
            Rl = R if lv == 'full' or flat else ring(rid, part, lv); far, at = cKDTree(R).query(Rl); mine = on[at]
            if entity in OUTLINE:      # (a light model has gaps between the heads that the full model has not)
                mine = mine & (far < 0.004)
            f[lv] = field_to(Rl[mine] if mine.any() else R[on], meshes(rid, lv)[part]['v']) - band
    if touch:
        d = {lv: field_to(np.vstack(touch), meshes(rid, lv)[part]['v']) for lv in LEVELS}; near = float(d['full'].min())
        if near <= GAP_MAX:
            top = np.vstack(touch)[:, 1].max()        # (nothing higher than the uppermost of these bones lies on them)
            d = {lv: np.maximum(d[lv] - (near + deep), meshes(rid, lv)[part]['v'][:, 1] - top) for lv in LEVELS}
            d = {lv: without_scraps(meshes(rid, lv)[part], d[lv], np.vstack(touch)) for lv in LEVELS}
            gap = min(gap, near); f = {lv: np.minimum(f[lv], d[lv]) if f else d[lv] for lv in LEVELS}
    return f, gap


def paint_rows(rid, part, targets, kind):
    """paint(), slip by slip, each on its own bone of the row (targets: the points of each bone, in the row's order)"""
    from scipy.spatial import cKDTree
    full = meshes(rid, 'full')[part]; lab = {lv: body_of(rid, part, lv) for lv in LEVELS}
    d = [{lv: cKDTree(P).query(meshes(rid, lv)[part]['v'])[0] for lv in LEVELS} for P in targets]
    f = {lv: np.full(len(lab[lv]), GAP_MAX) for lv in LEVELS}; gaps = []
    for b in np.unique(lab['full']):
        gap = [float(x['full'][lab['full'] == b].min()) for x in d]
        touched = [k for k, g in enumerate(gap) if g < min(gap) + 0.0015 and g < GAP_MAX]
        if not touched:
            continue
        k = touched[0 if kind == 'origin' else -1]; gaps.append(gap[k])
        for lv in LEVELS:
            f[lv] = np.where(lab[lv] == b, d[k][lv] - (gap[k] + BANDS[0]), f[lv])
    return (f, max(gaps)) if gaps else (None, min(float(x['full'].min()) for x in d))


def paint_each(rid, part, P, kind):
    """paint(), body by body"""
    from scipy.spatial import cKDTree
    kd = cKDTree(P); full = meshes(rid, 'full')[part]; lab = {lv: body_of(rid, part, lv) for lv in LEVELS}
    d = {lv: kd.query(meshes(rid, lv)[part]['v'])[0] for lv in LEVELS}; f = {lv: np.full(len(d[lv]), GAP_MAX) for lv in LEVELS}; gaps = []
    if content_id(part) in REACH:
        way, share = REACH[content_id(part)]; along = {lv: meshes(rid, lv)[part]['v'] @ np.array(way, float) for lv in LEVELS}
        for b in np.unique(lab['full']):
            t = along['full'][lab['full'] == b]; at = t.min() + share * (t.max() - t.min())
            for lv in LEVELS:
                k = lab[lv] == b; past = (along[lv][k] - at) * (1 if kind == 'origin' else -1)
                d[lv][k] = np.where(past > 0, np.maximum(d[lv][k], GAP_MAX / 2 + past), d[lv][k])
    for b in np.unique(lab['full']):
        gap = float(d['full'][lab['full'] == b].min())
        if gap > GAP_MAX:
            continue
        gaps.append(gap)
        for band in BANDS:
            one = np.where(lab['full'] == b, d['full'] - (gap + band), GAP_MAX)
            if region_area_mm2(full, one) >= MIN_MM2:
                break
        for lv in LEVELS:
            f[lv] = np.where(lab[lv] == b, d[lv] - (gap + band), f[lv])
    return (f, max(gaps)) if gaps else (None, float(d['full'].min()))


def paint_close(rid, part, targets, others, band):
    """paint() for the ends in CLOSE: by the way to the surface itself, not to its nearest point"""
    d = {}
    for bone, _ in targets:
        m = next(meshes(o, 'full')[bone] for o in others if bone in meshes(o, 'full')); surface = trimesh.Trimesh(m['v'] * 1000, m['f'], process=False)     # (mm: its tolerances are made for them)
        for lv in LEVELS:
            way = trimesh.proximity.closest_point(surface, meshes(rid, lv)[part]['v'] * 1000)[1] / 1000
            d[lv] = np.minimum(d.get(lv, way), way)
    gap = float(d['full'].min())
    return {lv: x - (gap + band) for lv, x in d.items()}, gap


def paint_line(part, kind, on):
    """paint() for the ends in BY_LINE. on(level): the part's points"""
    lines = [np.array(x) for x in read('tools/ear_muscles/ends.json')[content_id(part)][part[-1]][kind]]
    P = np.vstack([a + (b - a) * t for x in lines for a, b in zip(x, np.vstack([x[1:], x[-1:]])) for t in np.linspace(0, 1, 8)])
    return {lv: field_to(P, on(lv)) - BY_LINE[content_id(part), kind] for lv in LEVELS}, 0.0


def shown_mm2(mesh, f):
    """the area (mm2) the app paints of a field: where the field, taken evenly across each triangle, is below zero"""
    F, v = mesh['f'], mesh['v']; a = f[F]; ins = a < 0; n = ins.sum(1); r = np.arange(len(F))
    A = 0.5 * np.linalg.norm(np.cross(v[F[:, 1]] - v[F[:, 0]], v[F[:, 2]] - v[F[:, 0]]), axis=1)
    k = np.where(n == 1, ins.argmax(1), (~ins).argmax(1)); x, y, z = a[r, k], a[r, (k + 1) % 3], a[r, (k + 2) % 3]       # (the corner that stands alone)
    with np.errstate(divide='ignore', invalid='ignore'):
        s = (x / (x - y)) * (x / (x - z))
    return float((A * np.select([n == 3, n == 1, n == 2], [1.0, s, 1 - s], 0.0)).sum() * 1e6)


def paint_border(rid, part, top=None):
    """{lv: field} of the band along a flat muscle's border on the middle line (SPINE_BORDER), or None. top: along its upper border,
    where that lies nearer than OCCIPUT to these points"""
    along, across, sign = (1, 0, -1 if part.endswith('_r') else 1) if top is None else (0, 1, -1); out, on = {}, None
    for lv in LEVELS:
        m = meshes(rid, lv)[part]; v, f = m['v'], m['f']; e = np.unique(np.sort(np.concatenate([f[:, [0, 1]], f[:, [1, 2]], f[:, [2, 0]]]), axis=1), axis=0)
        a, b = v[e[:, 0]], v[e[:, 1]]; at = np.arange(v[:, along].min() + 0.0005, v[:, along].max(), 0.001); edge = np.full((len(at), 3), np.nan)
        for i, y in enumerate(at):      # (the border's place on each plane across it: the outermost of the places where the plane cuts the muscle's edges)
            k = (a[:, along] - y) * (b[:, along] - y) < 0; s = (y - a[k, along]) / (b[k, along] - a[k, along]); cut = a[k] + (b[k] - a[k]) * s[:, None]
            if len(cut):
                edge[i] = cut[np.argmin(cut[:, across] * sign)]
        far = edge[:, across] * sign
        if on is None:      # (the stretch the full model has, on every level)
            ok = np.nan_to_num(far, nan=1.0) < MIDLINE if top is None else np.nan_to_num(far, nan=1.0) < np.nanmin(far) + 0.012
            if top is not None:
                ok &= field_to(top, np.nan_to_num(edge)) < OCCIPUT
            if not ok.any():
                return None
            on = at[ok].min(), at[ok].max()
        ok = np.isfinite(far) & (at >= on[0]) & (at <= on[1])
        out[lv] = np.maximum(v[:, across] * sign - np.interp(v[:, along], at[ok], far[ok]) - BORDER, np.maximum(on[0] - v[:, along], v[:, along] - on[1]) - 0.001)
    return out


def tidy(m, f, least=0.1):
    """a painted area with an even edge (the distances taken evenly over neighbouring points: over wide triangles they jump) and
    without the scraps beside it: pieces smaller than this share of the largest one"""
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    _, same = np.unique(np.round(m['v'], 6), axis=0, return_inverse=True); same = same.ravel(); n = int(same.max()) + 1
    t = same[m['f']]; e = np.vstack([t[:, :2], t[:, 1:], t[:, [2, 0]]]); W = coo_matrix((np.ones(2 * len(e)), (np.r_[e[:, 0], e[:, 1]], np.r_[e[:, 1], e[:, 0]])), shape=(n, n)).tocsr()
    g = np.zeros(n); g[same] = np.clip(f, -0.01, 0.01); was = shown_mm2(m, f)
    for _ in range(2):
        g = (g + W @ g / np.maximum(np.asarray(W.sum(axis=1)).ravel(), 1)) / 2
    even = np.where(np.abs(f) < 0.01, g[same], f)      # (far off the edge its own value: cut short, it gives long triangles teeth)
    f = even if shown_mm2(m, even) > 0.7 * was else f
    k = np.zeros(n, bool); k[same[f < 0]] = True; e = e[k[e].all(axis=1)]
    lab = connected_components(coo_matrix((np.ones(len(e)), (e[:, 0], e[:, 1])), shape=(n, n)), directed=False)[1][same]; ids = np.unique(lab[k[same]])
    size = np.array([shown_mm2(m, np.where(lab == b, f, 0.001)) for b in ids]); out = f.copy()
    for b in ids[size < least * size.max()] if len(ids) else []:
        out[lab == b] = np.maximum(out[lab == b], 0.0002)
    return out


def paint_bones(rid, part, targets, points, kind):
    """paint(), bone by bone (EACH_BONE), only at the free end of each slip where FREE_END says so"""
    of, got, least = {}, [], None; entity = content_id(part)
    for bone, mark in targets:
        P = points(bone, None if (entity, kind) in WHOLE_BONE else mark.replace(*INSTEAD[entity, kind]) if mark and (entity, kind) in INSTEAD else mark)
        if P is not None:
            of.setdefault(bone, []).append(P)
    other = [points(*x) for x in attachments(entity, part, [])[0]['insertion' if kind == 'origin' else 'origin']] if (entity, kind) in FREE_END else []
    far = {lv: field_to(np.vstack([P for P in other if P is not None]), meshes(rid, lv)[part]['v']) for lv in LEVELS} if other else None
    for bone, P in of.items():
        P = np.vstack(P); rib = bone.startswith('rib_'); end = far and rib
        f, gap = lying(rid, part, P, ON_BOTH if end else WIDER.get((entity, kind))); least = gap if least is None else min(least, gap)
        if f is None or gap > NEAR:
            continue
        if entity in BY_BODY:
            f = by_body(rid, part, P, BY_BODY[entity], rib)
        if end:
            v = meshes(rid, 'full')[part]['v']; tip = v[np.argmax(np.where(field_to(P, v) < gap + BANDS[0], far['full'], -1))]
            f = {lv: np.maximum(f[lv], np.linalg.norm(meshes(rid, lv)[part]['v'] - tip, axis=1) - FREE_END[entity, kind]) for lv in LEVELS}
        got.append({lv: tidy(meshes(rid, lv)[part], f[lv]) for lv in LEVELS})
    return ({lv: np.min([f[lv] for f in got], axis=0) for lv in LEVELS} if got else None), least


def by_body(rid, part, P, band, one):
    """the part's surface on these points, every closed body of it (one: only the closest) by its own closest gap"""
    d = {lv: field_to(P, meshes(rid, lv)[part]['v']) for lv in LEVELS}; lab = {lv: body_of(rid, part, lv) for lv in LEVELS}
    gap = sorted((d['full'][lab['full'] == b].min(), b) for b in np.unique(lab['full'])); gap = [(g, b) for g, b in gap if g <= NEAR][:1 if one else None]
    return {lv: np.select([lab[lv] == b for _, b in gap], [d[lv] - (g + band) for g, _ in gap], 0.1) for lv in LEVELS}


def paint_skin(rid, part):
    """the ends of all its bodies that lie in the skin"""
    way = np.array(REACH[content_id(part)][0], float); at, f = {}, {}
    t = {lv: meshes(rid, lv)[part]['v'] @ way for lv in LEVELS}; lab = {lv: body_of(rid, part, lv) for lv in LEVELS}
    for b in np.unique(lab['full']):
        own = t['full'][lab['full'] == b]; at[b] = own.max() - IN_SKIN * (own.max() - own.min())
    for lv in LEVELS:
        f[lv] = np.array([at[b] for b in lab[lv]]) - t[lv]
    return f, 0.0


def paint(rid, part, targets, others, kind=None):
    """{lv: field} of the part's surface lying on the targets ([(bone part, mark)]), or None, and the gap (m)."""
    if targets == [(SKIN, None)]:
        return paint_skin(rid, part)

    def points(bone, mark):
        p = target_points(bone, mark) if not bone.startswith(SOFT_ENDS) else soft_points(others, bone, mark) if mark != OVER else \
            soft_points([k for k, r in REG.items() if r.get('layer_of')], bone)
        # (a bone with only its right side built, the arm: mirrored for a left muscle)
        return p * np.array([-1.0, 1.0, 1.0]) if p is not None and part.endswith('_l') and bone.endswith('_r') else p
    if content_id(part) in AT_RIM and kind:
        return paint_rim(rid, part, targets, others, kind, points)
    if (content_id(part), kind) in BY_LINE:
        return paint_line(part, kind, lambda lv: meshes(rid, lv)[part]['v'])
    if (content_id(part), kind) in CLOSE:
        return paint_close(rid, part, targets, others, CLOSE[content_id(part), kind])
    entity = content_id(part)
    if entity in SPINE_BORDER and kind == 'origin':      # (the border on the spine, and what lies on other bones than the vertebrae: the occipital bone, iliac crest, ribs)
        f = paint_border(rid, part); rest = [(b, m) for b, m in targets if not b.startswith(('vertebra_', 'axis', 'atlas'))]
        skull = [points(b, m) for b, m in rest if b == 'occipital_bone']; g = paint_border(rid, part, np.vstack(skull)) if skull else None
        rest = [x for x in rest if x[0] != 'occipital_bone']; h, gap = paint_bones(rid, part, rest, points, kind) if rest else (None, 0.0)
        some = [x for x in (f, g, h) if x]
        return ({lv: np.min([x[lv] for x in some], axis=0) for lv in LEVELS} if some else None), gap
    if entity in EACH_BONE and kind:
        return paint_bones(rid, part, targets, points, kind)
    at = [str(mark or '').startswith('at:') for _, mark in targets]      # (tools/sheets/landmarks.py names a stretch of the ulna's back border by its two heights)
    pts, joints = [[p for p in (points(bone, mark) for (bone, mark), j in zip(targets, at) if j == one) if p is not None] for one in (False, True)]
    if not pts and not joints:
        return None, None
    if content_id(part) in ROW_BY_ROW and kind:
        return paint_rows(rid, part, pts, kind)
    if content_id(part) in EACH_BODY:
        return paint_each(rid, part, np.vstack(pts), kind)
    # (each joint that the textbook names has its own patch, by the muscle's closest gap to that joint: by one gap for all of
    # them only the joint it touches had one)
    got = [lying(rid, part, P) for P in [np.vstack(pts)] * bool(pts) + joints]
    fields = [f for f, _ in got if f]
    if not fields:
        return None, min(gap for _, gap in got)
    return {lv: np.min([f[lv] for f in fields], axis=0) for lv in LEVELS}, min(gap for f, gap in got if f)


def lying(rid, part, P, touch=None):
    """{lv: field} of the part's surface that lies on these points, by its closest gap to them (touch: a band of its own past it), or
    None, and the gap"""
    fulls = meshes(rid, 'full')[part]
    gap = float(field_to(P, fulls['v']).min())
    if gap > GAP_MAX:
        return None, gap
    d = {lv: field_to(P, meshes(rid, lv)[part]['v']) for lv in LEVELS}
    for band in [touch] if touch else BANDS:   # (a sliver too small to see or tap: the band grows)
        f = {lv: d[lv] - (gap + band) for lv in LEVELS}
        if region_area_mm2(fulls, f['full']) >= MIN_MM2:
            break
    # (a light model comes near the bone with few of its points, and the same band can leave it a sliver: its band grows until it
    # shows LEAST of what the full model shows)
    want = LEAST * shown_mm2(fulls, f['full'])
    for lv in LEVELS[1:]:
        for more in [b for b in BANDS if b > band]:
            if shown_mm2(meshes(rid, lv)[part], f[lv]) >= want:
                break
            f[lv] = d[lv] - (gap + more)
    return f, gap


def source_split(work, part):
    """Per full-model vertex: the index of the Z-Anatomy object (of the part's source list) it came from."""
    raw = np.load(os.path.join(work, 'raw.npz'))
    rep = json.load(open(os.path.join(work, 'raw_report.json')))[part]
    v = raw[part + '__v']
    owner = np.concatenate([np.full(o['vertices'], i) for i, o in enumerate(rep)])
    return v, owner, [o['object'] for o in rep]


def head_by_body(rid, part, head):
    """a head that is a closed body of its own (HEAD_BODIES): inside on that body (- 1 mm), outside on the others (+ 1 mm)"""
    out = {}; order = HEAD_BODIES[content_id(part)]
    if content_id(part) in MIXED:
        return {lv: f[:, order.index(head)] for lv, f in head_shown(rid, part).items()}
    for lv in LEVELS:
        m = meshes(rid, lv)[part]; lab = bodies(m); down = downwards(m, lab)
        if len(down) != len(order):
            return None
        out[lv] = np.where(lab == down[order.index(head)], -0.001, 0.001)
    return out


def downwards(m, lab):
    return sorted(np.unique(lab), key=lambda b: -m['v'][lab == b][:, 1].mean())


SHOWN = {}


def head_shown(rid, part):
    """per level and vertex, for every head of a muscle in MIXED: how far (metres, - inside) the place is from the line where that head
    ends. The points of a body that no other body covers vote for their head, with the skin they stand for, on the points round
    them that face the same way; where two heads have the same share the line runs. So the islands in which one body comes
    through the other go to the one that shows all round them, and both sides of a border are cut along one line"""
    if (rid, part) in SHOWN:
        return SHOWN[rid, part]
    from scipy.spatial import cKDTree
    wide = MIXED[content_id(part)]; m = meshes(rid, 'full')[part]; lab = bodies(m); down = downwards(m, lab); assert len(down) == len(HEAD_BODIES[content_id(part)])
    n = m['n'] / (np.linalg.norm(m['n'], axis=1, keepdims=True) + 1e-12); t = m['v'][m['f']]; size = np.zeros(len(n)); np.add.at(size, m['f'].ravel(), np.repeat(np.linalg.norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]), axis=1) / 6, 3))
    free = np.ones(len(n), bool)
    for b in down:
        rest = trimesh.Trimesh(m['v'], m['f'][lab[m['f'][:, 0]] != b], process=False); i = np.flatnonzero(lab == b)
        q, ray, _ = rest.ray.intersects_location(m['v'][i] + n[i] * 5e-5, n[i], multiple_hits=False); free[i[ray[np.linalg.norm(q - m['v'][i[ray]], axis=1) < wide]]] = False
    at = np.flatnonzero(free); tree = cKDTree(m['v'][at]); which = np.array([down.index(b) for b in lab[at]]); out = {}
    for lv in LEVELS:
        d = meshes(rid, lv)[part]; k = d['n'] / (np.linalg.norm(d['n'], axis=1, keepdims=True) + 1e-12); own = body_of(rid, part, lv); f = np.zeros((len(k), len(down)))
        for j, near in enumerate(tree.query_ball_point(d['v'], 3 * wide)):
            near = np.array(near, int); w = np.exp(-((m['v'][at[near]] - d['v'][j]) ** 2).sum(1) / (2 * wide ** 2)) * size[at[near]] * np.maximum(n[at[near]] @ k[j], 0) if len(near) else np.zeros(0)
            vote = np.bincount(which[near], w, len(down)) if w.sum() > 0 else np.arange(len(down)) == down.index(own[j]); vote = vote / vote.sum()
            f[j] = [(max(np.delete(vote, h)) - vote[h]) * 1.25 * wide for h in range(len(down))]
        out[lv] = f
    SHOWN[rid, part] = out; return out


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


def clear(m, at, look):
    """which of these points of a part the part itself does not hide from someone looking at it from that side"""
    o = m['v'][at] + look * 0.001; a, b, c = (m['v'][m['f'][:, k]] for k in range(3)); e1, e2 = b - a, c - a; h = np.cross(look, e2); d = (e1 * h).sum(1); ok = np.abs(d) > 1e-14; d = np.where(ok, d, 1.0); out = np.ones(len(at), bool)
    for i, p in enumerate(o):
        s = p - a; u = (s * h).sum(1) / d; q = np.cross(s, e1); v = (q @ look) / d; t = (e2 * q).sum(1) / d; out[i] = not (ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 0)).any()
    return out


def store(rid, part, f_by_lv, ci, z=Z, look=None):
    """The mark (all levels) and the record's point/normal for one painted piece; None when empty."""
    mkd = {'z': z, 'k': K, 'c': ci % 12}; span = rid in SHEETS or content_id(part) in OUTLINE or content_id(part) in MIXED or content_id(part) in SPINE_BORDER | EACH_BONE | LINED
    for lv in LEVELS:
        m = meshes(rid, lv)[part]
        f = f_by_lv[lv]
        reg = region_from_field(m, f, soft_mm=1.0, span=span)
        grow = 0
        while lv != 'full' and not reg and grow < 6:
            grow += 1
            reg = region_from_field(m, f - grow * 0.001, soft_mm=1.0, span=span)
        if not reg:
            return None, None
        mkd[lv] = reg
    mf = meshes(rid, 'full')[part]
    p, n = spot(mf, f_by_lv['full'], part, look)
    if p is None:
        return None, None
    mkd['a'] = [[*r5(p), *[round(float(x), 3) for x in n]]]
    mkd['mm2'] = round(region_area_mm2(mf, f_by_lv['full']), 1)
    return mkd, (p, n)


def spot(mf, f, part, look=None):
    """where an area's name stands on the full model, and which way the skin faces there: the middle of the area, or of what of it faces
    `look` (LOOK) with nothing of the muscle itself in front"""
    inside = np.nonzero(f < 0)[0]
    if not len(inside):
        return None, None
    c = mf['v'][inside].mean(axis=0)
    real = inside[np.abs(mf['n'][inside] - [0, 1, 0]).max(axis=1) > 1e-6]   # (a point whose faces cancel each other has the bake's stand-in normal)
    pick = real if len(real) else inside
    if look:
        near = np.array(look[3:], float) * (-1 if part.endswith('_l') else 1, 1, 1) if len(look) > 3 else None
        look = np.array(look[:3], float) * (-1 if part.endswith('_l') else 1, 1, 1); look /= np.linalg.norm(look); facing = mf['n'][pick] @ look
        free = facing > facing.max() - 0.1; free[free] = clear(mf, pick[free], look); pick = pick[free] if free.any() else pick[facing > facing.max() - 0.1]; c = mf['v'][pick].mean(axis=0) if near is None else near
    vi = pick[np.argmin(np.linalg.norm(mf['v'][pick] - c, axis=1))]
    return mf['v'][vi], mf['n'][vi] / (np.linalg.norm(mf['n'][vi]) + 1e-12)


def pins(rid):
    """the names of the areas in LOOK put on the side they are best seen from, by the areas as they are stored, and every head under the
    ends of its muscle (a head painted before that rule hid them); nothing is painted"""
    _, folder = model_paths(rid); L, R = (read(os.path.join(folder, x)) for x in ('landmarks.json', 'landmark_regions.json')); done = []
    for l in L['landmarks']:
        cid = l['id'].split('@')[0]
        if cid not in LOOK or l.get('source_label') != TAG:
            continue
        mf = meshes(rid, 'full')[l['part']]; mark = R['marks'][l['id']]; p, n = spot(mf, field_of_mark(mf, mark['full']), l['part'], LOOK[cid]); at = [[*r5(p), *[round(float(x), 3) for x in n]]]
        if mark['a'] != at:
            mark['a'] = at; l.update(p=at[0][:3], n=at[0][3:]); done.append(l['id'])
    SUB = read(f'content/{rid}/subparts.json') if os.path.exists(os.path.join(ROOT, 'content', rid, 'subparts.json')) else {}
    heads = {f'{content_id(e)}.{h["id"]}' for e, hs in SUB.items() if isinstance(hs, list) for h in hs}
    for k, mark in R['marks'].items():
        if k.split('@')[0] in heads and mark['z'] == Z:
            mark['z'] = Z - 0.1; done.append(k)
    if done:
        write_landmarks(L, os.path.join(folder, 'landmarks.json')); write(R, os.path.join(folder, 'landmark_regions.json'))
    return done


def said(f):
    return {'vi': f['text']['vi'], 'en': f['text']['en'], 'facts_in_text': [f['id']]}


lower_first = attach_names.lower_first


# from where an area is best looked at (card id: that way, for the right side; the page opens a landmark facing the place its name
# stands on), and, where the middle of a bent area is no good place for its name, the place (three more numbers, m). Without an
# entry the name stands in the middle of the area, whichever way the muscle faces there
LOOK = {'muscle.semispinalis.origin': (-0.6, 0.0, -0.8), 'muscle.trapezius.insertion': (-0.35, 0.6, -0.7),
        **{f'{m}.origin': (0.0, 0.0, -1.0) for m in sorted(SPINE_BORDER)},
        'muscle.pectoralis_major.origin': (0.35, 0.15, 0.9, -0.02, 1.32, 0.1), 'muscle.pectoralis_major.insertion': (-0.6, 0.0, 0.8),
        'muscle.pectoralis_major.clavicular_head': (-0.2, 0.0, 1.0), 'muscle.pectoralis_major.sternocostal_head': (-0.2, 0.0, 1.0),
        'muscle.pectoralis_major.abdominal_part': (-0.4, 0.0, 0.9),
        'muscle.trapezius.muscle.trapezius.descending_part': (-0.35, 0.1, -0.9), 'muscle.trapezius.muscle.trapezius.transverse_part': (0.0, 0.2, -1.0),
        'muscle.trapezius.muscle.trapezius.ascending_part': (0.0, 0.0, -1.0),
        'muscle.levatores_costarum.muscle.levatores_costarum.breves': (-0.25, 0.1, -1.0), 'muscle.levatores_costarum.muscle.levatores_costarum.longi': (-0.25, 0.1, -1.0),
        'muscle.levator_ani.muscle.levator_ani.pubococcygeus': (0.3, 1.0, 0.0), 'muscle.levator_ani.muscle.levator_ani.puboanalis': (-0.3, -1.0, 0.0),
        'muscle.levator_ani.muscle.levator_ani.iliococcygeus': (0.3, 1.0, 0.0), 'muscle.levator_ani.muscle.levator_ani.tendinous_arch': (-0.8, 0.6, 0.2),
        'muscle.orbicularis_oculi.orbital_part': (-0.25, 0.0, 1.0), 'muscle.orbicularis_oculi.palpebral_part': (-0.25, 0.0, 1.0),
        'muscle.masseter.superficial_part': (-1.0, 0.0, 0.25), 'muscle.masseter.deep_part': (-1.0, 0.1, -0.2),
        'muscle.lateral_pterygoid.superior_head': (-1.0, 0.2, 0.1), 'muscle.lateral_pterygoid.inferior_head': (-1.0, -0.1, 0.2),
        'muscle.gastrocnemius.medial_head': (0.0, 0.0, -1.0), 'muscle.gastrocnemius.lateral_head': (0.0, 0.0, -1.0),
        # the muscles of the ear: from where the page looks at them when they are picked, from the side and above, so that both ends bear their names
        **{f'muscle.{m}.{e}': (-0.8, 0.58, -0.15) for m in ('tensor_tympani', 'stapedius') for e in ('origin', 'insertion')}, 'muscle.auricularis_superior.origin': (-0.8, 0.58, -0.1), 'muscle.auricularis_superior.insertion': (-0.8, 0.58, -0.1),
        'muscle.auricularis_anterior.origin': (-0.8, 0.3, 0.4), 'muscle.auricularis_anterior.insertion': (-0.8, 0.3, 0.4), 'muscle.auricularis_posterior.origin': (-0.8, 0.4, -0.4), 'muscle.auricularis_posterior.insertion': (-0.8, 0.4, -0.4),
        **{f'muscle.{m}_hallucis{h}': (0.0, -1.0, 0.0) for m, h in (('flexor', '_brevis.medial_head'), ('flexor', '_brevis.lateral_head'), ('adductor', '.oblique_head'), ('adductor', '.transverse_head'))}}


# ---------------------------------------------------------------- one region
def build(rid, work, only=()):
    ends = {}   # (a part named with an end, "muscle.x_r:origin": that end alone; with none: every piece of the part)
    for o in only:
        part, _, end = o.partition(':')
        ends.setdefault(part, set()).update([end] if end else [])
    only = set(ends)
    reg = REG[rid]
    _, folder = model_paths(rid)
    man = read(reg['manifest'])
    others = [rid] + [k for k, r in REG.items() if r.get('status') == 'member' and r.get('layer_of') == reg.get('layer_of') and k != rid]
    Cf = read(f'content/{rid}/cards.json')
    kept_cards = Cf['cards']
    Cf['cards'] = [c for c in Cf['cards'] if c.get('source') != TAG]
    C = {c['id']: c for c in Cf['cards']}
    subp_path = os.path.join(ROOT, 'content', rid, 'subparts.json')
    SUB = read(f'content/{rid}/subparts.json') if os.path.exists(subp_path) else {}
    L = read(os.path.join(folder, 'landmarks.json'))
    R = read(os.path.join(folder, 'landmark_regions.json'))
    kept_marks, colour = L['landmarks'], {k: m.get('c') for k, m in R['marks'].items()}
    L['landmarks'] = [l for l in L['landmarks'] if l.get('source_label') != TAG]
    mine = set()
    cards, report, ci = {}, [], 0
    for p in man['parts']:
        part, layer = p['id'], p.get('layer') or reg['layers'][0]
        if only and part not in only:
            continue
        entity = content_id(part)
        mc = C.get(entity)
        mvi, men = (mc['names']['vi'], mc['names']['en']) if mc else (p.get('vi', entity), p.get('en', entity))
        sources = p.get('source_object') or []
        sources = sources if isinstance(sources, list) else [x.strip() for x in sources.split(', ')]
        pieces = []   # (card id, names, depth, field, facts, how)
        # (an aponeurosis kept in the muscle layer, card type "aponeurosis": attachments as a ligament's, "chỗ bám")
        if layer == 'muscle' and (mc or {}).get('type') != 'aponeurosis':
            att, how, facts = attachments(entity, part, sources, rid)
            for kind, vi_word, en_word in (('origin', 'nguyên ủy', 'origin'), ('insertion', 'bám tận', 'insertion')):
                if ends.get(part) and kind not in ends[part]:
                    continue
                if not att[kind]:
                    report.append(f'{part}: no {kind} named anywhere')
                    continue
                f, gap = paint(rid, part, att[kind], others, kind)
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
                if f is None or gap > HELD:
                    continue
                bc = C.get(content_id(bone)) or {}
                bvi, ben = bone_names(content_id(bone))
                pieces.append((f'{entity}.attachment_{content_id(bone)}', attach_names.attachment_names(mvi, men, bvi, ben),
                               'core', f, [], 'contact'))
        for h in SUB.get(part, []) + SUB.get(entity, []):
            own = h['id'] in HEAD_BODIES.get(entity, ())
            if ends.get(part) and 'heads' not in ends[part] or (only and not own and not os.path.exists(os.path.join(work, 'raw.npz'))):
                break   # (a head is read off the raw source alone, no row moves it: without the source it stays as stored)
            f = head_by_body(rid, part, h['id']) if own else head_fields(rid, part, h['source_object'], work)
            if f is None:
                report.append(f'{part}: head {h["id"]}: object {h["source_object"]} not in the part')
                continue
            vi = h['vi'] if h.get('own_name') or lower_first(mvi) in h['vi'] else f'{h["vi"]} {lower_first(mvi)}'
            en = h['en'] if h.get('own_name') or lower_first(men) in h['en'] else f'{h["en"]} of {lower_first(men)}'
            says = [x for x in (fact(rid, i) for i in h.get('facts', [])) if x and x.get('status') == 'cross_checked']
            pieces.append((f'{entity}.{h["id"]}', (vi, en), h.get('depth', 'core'), f, says, HEAD))
        for cid, (vi, en), depth, f, facts, how in pieces:
            mkd, pn = store(rid, part, f, ci, Z - 0.1 if how == HEAD else Z, LOOK.get(cid))   # (a head is painted over its whole length: under the ends)
            ci += 5
            if mkd is None:
                report.append(f'{part}: {cid}: empty on a level')
                continue
            lid = cid if part.endswith('_r') or not part.endswith(('_r', '_l')) else f'{cid}@{part}'
            if only and colour.get(lid) is not None:
                mkd['c'] = colour[lid]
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
    said_anew = False
    if only:   # (the records made anew take the old ones' places; every other one stays)
        fresh = {l['id']: l for l in L['landmarks'] if l['id'] in mine}
        L['landmarks'] = [fresh.pop(l['id'], l) for l in kept_marks] + list(fresh.values())
        old = {c['id']: c for c in kept_cards}
        for k, c in cards.items():   # (a card of a named part keeps its place and names, and says what its rows say now)
            if k in old and any(old[k].get(key) != c[key] for key in ('text', 'facts', 'found_by')):
                old[k].update({key: c[key] for key in ('text', 'facts', 'found_by')})
                said_anew = True
        Cf['cards'] = kept_cards
        cards = {k: c for k, c in cards.items() if k not in old}
    for k in [] if only else [k for k in R['marks'] if k not in mine and k.split('@')[0].startswith(tuple(content_id(p['id']) + '.' for p in man['parts']))]:
        if not any(l['id'] == k for l in L['landmarks']):
            del R['marks'][k]
    Cf['cards'] += list(cards.values())
    write_landmarks(L, os.path.join(folder, 'landmarks.json'))
    write(R, os.path.join(folder, 'landmark_regions.json'))
    if not only or cards or said_anew:
        write(Cf, f'content/{rid}/cards.json')
    if isinstance(man.get('landmarks'), dict) and 'count' in man['landmarks']:
        man['landmarks']['count'] = len(L['landmarks'])
        write_pretty(man, reg['manifest'])
    return report, len(cards)


def bone_names(cid):
    # the app's own names of the part (its card's, else its entity's: the costal cartilages have no card each);
    # never its id: a part with no name stops the build (attach_names.py, 2026-12-22)
    return attach_names.bone_names(cid, BONE_REGIONS)


def say(rid):
    """an origin or insertion card without a sentence, or with none that its own view shows (away), takes the muscle's own checked
    line on that end (what a repaint gives it too), a head's card the facts that subparts.json names; nothing is painted"""
    Cf = read(f'content/{rid}/cards.json'); fact(rid, None); done = []; path = f'content/{rid}/subparts.json'
    heads = {f'{content_id(part)}.{h["id"]}': h['facts'] for part, hs in (read(path) if os.path.exists(os.path.join(ROOT, path)) else {}).items() for h in hs if h.get('facts')}
    for c in Cf['cards']:
        entity, _, kind = c['id'].rpartition('.'); has = c.get('text', {})
        if c.get('source') == TAG and c['id'] in heads:
            core = [said(FACTS[rid][i]) for i in heads[c['id']] if FACTS[rid][i].get('status') == 'cross_checked']
            if has.get('core') != core:
                c['text'] = {'core': core, 'extra': has.get('extra') or []}; c['facts'] = [i for x in core for i in x['facts_in_text']]; done.append(c['id'])
            continue
        if c.get('source') != TAG or kind not in ('origin', 'insertion') or (any(has.get(k) for k in ('core', 'extra')) and not away(c.get('facts', []), rid)):
            continue
        own = [f for f in FACTS[rid].values() if f.get('about') == entity and f.get('kind') == 'attachment' and f.get('relation') == kind and f.get('status') == 'cross_checked' and f['id'] not in c.get('facts', [])][:3]
        if own:
            c['text'] = {'core': (has.get('core') or []) + [said(x) for x in own], 'extra': has.get('extra') or []}; c['facts'] = c.get('facts', []) + [x['id'] for x in own]; done.append(c['id'])
    if done:
        write(Cf, f'content/{rid}/cards.json')
    return done


def main():
    args = sys.argv[1:]
    if '--pins' in args:
        for rid in [a for a in args if not a.startswith('-')]:
            done = pins(rid); print(f'{rid}: {len(done)} names of areas moved', *done)
        return
    if '--say' in args:
        for rid in [a for a in args if not a.startswith('-')]:
            done = say(rid); print(f'{rid}: {len(done)} origin, insertion and head cards got their sentence', *done)
        return
    only = set(args.pop(args.index('--only') + 1).split(',')) if '--only' in args else set()
    ids = [a for a in args if not a.startswith('-')]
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
        report, n = build(rid, w, only)
        print(f'{rid}: {n} landmark cards')
        print('\n'.join('  ' + r for r in report))


if __name__ == '__main__':
    main()
