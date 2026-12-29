# Practice-question gaps (2026-12-17): parts and groups that had a card but no question at all.
# Adds only what is missing (an id already in the file is left as it is), so it is idempotent and
# safe to run after any region's own build. RUN IT AGAIN after tools/pelvis/build_pelvis.py or
# tools/leg_extras/build.py (they rewrite the questions files).
#   python3 tools/practice_gaps/build.py
# What it adds: "name it" (4 choices) and "tap it" for
# - each single vertebra (the choices are its neighbours: count from the skull or the sacrum);
# - each single hand and foot bone (metacarpals, metatarsals, phalanges: the same row of the
#   other fingers or toes);
# - the bone groups that had none: true, false and floating ribs, the sternum, the carpals, the
#   tarsals; the pelvis's three bones get "name it" beside their "tap it";
# - the six nutrient foramina of the long bones: "tap it" and a typed "name it".
# - each landmark that had only "tap it" (all the ribcage's, many of the arm's): "which landmark is
#   highlighted" (4 choices: other landmarks of its bone at least 6 mm away whose painted areas share
#   under a tenth of the smaller one, names that differ) and "name it" with the same choices.
# No facts are written: these questions ask only names and places (an mcq lists the landmark's
# identity fact only when it is cross_checked with two sources).
import json, os, re, math, random, hashlib, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def path(r, f): return os.path.join(ROOT, 'content', r, f)

def load(r):
    return json.load(open(path(r, 'questions.json'), encoding='utf-8')), {c['id']: c for c in json.load(open(path(r, 'cards.json'), encoding='utf-8'))['cards']}

def nearest(seq, i, k=3):
    at = seq.index(i)
    return sorted([x for x in seq if x != i], key=lambda x: (abs(seq.index(x) - at), seq.index(x)))[:k]

def bone_qs(i, options):
    return [{'item': i, 'depth': 'core', 'id': 'name_it.identity:' + i, 'kind': 'name_it', 'template': 'identity', 'facts': [], 'options': [i] + options},
            {'item': i, 'depth': 'core', 'id': 'point_it.identity:' + i, 'kind': 'point_it', 'template': 'identity', 'facts': []}]

def foramen_qs(cards, i):
    c = cards[i]; p = cards[c['part']]['names']
    return [{'item': i, 'depth': 'all', 'id': 'point_it.identity:' + i, 'kind': 'point_it', 'template': 'identity', 'facts': [],
             'prompt': {'vi': 'Chạm vào: ' + c['names']['vi'] + ' (' + p['vi'] + ')', 'en': 'Tap: ' + c['names']['en'] + ' (' + p['en'] + ')'}},
            {'item': i, 'depth': 'all', 'id': 'name_it.identity:' + i, 'kind': 'name_it', 'template': 'identity', 'facts': [],
             'accept_text': [c['names']['vi'] + ' ' + p['vi'], c['names']['en'] + ' of the ' + p['en'], c['names']['en'] + ' of ' + p['en']]}]

def rows(prefix, n_from=1):
    return [prefix + str(k) for k in range(n_from, 6)]

PLAN = {}
spine = ['atlas', 'axis'] + ['vertebra_c%d' % k for k in range(3, 8)] + ['vertebra_t%d' % k for k in range(1, 13)] + ['vertebra_l%d' % k for k in range(1, 6)]
PLAN['vertebral_column'] = lambda cards: [q for i in spine for q in bone_qs(i, nearest(spine, i))]

def hand(cards):
    out = []
    for row in (rows('metacarpal_'), rows('proximal_phalanx_hand_'), rows('middle_phalanx_hand_', 2), rows('distal_phalanx_hand_')):
        for i in row:
            opts = nearest(row, i)
            # the middle row has four (the thumb has none): its fourth choice is the same finger's proximal phalanx
            if len(opts) < 3: opts.append('proximal_phalanx_hand_' + i[-1])
            out += bone_qs(i, opts)
    out += bone_qs('carpals', ['metacarpals', 'phalanges_hand'])
    out += [q for i in ('humerus.nutrient_foramen', 'radius.nutrient_foramen', 'ulna.nutrient_foramen') for q in foramen_qs(cards, i)]
    return out
