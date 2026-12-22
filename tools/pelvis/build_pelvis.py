# Pelvis view (2026-12-17): builds every data file of the new region "pelvis" from the home regions' files, so the
# region stays a copy that can be made again whenever a home changes. Run after build_models.mjs:
#   python3 tools/pelvis/build_pelvis.py
# Reads:  models/pelvis/pelvis_<level>.glb (build_models.mjs), models/lower_limb/*, models/vertebral_column/*,
#         content/lower_limb/*, content/vertebral_column/*
# Writes: models/pelvis/{manifest,landmarks,landmark_regions,named_lines}.json,
#         content/pelvis/{pack,tree,cards,facts,tips,questions,relations,entities}.json, content/pelvis_spread.json,
#         and adds the pelvis to content/packs.json, content/index.json and content/sources.json.
# Guests: the hip bones' parts, landmarks and cards come from the lower limb (the left hip bone is the right one's
# mirror: its landmarks are "<id>@hip_bone_l" with card "<id>", the right keeps the leg's own ids, so notes and
# progress are shared); the sacrum's and the coccyx's from the vertebral column. The pelvis-wide items are new
# (pelvis_content.py, items.py).
import copy
import json
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(__file__))
from geom import (LEVELS, ROOT, dist_to_polyline, field_of_mark, load_meshes, nearest_vertex, r5, region_area_mm2,
                  region_from_field)
from items import arch_hip, brims, curve_points, region_verts
import pelvis_content as PC

J = lambda *p: os.path.join(ROOT, *p)


def read(*p):
    with open(J(*p), encoding='utf-8') as f:
        return json.load(f)


def write(obj, *p, compact=True):
    os.makedirs(os.path.dirname(J(*p)), exist_ok=True)
    with open(J(*p), 'w', encoding='utf-8') as f:
        if compact:
            json.dump(obj, f, ensure_ascii=False, separators=(',', ':') if p[0] == 'models' and 'regions' in p[-1] else (', ', ': '))
        else:
            json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def is_hip(i):
    return i == 'hip_bone' or i.startswith('hip_bone.')


def is_sc(i):
    return i in ('sacrum', 'coccyx') or i.startswith('sacrum.') or i.startswith('coccyx.')


MX = np.array([-1.0, 1.0, 1.0])


def mirror_anchor(a):
    return [round(-a[0], 5), a[1], a[2], round(-a[3], 3), a[4], a[5]]


