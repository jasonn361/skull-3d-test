# The skull's practice questions (2026-12-17): writes content/skull/questions.json from the skull's
# own cards, facts, relations and landmark pins. Idempotent: run it again after any skull content
# change.  python3 tools/skull_questions/build.py
#
# What it makes (the same kinds the other regions have; the review never asks a reveal, and
# true/false and "choose all that fit" are made in the page from the multiple choice questions):
# - every bone, tooth and group: tap it (point_it) and name it (name_it, 4 choices, or 2 for the
#   upper/lower arches);
# - every landmark: tap it; for a landmark with at least two other landmarks of its bone apart from
#   it (6 mm between pins, 2 on a tooth; under a tenth of the smaller one's painted triangles shared;
#   on a tooth only the same kind of feature), so the painted place never also shows a choice, "which landmark
#   is highlighted" (mcq) and name it (name_it, the mcq's choices);
# - fill in the name, from the item's identity fact when that sentence starts with the name;
# - the sutures: "which bone does this suture join to X" (mcq.articulation), from the joint
#   relations, only when the suture's own fact names both bones;
# - number fills from number facts (eruption ages, arch counts).
# Facts rule (person, 2026-12-16): only facts with status cross_checked and two or more sources are
# used; a disputed fact is never used.
import json, os, re, random, hashlib, math, unicodedata

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
def read(p): return json.load(open(os.path.join(ROOT, p), encoding='utf-8'))

cards_l = read('content/skull/cards.json')['cards']
cards = {c['id']: c for c in cards_l}
facts = {f['id']: f for f in read('content/skull/facts.json')['facts']}
rels = read('content/skull/relations.json')['relations']
pins = read('models/skull/landmarks.json')['landmarks']

def ok_fact(f):
    return f and f.get('status') == 'cross_checked' and len(f.get('sources') or []) >= 2 and not f.get('langs')

ident = {}
for f in facts.values():
    if f['kind'] == 'identity' and ok_fact(f) and f['about'] not in ident: ident[f['about']] = f

def rnd(seed):
    return random.Random(int(hashlib.md5(seed.encode()).hexdigest()[:8], 16))

def depth(c): return 'core' if c.get('type') != 'landmark' or c.get('depth') == 'core' else 'all'
def names(i): return cards[i]['names']

def fold(s):
    s = unicodedata.normalize('NFD', s or '')
    s = re.sub(r'[\u0300-\u036f]', '', s).replace('đ', 'd').replace('Đ', 'd')
    return re.sub(r'\s+', ' ', s.lower()).strip()

# a landmark's pin on its card's part (the right side when the part is paired)
pin_of = {}
rec_of = {}
for p in pins:
    part = p['part']
    base = re.sub(r'_[rl]$', '', part)
    c = cards.get(p['card'])
    if not c or c.get('part') != base: continue
    if p['card'] in pin_of and not part.endswith('_r'): continue
    pin_of[p['card']] = p['p']
    rec_of[p['card']] = p['id']
# the painted triangles of each landmark (run lengths: skip, take, skip, ...)
marks = read('models/skull/landmark_regions_full.json')['marks']
def tris(card):
    m = marks.get(rec_of.get(card))
    if not m or 't' not in m['full']: return set()
    s, i, take = set(), 0, False
    for n in m['full']['t']:
        if take: s.update(range(i, i + n))
        i += n; take = not take
    return s
_tri = {}
def overlap(a, b):
    for k in (a, b):
        if k not in _tri: _tri[k] = tris(k)
    A, B = _tri[a], _tri[b]
    if not A or not B: return 0
    return len(A & B) / min(len(A), len(B))
# tooth landmarks: choices only among the same kind of feature (a cusp among cusps), never one
# that holds the other (the crown and its cusps, the neck and the CEJ)
def tooth_family(i):
    s = i.split('.')[-1]
    if s in ('transverse_ridge', 'oblique_ridge'): return 'cross'
    if s == 'cusp_tip': return 'tip'
    if s.endswith('third'): return 'third'
    if s.endswith('cusp'): return 'cusp'
    if s.endswith('ridge') or s in ('cingulum', 'incisal_edge'): return 'ridge'
    if s.endswith('pit'): return 'pit'
    if s.endswith('groove'): return 'groove'
    if s.endswith('fossa'): return 'fossa'
    if s.endswith('surface'): return 'surface'
    if s.endswith('contour') or s.endswith('contact_area'): return 'contact'
    if s in ('crown', 'root', 'apex', 'neck'): return 'struct'
    return s