PLAN['upper_limb'] = hand

def foot(cards):
    out = []
    for row in (rows('metatarsal_'), rows('proximal_phalanx_'), rows('middle_phalanx_', 2), rows('distal_phalanx_')):
        for i in row:
            opts = nearest(row, i)
            if len(opts) < 3: opts.append('proximal_phalanx_' + i[-1])
            out += bone_qs(i, opts)
    out += bone_qs('tarsals', ['metatarsals', 'phalanges', 'sesamoids_foot'])
    out += [q for i in ('femur.nutrient_foramen', 'tibia.nutrient_foramen', 'fibula.nutrient_foramen') for q in foramen_qs(cards, i)]
    return out
PLAN['lower_limb'] = foot

def thorax(cards):
    out = []
    for g in ('ribs_true', 'ribs_false', 'ribs_floating'):
        out += bone_qs(g, [x for x in ('ribs_true', 'ribs_false', 'ribs_floating', 'costal_cartilages') if x != g])
    out += bone_qs('sternum', ['costal_cartilages', 'ribs_true', 'ribs_floating'])
    return out
PLAN['thorax'] = thorax

def pelvis(cards):
    trio = ['hip_bone', 'sacrum', 'coccyx']
    return [bone_qs(i, [x for x in trio if x != i])[0] for i in trio]
PLAN['pelvis'] = pelvis

def fold(x):
    x = unicodedata.normalize('NFD', x or '')
    return re.sub(r'\s+', ' ', re.sub(r'[\u0300-\u036f]', '', x).replace('đ', 'd').lower()).strip()

def landmark_choices(region, cards, questions):
    pins = json.load(open(os.path.join(ROOT, 'models', region, 'landmarks.json'), encoding='utf-8'))['landmarks']
    marks = json.load(open(os.path.join(ROOT, 'models', region, 'landmark_regions.json'), encoding='utf-8'))['marks']
    facts = json.load(open(path(region, 'facts.json'), encoding='utf-8'))['facts']
    ident = {}
    for f in facts:
        if f['kind'] == 'identity' and f.get('status') == 'cross_checked' and len(f.get('sources') or []) >= 2: ident.setdefault(f['about'], f['id'])
    rec = {}
    for p in pins:
        cid = p.get('card', p['id'])
        c = cards.get(cid)
        if not c or c.get('type') != 'landmark' or re.sub(r'_[rl]$', '', p['part']) != c.get('part'): continue
        # not asked: an item over several bones (card.whole, a joint or a curve) and a place that varies (typical area)
        if c.get('whole') or p.get('typical_area'): continue
        if cid in rec and not p['part'].endswith('_r'): continue
        rec[cid] = p
    tri = {}
    def tris(cid):
        if cid not in tri:
            m = marks.get(rec[cid]['id']) if cid in rec else None
            s, i, take = set(), 0, False
            if m and 't' in m.get('full', {}):
                for n in m['full']['t']:
                    if take: s.update(range(i, i + n))
                    i += n; take = not take
            tri[cid] = s
        return tri[cid]
    def apart(a, b):
        if a not in rec or b not in rec: return False
        if math.dist(rec[a]['p'], rec[b]['p']) * 1000 < 6: return False
        A, B = tris(a), tris(b)
        return not (A and B and len(A & B) / min(len(A), len(B)) >= 0.1)
    kinds = {}
    for q in questions: kinds.setdefault(q['item'], set()).add(q['kind'])
    name_count = {}
    for c in cards.values():
        if c['type'] == 'landmark': name_count[fold(c['names']['vi'])] = name_count.get(fold(c['names']['vi']), 0) + 1
    by_part = {}
    for c in cards.values():
        if c['type'] == 'landmark' and c['id'] in rec: by_part.setdefault(c['part'], []).append(c['id'])
    out = []
    for c in cards.values():
        i = c['id']
        if c['type'] != 'landmark' or i not in rec or kinds.get(i, set()) - {'reveal', 'point_it'}: continue
        d = 'core' if c.get('depth') == 'core' else 'all'
        own = {fold(c['names']['vi']), fold(c['names']['en'])}
        pool = [o for o in by_part[c['part']] if o != i and not ({fold(cards[o]['names']['vi']), fold(cards[o]['names']['en'])} & own) and apart(i, o)]
        r = random.Random(int(hashlib.md5(('mcq:' + i).encode()).hexdigest()[:8], 16))
        same = [o for o in pool if (cards[o].get('depth') == 'core') == (d == 'core')]; other = [o for o in pool if o not in same]
        r.shuffle(same); r.shuffle(other)
        pick = (same + other)[:3]
        # four different names on the buttons (two toes' "base" would look the same)
        if len(pick) < 2 or len({fold(cards[k]['names']['vi']) for k in [i] + pick}) < len(pick) + 1: continue
        opts = [i] + pick
        q = {'item': i, 'depth': d, 'id': 'mcq.identity:' + i, 'kind': 'mcq', 'template': 'identity', 'facts': [ident[i]] if i in ident else [],
             'prompt': {'vi': 'Vùng được tô sáng là chi tiết giải phẫu nào?', 'en': 'Which landmark is in the highlighted area?'}, 'options': opts}
        w = {k: ident[k] for k in opts if k in ident}
        if w: q['why'] = w
        part = cards[c['part']]['names']
        out.append(q)
        out.append({'item': i, 'depth': d, 'id': 'name_it.identity:' + i, 'kind': 'name_it', 'template': 'identity', 'facts': [], 'options': opts,
                    'accept_text': [c['names']['vi'] + ' ' + part['vi'], c['names']['en'] + ' of the ' + part['en'], c['names']['en'] + ' of ' + part['en']]})
    return out