# ------------------------------------------------------------------ models
def build_models(M):
    leg_m = read('models/lower_limb/manifest.json')
    sp_m = read('models/vertebral_column/manifest.json')
    rep = read('tools/pelvis/models_report.json')
    hip = next(p for p in leg_m['parts'] if p['id'] == 'hip_bone_r')
    hip_l = copy.deepcopy(hip)
    hip_l.update({'id': 'hip_bone_l', 'side': 'L', 'source_object': 'Hip bone.r, mirrored (x -> -x)'})
    # both sides are in this model: each row says which (as the ribs do)
    hip = copy.deepcopy(hip)
    hip.update({'vi': hip['vi'] + ' (phải)', 'en': hip['en'] + ' (right)'})
    hip_l.update({'vi': hip_l['vi'] + ' (trái)', 'en': hip_l['en'] + ' (left)'})
    b = hip['bbox']
    hip_l['bbox'] = {'min': [round(-b['max'][0], 6), b['min'][1], b['min'][2]], 'max': [round(-b['min'][0], 6), b['max'][1], b['max'][2]]}
    hip_l['center'] = [round(-hip['center'][0], 6), hip['center'][1], hip['center'][2]]
    parts = [hip, hip_l] + [copy.deepcopy(p) for p in sp_m['parts'] if p['id'] in ('sacrum', 'coccyx')]
    for p in parts:
        p['layer'] = 'bone'
    def box(level=None):
        bs = [rep[level][p] ['bbox'] for p in ('hip_bone_r', 'hip_bone_l', 'sacrum', 'coccyx')] if level else None
        return {'min': [round(min(x['min'][i] for x in bs), 6) for i in range(3)], 'max': [round(max(x['max'][i] for x in bs), 6) for i in range(3)]}
    levels = {}
    for level in ('low', 'medium', 'full'):
        r = rep[level]
        levels[level] = {'file': f'models/pelvis/pelvis_{level}.glb', 'triangles': sum(r[p]['triangles'] for p in r if p != 'bytes'),
                         'vertices': sum(r[p]['vertices'] for p in r if p != 'bytes'), 'bytes': r['bytes'], 'bbox': box(level)}
    m = {k: copy.deepcopy(v) for k, v in sp_m.items() if k not in ('parts', 'levels', 'ghost', 'landmarks', 'excluded', 'bbox', 'notes_v2', 'repairs')}
    m.update({'section': 'pelvis', 'data_version': '2026-12-17.1', 'bbox': box('full'), 'levels': levels, 'parts': parts,
              'excluded': [{'name': 'L4, L5, femurs', 'triangles': None, 'reason': 'not studied here (their own regions); no ghost yet', 'group': 'neighbours'}],
              'landmarks': {'file': 'models/pelvis/landmarks.json', 'count': 0},
              'repairs': {'about': 'none here: the parts are the home regions\' repaired meshes, copied (tools/pelvis/build_models.mjs)'},
              'notes_v2': 'A guest region (tools/pelvis): the right hip bone from the lower limb, the sacrum and the coccyx from the vertebral '
                          'column, each level copied as it is; the left hip bone is the right one mirrored (x -> -x), vertex and triangle '
                          'order kept, so the right bone\'s landmark regions fit it as they are. Same body frame as every region: nothing is '
                          're-centred. The model is a male body.'})
    m['ui_text'] = copy.deepcopy(sp_m['ui_text'])
    for k in [k for k in m['ui_text'] if k.startswith('region_') or k.startswith('group_')]:
        del m['ui_text'][k]
    m['ui_text']['title'] = {'en': 'Pelvis', 'vi': 'Khung chậu'}
    m['ui_text']['model_label'] = {'en': '3D pelvis (male). Drag to turn it; on the keyboard, arrow keys turn it and + or - zoom.',
                                   'vi': 'Khung chậu 3D (nam). Kéo để xoay; trên bàn phím, phím mũi tên để xoay, + hoặc - để phóng to, thu nhỏ.'}
    return m


# ------------------------------------------------------------------ landmarks
def build_landmarks(M):
    leg_l = read('models/lower_limb/landmarks.json')['landmarks']
    leg_r = read('models/lower_limb/landmark_regions.json')
    sp_l = read('models/vertebral_column/landmarks.json')['landmarks']
    sp_r = read('models/vertebral_column/landmark_regions.json')['marks']
    leg_marks = leg_r['marks']
    out_l, out_m = [], {}
    # the right hip bone: the leg's own records; the left: their mirror
    for l in leg_l:
        # (the leg's joints and spaces, tools/joint_marks/build.py, are the pelvis's own items here)
        if l['part'] != 'hip_bone_r' or l.get('card'):
            continue
        out_l.append(copy.deepcopy(l))
        out_m[l['id']] = copy.deepcopy(leg_marks[l['id']])
        left = copy.deepcopy(l)
        left.update({'id': l['id'] + '@hip_bone_l', 'card': l['id'], 'part': 'hip_bone_l',
                     'p': r5(np.array(l['p']) * MX), 'n': [round(-l['n'][0], 3), l['n'][1], l['n'][2]]})
        left.pop('source_label', None)
        out_l.append(left)
        mk = copy.deepcopy(leg_marks[l['id']])
        mk['a'] = [mirror_anchor(a) for a in mk['a']]
        out_m[left['id']] = mk
    for l in sp_l:
        if l['part'] in ('sacrum', 'coccyx'):
            out_l.append(copy.deepcopy(l))
            out_m[l['id']] = copy.deepcopy(sp_r[l['id']])
    new_l, new_m = pelvis_items(M, leg_marks, sp_r)
    return out_l + new_l, {**out_m, **new_m}, leg_r['palette']