def dist_mm(a, b):
    return math.dist(pin_of[a], pin_of[b]) * 1000 if a in pin_of and b in pin_of else 1e9

def accept_text(i):
    c = cards[i]; n = c['names']; out = []
    part = cards.get(c.get('part')) if c['type'] == 'landmark' else None
    for v in [n['vi']] + list(n.get('vi_alt') or []):
        if part and fold(part['names']['vi']) not in fold(v): out.append(v + ' ' + part['names']['vi'])
    for v in [n['en']]:
        if part:
            out.append(v + ' of the ' + part['names']['en']); out.append(v + ' of ' + part['names']['en'])
    seen, res = set(), []
    for x in out:
        if fold(x) not in seen: seen.add(fold(x)); res.append(x)
    return res

Q = []
def add(q):
    q.setdefault('facts', [])
    Q.append(q)

def why_for(opts):
    return {k: ident[k]['id'] for k in opts if k in ident}

# ---- bones, teeth and groups
bones = [c for c in cards_l if c['type'] == 'bone']
skel = [c['id'] for c in bones if not c['id'].startswith('tooth_')]
teeth = [c['id'] for c in bones if c['id'].startswith('tooth_')]
home_of = {c['id']: c.get('home') for c in bones}

def bone_options(i):
    r = rnd('name_it:' + i)
    if i.startswith('tooth_'):
        q, n = i[6], i[7]
        same_q = [t for t in teeth if t[6] == q and t != i]
        same_q.sort(key=lambda t: abs(int(t[7]) - int(n)))
        pool = same_q[:3]
    else:
        pool = [b for b in skel if b != i and home_of[b] == home_of[i]]
        if len(pool) < 3: pool += [b for b in skel if b != i and b not in pool]
        r.shuffle(pool); pool = pool[:3]
    return [i] + pool

for c in bones:
    i = c['id']
    add({'item': i, 'depth': 'core', 'id': 'name_it.identity:' + i, 'kind': 'name_it', 'template': 'identity', 'options': bone_options(i)})
    add({'item': i, 'depth': 'core', 'id': 'point_it.identity:' + i, 'kind': 'point_it', 'template': 'identity'})

groups = [c['id'] for c in cards_l if c['type'] == 'group']
for g in groups:
    sib = ['teeth_upper', 'teeth_lower'] if g in ('teeth_upper', 'teeth_lower') else ['teeth_q1', 'teeth_q2', 'teeth_q3', 'teeth_q4']
    add({'item': g, 'depth': 'core', 'id': 'name_it.identity:' + g, 'kind': 'name_it', 'template': 'identity', 'options': [g] + [x for x in sib if x != g]})
    add({'item': g, 'depth': 'core', 'id': 'point_it.identity:' + g, 'kind': 'point_it', 'template': 'identity'})

# ---- landmarks
lms = [c for c in cards_l if c['type'] == 'landmark']
by_part = {}
for c in lms: by_part.setdefault(c['part'], []).append(c['id'])
PROMPT_LM = {'vi': 'Vùng được tô sáng là chi tiết giải phẫu nào?', 'en': 'Which landmark is in the highlighted area?'}
def far(i, o):
    tooth = cards[i]['part'].startswith('tooth_')
    if tooth and tooth_family(i) != tooth_family(o): return False
    return dist_mm(i, o) >= (2 if tooth else 6) and overlap(i, o) < 0.1