for region in ('thorax', 'upper_limb', 'lower_limb', 'vertebral_column'):
    make0 = PLAN[region]
    PLAN[region] = (lambda m, reg: lambda cards: m(cards) + landmark_choices(reg, cards, load(reg)[0]['questions'] + m(cards)))(make0, region)

# Joint cards (2026-12-18; the rule: a joint card has the same practice as a bone's landmark). For every joint card
# that is painted on the model: "tap it", "which joint is highlighted" and "name it" (the choices: other joints of the
# region), "which bone does it join" (the choices: bones of the region outside the joint; only where the joint has two
# bones), and "what kind of joint" where content/joints.json gives every joint of the card one of the kinds
# the textbooks name alike (hinge, pivot, saddle, ball-and-socket, ellipsoid). Only ids that are missing are added.
KIND_ASKED = ('hinge', 'pivot', 'saddle', 'spheroid', 'ellipsoid')
KIND_NOT = ('joint.knee', 'joint.subtalar', 'joint.temporomandibular')   # (the books name their kind in different ways)
def cap(t): return t[:1].upper() + t[1:]

def joint_qs(region, cards, only_new=False, questions=()):
    pins = json.load(open(os.path.join(ROOT, 'models', region, 'landmarks.json'), encoding='utf-8'))['landmarks']
    J = json.load(open(os.path.join(ROOT, 'content', 'joints.json'), encoding='utf-8'))['joints']
    asked = {q['item'] for q in questions}
    bones_of = {}
    for p in pins:
        cid = p.get('card')
        if cid and cid.startswith('joint.') and cid in cards and cards[cid].get('type') == 'landmark':
            b = re.sub(r'_[rl]$', '', p['part'])
            if b not in bones_of.setdefault(cid, []): bones_of[cid].append(b)
    joints = [c for c in bones_of if not (only_new and c in asked)]
    every = list(bones_of)
    all_bones = [c['id'] for c in cards.values() if c['type'] == 'bone' and not c['id'].startswith('tooth')]   # (teeth are not bones)
    out = []
    for i in joints:
        c = cards[i]; d = 'core' if c.get('depth') == 'core' else 'all'
        r = random.Random(int(hashlib.md5(('joint:' + i).encode()).hexdigest()[:8], 16))
        own = fold(c['names']['vi'])
        pool = [o for o in every if o != i and fold(cards[o]['names']['vi']) != own]
        same = [o for o in pool if (cards[o].get('depth') == 'core') == (d == 'core')]; other = [o for o in pool if o not in same]
        r.shuffle(same); r.shuffle(other)
        pick = (same + other)[:3]
        out.append({'item': i, 'depth': d, 'id': 'point_it.identity:' + i, 'kind': 'point_it', 'template': 'identity', 'facts': []})
        if len(pick) >= 2:
            opts = [i] + pick
            out.append({'item': i, 'depth': d, 'id': 'mcq.identity:' + i, 'kind': 'mcq', 'template': 'identity', 'facts': [],
                        'prompt': {'vi': 'Vùng được tô sáng là khớp nào?', 'en': 'Which joint is in the highlighted area?'}, 'options': opts})
            out.append({'item': i, 'depth': d, 'id': 'name_it.identity:' + i, 'kind': 'name_it', 'template': 'identity', 'facts': [], 'options': opts,
                        'accept_text': [c['names']['vi'], c['names']['en']]})
        bones = [b for b in bones_of[i] if b in cards and cards[b]['type'] == 'bone']
        outside = [b for b in all_bones if b not in bones_of[i]]
        plural = ' joints' in c['names']['en']
        if len(bones) == 2 and len(bones_of[i]) == 2 and len(outside) >= 3 and i != 'joint.dentoalveolar':   # (a tooth socket holds a tooth, not a bone)
            a, b = bones[0], bones[1]
            wrong = r.sample(outside, 3)
            out.append({'item': i, 'depth': d, 'id': f'mcq.articulation:{i}:{a}', 'kind': 'mcq', 'template': 'articulation', 'facts': [],
                        'prompt': {'vi': f"{cap(c['names']['vi'])} nối {cards[a]['names']['vi']} với xương nào sau đây?",
                                   'en': f"The {c['names']['en']} {'join' if plural else 'joins'} the {cards[a]['names']['en']} to which of these bones?"},
                        'options': [b] + wrong, 'answer': b})
        # (the joints whose own card this is; a card a joint only shares, as the lateral atlanto-axial joints', is not asked)
        kinds = {(j.get('kind'), j.get('mobility')) for j in J.values() if j.get('card') == i}
        if len(kinds) == 1 and i not in KIND_NOT:
            k, mob = next(iter(kinds))
            if k in KIND_ASKED and mob == 'free':
                names = {j['kind']: j['kind_name'] for j in J.values() if j.get('kind') in KIND_ASKED and j.get('kind_name')}
                wrong = r.sample([x for x in KIND_ASKED if x != k and x in names], 3)
                opts = ['kind.' + x for x in [k] + wrong]
                out.append({'item': i, 'depth': d, 'id': f'mcq.articulation:{i}:kind', 'kind': 'mcq', 'template': 'articulation', 'facts': [],
                            'prompt': {'vi': f"{cap(c['names']['vi'])} thuộc loại khớp nào?", 'en': f"What kind of joint {'are' if plural else 'is'} the {c['names']['en']}?"},
                            'options': opts, 'option_names': {'kind.' + x: {'vi': cap(names[x]['vi']), 'en': cap(names[x]['en'])} for x in [k] + wrong},
                            'answer': 'kind.' + k})
    return out

for region in ('thorax', 'upper_limb', 'lower_limb', 'vertebral_column', 'pelvis'):
    PLAN[region] = (lambda m, reg: lambda cards: m(cards) + joint_qs(reg, cards))(PLAN[region], region)
# (the skull's own tool asks its sutures; here only the skull's joint cards that have no question yet)
PLAN['skull'] = lambda cards: joint_qs('skull', cards, only_new=True, questions=load('skull')[0]['questions'])

for region, make in PLAN.items():
    data, cards = load(region)
    have = {q['id'] for q in data['questions']}
    added = 0
    for q in make(cards):
        assert q['item'] in cards, (region, q['item'])
        for o in q.get('options', []): assert o in cards or o in q.get('option_names', {}), (region, q['id'], o)
        if q['id'] in have: continue
        data['questions'].append(q); have.add(q['id']); added += 1
    with open(path(region, 'questions.json'), 'w', encoding='utf-8') as fh:
        json.dump(data, fh, ensure_ascii=False, separators=(',', ':'))
    print(region, 'added', added)