def spots(mesh, f, k=1, covered=None):
    """Places for a region's name: inside vertices nearest the inside's middle, where no bone landmark is drawn over it
    (covered: a mask of the vertices inside the bone's own landmarks; the new items are drawn under those)."""
    inside = np.nonzero(f < 0)[0]
    if covered is not None and (~covered[inside]).any():
        inside = inside[~covered[inside]]
    if not len(inside):
        return []
    c = mesh['v'][inside].mean(axis=0)
    order = inside[np.argsort(np.linalg.norm(mesh['v'][inside] - c, axis=1))]
    out = []
    for i in order[:k]:
        p, n = mesh['v'][i], mesh['n'][i] / (np.linalg.norm(mesh['n'][i]) or 1)
        out.append([*r5(p), *[round(float(x), 3) for x in n]])
    return out


def pelvis_items(M, leg_marks, sp_marks):
    """The pelvis-wide items, one record per bone they lie on. Returns (landmark records, marks)."""
    lms, marks = [], {}
    # the brim and the arch: raw lines on the full level, snapped onto each level's own surface
    raw_brim = brims(M, leg_marks, 'full')
    raw_arch = {'hip_bone_r': arch_hip(M, leg_marks, 'full', -1), 'hip_bone_l': arch_hip(M, leg_marks, 'full', 1)}
    curve = lambda raw, part: {lv: [[r5(p) for p in curve_points(M[lv][part], raw)]] for lv in LEVELS}
    brim_c = {p: curve(raw_brim[p], p) for p in raw_brim}
    arch_c = {p: curve(raw_arch[p], p) for p in raw_arch}
    # the inlet's plane and middle (from the brim ring): "up" out of the lesser pelvis
    ring = np.vstack([np.array(brim_c[p]['full'][0]) for p in brim_c])
    centre = ring.mean(axis=0)
    _, _, vt = np.linalg.svd(ring - centre)
    up = vt[2] if vt[2][1] > 0 else -vt[2]

    def inner(mesh):
        """How much each vertex's normal faces the pelvis's own axis (the line through the inlet's middle along up)."""
        d = centre - mesh['v']
        d -= np.outer(d @ up, up)
        d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9
        n = mesh['n'] / (np.linalg.norm(mesh['n'], axis=1)[:, None] + 1e-9)
        return np.sum(n * d, axis=1)

    hips = ('hip_bone_r', 'hip_bone_l')
    from scipy.spatial import cKDTree

    def ring(mesh, f0, mm=3.0):
        """A copy of a bone landmark's region grown by mm all round: the joint or opening it stands for is drawn under
        the landmark and shows as a rim round it (its name sits on the rim), so a tap on the landmark still finds it."""
        inside = f0 < 0
        if not inside.any():
            return f0
        d, _ = cKDTree(mesh['v'][inside]).query(mesh['v'])
        return np.where(inside, -0.0015, d - mm / 1000.0)

    def covered_mask(part):
        mesh = M['full'][part]
        mask = np.zeros(len(mesh['v']), bool)
        src = leg_marks if part.startswith('hip_bone') else sp_marks
        home = 'hip_bone_r' if part.startswith('hip_bone') else part
        for lid, mk in src.items():
            if mk.get('k', 0) <= 0 or 'full' not in mk or 't' not in mk['full']:
                continue
            if part.startswith('hip_bone') and not lid.startswith('hip_bone.'):
                continue
            if not part.startswith('hip_bone') and not lid.startswith(part + '.'):
                continue
            mask |= field_of_mark(mesh, mk['full']) < 0
        return mask
    COVER = {p: covered_mask(p) for p in ('hip_bone_r', 'hip_bone_l', 'sacrum', 'coccyx')}
    sym_bottom = {}
    for part in hips:
        mx = MX if part == 'hip_bone_l' else np.ones(3)
        hr = M['full']['hip_bone_r']
        sym = hr['v'][region_verts(hr, leg_marks['hip_bone.symphysial_surface']['full'])] * mx
        sym_bottom[part] = sym[np.argmin(sym[:, 1])]
    coccyx_apex = np.array(sp_marks['coccyx.apex']['a'][0][:3])

    def field(card, part, level):
        mesh = M[level][part]
        v = mesh['v']
        own = lambda mid: field_of_mark(mesh, (leg_marks if mid.startswith('hip_bone') else sp_marks)[mid][level])
        if card == 'pelvis.pelvic_inlet':
            return dist_to_polyline(v, np.array(brim_c[part]['full'][0])) - 0.004
        if card == 'pelvis.pelvic_outlet':
            if part == 'coccyx':
                return np.linalg.norm(v - coccyx_apex, axis=1) - 0.006
            return dist_to_polyline(v, np.array(arch_c[part]['full'][0])) - 0.004
        if card == 'pelvis.subpubic_angle':
            return np.maximum(np.linalg.norm(v - sym_bottom[part], axis=1) - 0.012, dist_to_polyline(v, np.array(arch_c[part]['full'][0])) - 0.0045)
        if card == 'joint.pubic_symphysis':
            return ring(mesh, own('hip_bone.symphysial_surface'))
        if card == 'joint.sacroiliac':
            return ring(mesh, own('hip_bone.auricular_surface') if part in hips else own('sacrum.auricular_surface'))
        if card == 'space.greater_sciatic_foramen':
            return ring(mesh, own('hip_bone.greater_sciatic_notch'))
        if card == 'space.lesser_sciatic_foramen':
            return ring(mesh, own('hip_bone.lesser_sciatic_notch'))
        if card == 'joint.sacrococcygeal':
            return ring(mesh, own('sacrum.apex') if part == 'sacrum' else own('coccyx.base'), 2.0)
        if card in ('pelvis.greater_pelvis', 'pelvis.lesser_pelvis'):
            if part == 'sacrum':
                return own('sacrum.pelvic_surface')
            h = (v - centre) @ up
            # above or below the brim line itself, wherever the wall is: the height of the nearest brim point
            brim = np.array(brim_c[part]['full'][0])
            near = brim[np.argmin(np.linalg.norm(v[:, None, :] - brim[None, ::4, :], axis=2), axis=1) * 4]
            hb = (near - centre) @ up
            rel = h - hb
            facing = inner(mesh)
            if card == 'pelvis.greater_pelvis':
                return np.maximum(-(rel - 0.002), (0.3 - facing) * 0.01)
            low = (v[:, 1] - (np.min(v[:, 1]) + 0.012))   # not the tuberosity's underside
            return np.maximum.reduce([rel + 0.002, (0.3 - facing) * 0.01, -low])
        raise KeyError(card)

    # card -> the parts it lies on (both sides where it is paired); typical-area notes; drawn curves
    on = {
        'pelvis.greater_pelvis': hips, 'pelvis.lesser_pelvis': hips + ('sacrum',),
        'pelvis.pelvic_inlet': hips + ('sacrum',), 'pelvis.linea_terminalis': hips + ('sacrum',),
        'pelvis.pelvic_outlet': hips + ('coccyx',), 'pelvis.pubic_arch': hips, 'pelvis.subpubic_angle': hips,
        'joint.pubic_symphysis': hips, 'joint.sacroiliac': hips + ('sacrum',),
        'space.greater_sciatic_foramen': hips, 'space.lesser_sciatic_foramen': hips,
        'joint.sacrococcygeal': ('sacrum', 'coccyx'),
    }
    curves = {'pelvis.linea_terminalis': brim_c, 'pelvis.pubic_arch': arch_c}
    style = {  # z (drawing order, low first), k (3: line, 2: area, -1: a zone washed under the others), colour
        # (every new region is drawn under the bones' own landmarks, z < theirs; the zones under everything)
        'pelvis.greater_pelvis': (0.2, -1, 2), 'pelvis.lesser_pelvis': (0.3, -1, 9), 'pelvis.pelvic_inlet': (0.4, 2, 4),
        'pelvis.pelvic_outlet': (0.45, 2, 6), 'pelvis.subpubic_angle': (0.55, 2, 0), 'joint.pubic_symphysis': (0.6, 2, 1),
        'joint.sacroiliac': (0.6, 2, 3), 'space.greater_sciatic_foramen': (0.6, 2, 5), 'space.lesser_sciatic_foramen': (0.6, 2, 7),
        'joint.sacrococcygeal': (0.6, 2, 10), 'pelvis.linea_terminalis': (50, 3, 0), 'pelvis.pubic_arch': (51, 3, 8),
    }
    for card, parts in on.items():
        kind = PC.NEW[card][0]
        for part in parts:
            lid = f'{card}@{part}'
            z, k, c = style[card]
            mk = {'z': z, 'k': k, 'c': c}
            rec = {'id': lid, 'card': card, 'part': part, 'kind': kind, 'pos': 'G', 'source_label': 'made by tools/pelvis/build_pelvis.py',
                   'lod_gap_mm': {'medium': 0.0, 'low': 0.0}}
            if card in curves:
                cv = curves[card][part]
                rec['curve'] = cv
                pts = np.array(cv['full'][0])
                mid = pts[len(pts) // 2]
                mesh = M['full'][part]
                vi = nearest_vertex(mesh, mid)
                n = mesh['n'][vi] / (np.linalg.norm(mesh['n'][vi]) or 1)
                mk['a'] = [[*r5(mid), *[round(float(x), 3) for x in n]]]
                length = float(np.sum(np.linalg.norm(np.diff(pts, axis=0), axis=1)))
                mk['mm2'] = round(length * 1000 * 1.8, 1)
                # its region: one invisible triangle at the middle (the name and the pin sit there, js/curves.js)
                for lv in LEVELS:
                    m = M[lv][part]
                    # (a dot about 1 mm wide round the vertex nearest the middle, hidden under the tube)
                    f = np.linalg.norm(m['v'] - m['v'][nearest_vertex(m, mid)], axis=1) - 0.0008
                    mk[lv] = region_from_field(m, f, soft_mm=0.6)
                rec['p'], rec['n'] = mk['a'][0][:3], mk['a'][0][3:]
            else:
                fields = {lv: field(card, part, lv) for lv in LEVELS}
                packed = {lv: region_from_field(M[lv][part], fields[lv]) for lv in LEVELS}
                if any(p is None for p in packed.values()):
                    print('  (empty, left out)', lid, {lv: p is None for lv, p in packed.items()})
                    continue
                mk.update(packed)
                mk['a'] = spots(M['full'][part], fields['full'], 2, COVER[part])
                mk['mm2'] = round(region_area_mm2(M['full'][part], fields['full']), 1)
                rec['p'], rec['n'] = mk['a'][0][:3], mk['a'][0][3:]
            lms.append(rec)
            marks[lid] = mk
    return lms, marks


def build_named_lines():
    nl = read('models/lower_limb/named_lines.json')
    lines = []
    for ln in nl['lines']:
        if ln['part'] != 'hip_bone_r':
            continue
        lines.append(copy.deepcopy(ln))
        left = copy.deepcopy(ln)
        left['id'] = ln['id'] + '@hip_bone_l'
        left['part'] = 'hip_bone_l'
        left['points'] = [[round(-p[0], 5), p[1], p[2]] for p in ln['points']]
        lines.append(left)
    out = {k: v for k, v in nl.items() if k != 'lines'}
    out['section'] = 'pelvis'
    out['lines'] = lines
    return out


# ------------------------------------------------------------------ content
def build_content(landmark_ids):
    leg, sp = 'content/lower_limb', 'content/vertebral_column'
    keep = lambda i: is_hip(i) or is_sc(i)
    cards = [c for c in read(leg, 'cards.json')['cards'] if keep(c['id'])] + [c for c in read(sp, 'cards.json')['cards'] if keep(c['id'])]
    cards = copy.deepcopy(cards)
    for c in cards:
        if c['type'] == 'landmark':
            c['regions'] = ['pelvis']
        else:
            c['home'] = 'pelvis'
    # items whose outline the bones alone do not close (a ligament is not in the model yet): "the coloured area only marks its place"
    new_cards = [PC.group_card()] + [PC.lm_card(cid, *spec, on_model='placed' if cid in PC.NOTES else None) for cid, spec in PC.NEW.items()]
    for c in new_cards:
        if c['id'] == 'joint.sacrococcygeal':
            c['part'] = 'sacrum'
    cards += new_cards
    kept_ids = {c['id'] for c in cards}

    facts_all = read(leg, 'facts.json')['facts'] + read(sp, 'facts.json')['facts']
    want = set()
    for c in cards:
        want.update(c.get('facts', []))
        for depth in ('core', 'extra'):
            for row in c.get('text', {}).get(depth, []):
                want.update(row.get('facts_in_text', []))
    rel_all = read(leg, 'relations.json')['relations'] + read(sp, 'relations.json')['relations']
    # a joint row whose partner bone is not in this model (hip joint: femur; lumbosacral joint: L5) is left out
    rels = [r for r in rel_all if (r.get('b') in kept_ids or r.get('a') in kept_ids) and all(w in kept_ids for w in r.get('with', []))]
    for r in rels:
        if r.get('fact'):
            want.add(r['fact'])
    q_all = read(leg, 'questions.json')['questions'] + read(sp, 'questions.json')['questions']
    entity_ids = set(read('content/index.json')['entities'])

    def q_ok(q):
        if q['item'] not in kept_ids:
            return False
        for o in q.get('options', []):
            if o in entity_ids and o not in kept_ids:
                return False
        return True
    # muscle-attachment questions belong to the limb view (the muscles' own cards are there)
    questions = [copy.deepcopy(q) for q in q_all if q_ok(q) and q.get('template') != 'attachment' and '.attachment' not in q['id']]
    for q in questions:
        want.update(q.get('facts', []))
        if q.get('fact'):
            want.add(q['fact'])
        want.update(v for v in q.get('why', {}).values() if isinstance(v, str))
    facts = [copy.deepcopy(f) for f in facts_all if f['id'] in want or f['about'] in kept_ids]
    for f in facts:
        f['neighbours'] = [n for n in f.get('neighbours', []) if n in kept_ids]
    facts += copy.deepcopy(PC.FACTS)
    muscles = []
    for src in (read(leg, 'facts.json'), read(sp, 'facts.json')):
        for m in src.get('muscles', []):
            if any(s in kept_ids for s in m.get('sites', [])):
                muscles.append(copy.deepcopy(m))

    # new items' questions: tap it on the model, and which one is highlighted (four pelvis-wide items)
    new_ids = list(PC.NEW)
    fx = {f['id']: f for f in PC.FACTS}
    for i, cid in enumerate(new_ids):
        spec = PC.NEW[cid]
        names = {'vi': spec[2], 'en': spec[4]}
        questions.append({'item': cid, 'depth': spec[1], 'id': f'point_it.identity:{cid}', 'kind': 'point_it', 'template': 'identity', 'facts': [],
                          'prompt': {'vi': f'Chạm vào: {names["vi"]}', 'en': f'Tap: {names["en"]}'}})
        others = [x for x in new_ids if x != cid and PC.NEW[x][0] == spec[0]]
        opts = [cid] + [others[(i + k) % len(others)] for k in range(3)]
        questions.append({'item': cid, 'depth': spec[1], 'id': f'mcq.identity:{cid}', 'kind': 'mcq', 'template': 'identity', 'facts': [spec[5][0]],
                          'prompt': {'vi': 'Phần được tô sáng là gì?', 'en': 'What is the highlighted part?'},
                          'options': opts, 'why': {o: PC.NEW[o][5][0] for o in opts}})

    tips_all = {**read(leg, 'tips.json')['parts'], **read(sp, 'tips.json')['parts']}
    tips = {'version': 1, 'about': 'Copied from the home regions (lower limb, vertebral column) by tools/pelvis/build_pelvis.py; drafts as there.',
            'parts': {k: copy.deepcopy(v) for k, v in tips_all.items() if k in kept_ids}}

    ent_all = read(leg, 'entities.json')['entities'] + read(sp, 'entities.json')['entities']
    needed = {r['a'] for r in rels} | {r['b'] for r in rels}
    # (a joint and a space have a landmark card, being painted on a bone, but are no place of that bone: their row is kept too)
    entities = [copy.deepcopy(e) for e in ent_all if (e['id'] in needed or keep(e['id'])) and (e['id'] not in kept_ids or e.get('layer') in ('joint', 'space'))]
    seen = set()
    entities = [e for e in entities if not (e['id'] in seen or seen.add(e['id']))]

    tree = {'version': 2, 'section': {'id': 'pelvis'}, 'label': {'vi': 'Khung chậu', 'en': 'Pelvis'}, 'nodes': [
        {'kind': 'region', 'id': 'pelvis', 'label': {'vi': 'Khung chậu', 'en': 'Pelvis'}, 'card': 'bony_pelvis', 'find': ['chậu hông', 'khung chậu'], 'children': [
            {'kind': 'layer', 'layer': 'bone', 'children': [
                {'kind': 'group', 'id': 'hip_bones', 'label': {'vi': 'Hai xương chậu', 'en': 'Hip bones'}, 'children': [{'part': 'hip_bone_r'}, {'part': 'hip_bone_l'}]},
                {'kind': 'group', 'id': 'sacrum_coccyx', 'label': {'vi': 'Xương cùng và xương cụt', 'en': 'Sacrum and coccyx'}, 'children': ['sacrum', 'coccyx']}]}]}]}

    pack = {'version': 1, 'id': 'pelvis', 'section': 'pelvis', 'label': {'vi': 'Khung chậu', 'en': 'Pelvis'},
            'files': {'tree': 'tree.json', 'cards': 'cards.json', 'facts': 'facts.json', 'tips': 'tips.json', 'questions': 'questions.json',
                      'entities': 'entities.json', 'relations': 'relations.json'},
            'features': {'relations': True},
            'models': {'manifest': 'models/pelvis/manifest.json', 'landmarks': 'models/pelvis/landmarks.json', 'regions': 'models/pelvis/landmark_regions.json'},
            'vi_draft': True, 'guests': {'lower_limb': ['hip_bone'], 'vertebral_column': ['sacrum', 'coccyx']}}
    write(pack, 'content/pelvis/pack.json')
    write(tree, 'content/pelvis/tree.json')
    write({'version': 1, 'cards': cards}, 'content/pelvis/cards.json')
    write({'version': 1, 'facts': facts, 'muscles': muscles}, 'content/pelvis/facts.json')
    write(tips, 'content/pelvis/tips.json')
    # a bone outside this view that a question takes as its answer ("the acetabulum holds the head of the ____") has no card
    # here: its names come along, or the answer reads as a raw id and typing its name is marked wrong
    names = {c['id']: c['names'] for d in (leg, sp) for c in read(d, 'cards.json')['cards'] if c.get('names')}
    outside = {k for q in questions for k in [q.get('answer'), *q.get('accept', []), *q.get('accept_also', [])] if k in names and k not in kept_ids}
    item_names = {k: {x: names[k][x] for x in ('vi', 'vi_alt', 'en') if x in names[k]} for k in sorted(outside)}
    write({'version': 1, 'item_names': item_names, 'questions': questions}, 'content/pelvis/questions.json')
    write({'version': 1, 'pack': 'pelvis', 'about': 'Copied from the home regions by tools/pelvis/build_pelvis.py: the rows about the hip bone, the sacrum and the coccyx.',
           'relations': rels, 'notes': []}, 'content/pelvis/relations.json')
    write({'version': 1, 'pack': 'pelvis', 'about': 'Copied from the home regions by tools/pelvis/build_pelvis.py: the things the copied relations name.',
           'entities': entities}, 'content/pelvis/entities.json')

    # sources, packs list, the search index (new ids only: an id already there keeps its home pack)
    src = read('content/sources.json')
    have = {s['id'] for s in src['sources']}
    for s in PC.SOURCES:
        if s['id'] not in have:
            src['sources'].append(s)
    write(src, 'content/sources.json')
    packs = read('content/packs.json')
    if not any(p['id'] == 'pelvis' for p in packs['packs']):
        packs['packs'].append({'id': 'pelvis', 'url': 'content/pelvis/pack.json'})
    write(packs, 'content/packs.json')
    idx = read('content/index.json')
    for c in new_cards:
        if c['id'] in idx['entities']:
            continue
        row = {'pack': 'pelvis', 'layer': 'bone', 'vi': c['names']['vi'], 'en': c['names']['en'], 'in3d': True}
        if c['type'] == 'landmark':
            row.update({'part': 'hip_bone' if c['part'] == 'hip_bone' else c['part'], 'region': True})
        else:
            row.update({'in3d': False, 'group': True})
        idx['entities'][c['id']] = row
    write(idx, 'content/index.json')
    # "còn gọi" (content/alt_names.json, shown names only): the new items' other Vietnamese names
    alt = read('content/alt_names.json')
    for c in new_cards:
        if c['names'].get('vi_alt') and c['id'] not in alt['names']:
            alt['names'][c['id']] = {'vi': list(c['names']['vi_alt'])}
    write(alt, 'content/alt_names.json')
    return cards, facts, questions


def check_sources(facts):
    ids = {s['id'] for s in read('content/sources.json')['sources']}
    for f in facts:
        for s in f.get('sources', []):
            assert s['ref'] in ids, (f['id'], s['ref'])
        if f['id'] in {x['id'] for x in PC.FACTS}:
            assert len(f['sources']) >= 2, f['id']


def main():
    M = load_meshes()
    manifest = build_models(M)
    lms, marks, palette = build_landmarks(M)
    manifest['landmarks']['count'] = len(lms)
    write(manifest, 'models/pelvis/manifest.json', compact=False)
    write({'version': 1, 'section': 'pelvis', 'units': 'm', 'frame': 'manifest', 'landmarks': lms}, 'models/pelvis/landmarks.json')
    write({'version': 1, 'section': 'pelvis', 'palette': palette, 'marks': marks}, 'models/pelvis/landmark_regions.json')
    write(build_named_lines(), 'models/pelvis/named_lines.json')
    spread = read('content/thorax_spread.json')
    write({'views': [[0.0, 0.25, 1.0]], 'midline': {'axis': 'x', 'at': 0}, 'groups': [], 'units': [], 'rules': spread['rules']}, 'content/pelvis_spread.json')
    cards, facts, questions = build_content({l['id'] for l in lms})
    check_sources(facts)
    # mirroring check (release rule): every right hip landmark has its left twin
    right = {l['id'] for l in lms if l['part'] == 'hip_bone_r' and '@' not in l['id']}
    left = {l['card'] for l in lms if l['part'] == 'hip_bone_l' and l['id'].endswith('@hip_bone_l') and l['id'].split('@')[0] in right}
    assert right == left, right ^ left
    pr = sum(1 for l in lms if l['part'] == 'hip_bone_r')
    pl = sum(1 for l in lms if l['part'] == 'hip_bone_l')
    assert pr == pl, (pr, pl)
    print(f'landmarks {len(lms)} (right hip {pr}, left hip {pl}), cards {len(cards)}, facts {len(facts)}, questions {len(questions)}')


if __name__ == '__main__':
    main()