n_mcq = 0
for c in lms:
    i = c['id']; d = depth(c)
    tap = {'item': i, 'depth': d, 'id': 'point_it.identity:' + i, 'kind': 'point_it', 'template': 'identity'}
    tap['prompt'] = {'vi': 'Chạm vào: ' + c['names']['vi'] + ' (' + names(c['part'])['vi'] + ')',
                     'en': 'Tap: ' + c['names']['en'] + ' (' + names(c['part'])['en'] + ')'}
    add(tap)
    own = fold(c['names']['vi'])
    pool = [o for o in by_part[c['part']] if o != i and fold(names(o)['vi']) != own and fold(names(o)['en']) != fold(c['names']['en'])
            and far(i, o)]
    # the same depth first (a core landmark's choices are core landmarks where there are enough)
    r = rnd('mcq:' + i)
    same = [o for o in pool if depth(cards[o]) == d]; other = [o for o in pool if depth(cards[o]) != d]
    r.shuffle(same); r.shuffle(other)
    pick = (same + other)[:3]
    if len(pick) >= 2:
        opts = [i] + pick
        q = {'item': i, 'depth': d, 'id': 'mcq.identity:' + i, 'kind': 'mcq', 'template': 'identity', 'prompt': PROMPT_LM, 'options': opts}
        if i in ident: q['facts'] = [ident[i]['id']]
        w = why_for(opts)
        if w: q['why'] = w
        add(q); n_mcq += 1
        nq = {'item': i, 'depth': d, 'id': 'name_it.identity:' + i, 'kind': 'name_it', 'template': 'identity', 'options': opts}
        at = accept_text(i)
        if at: nq['accept_text'] = at
        add(nq)

# ---- fill in the name, from the identity fact
def lead(text, name):
    # the sentence starts with the name (Vietnamese: as written; English: with or without "The")
    t = text.strip()
    for pre in ('The ', 'the ', ''):
        if fold(t).startswith(fold(pre + name) + ' '):
            return t[len(pre + name):]
    return None
n_fill = 0
for i, f in ident.items():
    c = cards.get(i)
    if not c or c['type'] not in ('bone', 'landmark'): continue
    vi_rest = lead(f['text']['vi'], c['names']['vi']); en_rest = lead(f['text']['en'], c['names']['en'])
    if vi_rest is None or en_rest is None: continue
    # the name must not come again later in the sentence (it would give the answer away)
    if fold(c['names']['vi']) in fold(vi_rest) or fold(c['names']['en']) in fold(en_rest): continue
    if c['type'] == 'landmark':
        p = names(c['part'])
        vi = p['vi'][0].upper() + p['vi'][1:] + ': ____' + vi_rest
        en = p['en'][0].upper() + p['en'][1:] + ': The ____' + en_rest
    else:
        vi = '____' + vi_rest; en = 'The ____' + en_rest
    q = {'item': i, 'depth': depth(c), 'id': 'fill.identity:' + i, 'kind': 'fill', 'template': 'identity', 'fact': f['id'], 'facts': [f['id']],
         'text': {'vi': vi, 'en': en}}
    at = accept_text(i)
    if at: q['accept_text'] = at
    add(q); n_fill += 1

# ---- sutures: which bone does it join?
bone_of = lambda x: x.split('.')[0]
joins = {}
for r in rels:
    if r['type'] != 'articulates_at' or r.get('status') != 'cross_checked' or len(r.get('sources') or []) < 2: continue
    b = bone_of(r['a'])
    if b in cards and cards[b]['type'] == 'bone' and not b.startswith('tooth_'): joins.setdefault(r['b'], [])
    if r['b'] in joins and b not in joins[r['b']] and b in skel: joins[r['b']].append(b)
n_art = 0
for j, bs in joins.items():
    if j not in cards or len(bs) != 2 or j not in ident: continue
    f = ident[j]
    if not all(fold(names(b)['vi']) in fold(f['text']['vi']) or fold(names(b)['vi'].replace('xương ', 'các xương ')) in fold(f['text']['vi']) for b in bs): continue
    c = cards[j]
    for a, b in (bs, bs[::-1]):
        r = rnd('art:' + j + a)
        pool = [x for x in skel if x not in bs]
        r.shuffle(pool)
        opts = [b] + pool[:3]
        nm = c['names']; an = names(a)
        add({'item': j, 'depth': depth(c), 'id': 'mcq.articulation:' + j + ':' + a, 'kind': 'mcq', 'template': 'articulation', 'fact': f['id'], 'facts': [f['id']],
             'prompt': {'vi': nm['vi'][0].upper() + nm['vi'][1:] + ' nối ' + an['vi'] + ' với xương nào sau đây?',
                        'en': 'The ' + nm['en'] + ' joins the ' + an['en'] + ' to which of these bones?'},
             'options': opts, 'answer': b, 'why': {k: ident[k]['id'] for k in opts if k in ident and k != b} | {b: f['id']}})
        n_art += 1

# ---- number fills (hand-checked wording: each sentence is the fact's own, the number blanked)
NUM = {
    # fact id: (items, vi, en, answer, accept)
}
TOOTH_CLASS = {'1': 'central_incisor', '2': 'lateral_incisor', '3': 'canine', '4': 'first_premolar', '5': 'second_premolar', '6': 'first_molar', '7': 'second_molar'}
n_num = 0
for t in teeth:
    arch = 'upper' if t[6] in '12' else 'lower'
    fid = 'f.teeth.%s_%s.eruption' % (arch, TOOTH_CLASS[t[7]])
    f = facts.get(fid)
    if not ok_fact(f) or fid not in cards[t].get('facts', []): continue
    m_vi = re.search(r'khoảng (\d+)–(\d+) tuổi', f['text']['vi']); m_en = re.search(r'about (\d+)–(\d+) years', f['text']['en'])
    if not m_vi or not m_en or m_vi.groups() != m_en.groups(): continue
    lo, hi = m_vi.groups(); nm = names(t)
    add({'item': t, 'depth': 'core', 'id': 'fill.number:' + t + ':' + fid, 'kind': 'fill', 'template': 'number', 'fact': fid, 'facts': [fid],
         'text': {'vi': nm['vi'][0].upper() + nm['vi'][1:] + ' mọc lúc khoảng ____ tuổi.', 'en': 'The ' + nm['en'] + ' erupts at about ____ years.'},
         'answer': lo + '–' + hi, 'accept_text': [lo + '-' + hi, lo + ' - ' + hi, lo + ' đến ' + hi, lo + ' to ' + hi]})
    n_num += 1
for g, fid in (('teeth_upper', 'f.teeth.arch_count'), ('teeth_lower', 'f.teeth.arch_count')):
    f = facts.get(fid)
    if not ok_fact(f): continue
    add({'item': g, 'depth': 'core', 'id': 'fill.number:' + g + ':' + fid, 'kind': 'fill', 'template': 'number', 'fact': fid, 'facts': [fid],
         'text': {'vi': 'Mỗi cung răng, trên và dưới, có ____ răng vĩnh viễn.', 'en': 'Each dental arch, upper and lower, has ____ permanent teeth.'},
         'answer': '16', 'accept_text': ['16', 'mười sáu', 'sixteen']})
    n_num += 1

# ---- tooth numbering and occlusion (tools/teeth_occlusion/questions.py: the numbers in FDI, Universal and
# Palmer; overjet, overbite, the curves of Spee and Wilson, Angle's classes)
import sys as _sys
_sys.dont_write_bytecode = True
_sys.path.insert(0, os.path.join(ROOT, 'tools', 'teeth_occlusion'))
try:
    import questions as _occ
except ImportError:
    _occ = None
n_occ = 0
if _occ:
    for q in _occ.make(cards, facts, ok_fact):
        add(q); n_occ += 1

# every option and item must have a card
for q in Q:
    assert q['item'] in cards, q
    for o in q.get('options', []): assert o in cards, (q['id'], o)
    for k in ('fact',):
        if k in q: assert ok_fact(facts[q[k]]), q[k]
    for fid in q['facts'] + [w for w in (q.get('why') or {}).values() if w is not None]: assert ok_fact(facts[fid]), fid
ids = [q['id'] for q in Q]; assert len(ids) == len(set(ids))

out = {'version': 1, 'item_names': {}, 'questions': Q}
with open(os.path.join(ROOT, 'content/skull/questions.json'), 'w', encoding='utf-8') as fh:
    json.dump(out, fh, ensure_ascii=False, separators=(',', ':'))
import collections
print('questions', len(Q), dict(collections.Counter((q['kind'], q['template']) for q in Q)))
print('tooth numbering and occlusion', n_occ)
print('landmark mcq', n_mcq, 'of', len(lms), '| fills', n_fill, '| suture mcqs', n_art, '| number fills', n_num)
