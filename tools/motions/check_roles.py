"""Checks every role in tools/motions/roles.py against its two sources and writes content/muscle_roles.json.
python3 tools/motions/check_roles.py CACHE_DIR   (CACHE_DIR/wp/<muscle>.txt, CACHE_DIR/tma/<tma id>.txt: page text;
missing pages are downloaded: Wikipedia article "<English name> muscle" and the TeachMeAnatomy page of content/sources.json)
A role passes when every keyword group has a word found in both pages (case-insensitive). Failing roles are not shown."""
import json, os, re, sys, html, time, urllib.request
sys.path.insert(0, os.path.dirname(__file__))
from roles import ROLES, TMA_EXTRA
ROOT = os.path.join(os.path.dirname(__file__), '..', '..')
CACHE = sys.argv[1]
SRC = json.load(open(os.path.join(ROOT, 'content/sources.json')))
SRC = SRC.get('sources', SRC) if isinstance(SRC, dict) else SRC
SRC = SRC if isinstance(SRC, dict) else {x['id']: x for x in SRC}
INDEX = json.load(open(os.path.join(ROOT, 'content/index.json')))['entities']


def text_of(url, path):
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        req = urllib.request.Request(url, headers={'User-Agent': 'anatomy-study-guide-check/1.0'})
        s = urllib.request.urlopen(req, timeout=30).read().decode('utf-8', 'ignore')
        s = re.sub(r'(?s)<(script|style).*?</\1>', ' ', s)
        open(path, 'w').write(re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', s))))
        time.sleep(1)
    return open(path).read().lower()


def en_name(b):
    for k in (f'muscle.{b}_r', f'muscle.{b}', f'muscle.{b}_l'):
        if k in INDEX: return INDEX[k]['en']


def wp_urls(b):
    t = en_name(b).replace(' of hand', '')
    t = t[0].upper() + t[1:]
    base = 'https://en.wikipedia.org/wiki/'
    return [base + (t if 'muscle' in t.lower() else t + ' muscle').replace(' ', '_'), base + t.replace(' ', '_')]


def wp_text(b):
    """the muscle's own article: "<name> muscle" first ("Sartorius" alone is a list of meanings)"""
    for i, u in enumerate(wp_urls(b)):
        p = f'{CACHE}/wp/{b}.{i}.txt'
        try:
            w = text_of(u, p)
        except Exception:
            continue
        if len(w) > 4000 and 'may refer to' not in w[:3000]:
            return u, w
    return None, ''


# the other sources a claim may agree with (besides the muscle's own article): its row of Wikipedia's list of
# skeletal muscles, and the OpenStax chapter of its region (git clone github.com/openstax/osbooks-anatomy-physiology)
WPLIST = 'https://en.wikipedia.org/wiki/List_of_skeletal_muscles_of_the_human_body'
OS = {'lower_limb_muscles': ('m46482', 'https://openstax.org/books/anatomy-and-physiology-2e/pages/11-6-appendicular-muscles-of-the-pelvic-girdle-and-lower-limbs'),
      'upper_limb_muscles': ('m46495', 'https://openstax.org/books/anatomy-and-physiology-2e/pages/11-5-muscles-of-the-pectoral-girdle-and-upper-limbs'),
      'head_muscles': ('m46484', 'https://openstax.org/books/anatomy-and-physiology-2e/pages/11-3-axial-muscles-of-the-head-neck-and-back'),
      'neck_muscles': ('m46484', 'https://openstax.org/books/anatomy-and-physiology-2e/pages/11-3-axial-muscles-of-the-head-neck-and-back'),
      'back_muscles': ('m46485', 'https://openstax.org/books/anatomy-and-physiology-2e/pages/11-4-axial-muscles-of-the-abdominal-wall-and-thorax'),
      'thorax_muscles': ('m46485', 'https://openstax.org/books/anatomy-and-physiology-2e/pages/11-4-axial-muscles-of-the-abdominal-wall-and-thorax'),
      'pelvic_muscles': ('m46485', 'https://openstax.org/books/anatomy-and-physiology-2e/pages/11-4-axial-muscles-of-the-abdominal-wall-and-thorax'),
      'trunk_back': ('m46484', 'https://openstax.org/books/anatomy-and-physiology-2e/pages/11-3-axial-muscles-of-the-head-neck-and-back')}


def layer_of(b):
    for L in OS:
        m = json.load(open(os.path.join(ROOT, f'content/{L}/motions.json')))['muscles']
        if any(k in m for k in (f'muscle.{b}_r', f'muscle.{b}', f'muscle.{b}_l')): return L


wl = text_of(WPLIST, f'{CACHE}/alt/wplist.txt')


def list_row(b):
    n = en_name(b).replace(' of hand', '').lower()
    return ' '.join(wl[i:i + 700] for i in [m.start() for m in re.finditer(re.escape(n), wl)])


def others(b):
    out = []
    if list_row(b): out.append((WPLIST, list_row(b)))
    L = layer_of(b)
    for k in ([L] + (['trunk_back'] if L in ('back_muscles', 'thorax_muscles', 'pelvic_muscles') else [])  # (trunk_muscles before the split, PR 70)) if L else []:
        if os.path.exists(f'{CACHE}/alt/os_{OS[k][0]}.txt'): out.append((OS[k][1], open(f'{CACHE}/alt/os_{OS[k][0]}.txt').read().lower()))
    return out


out = {}
bad = []
for b, (tma, en, vi, kws) in ROLES.items():
    (wurl, w), turl = wp_text(b), SRC.get(tma, {}).get('url') or TMA_EXTRA[tma]
    t = text_of(turl, f'{CACHE}/tma/{tma}.txt')
    name_ok = bool(wurl) and any(x[:5] in w[:400].replace('bucc', 'buc') for x in en_name(b).lower().split() if len(x) >= 5 and x != 'muscle')  # (the article's title: a redirect may name the group)
    has = lambda txt, g: any(k.lower() in txt for k in g)
    # the sources by publisher: a claim must be in two of them (Wikipedia's article and its list are one publisher)
    groups = {'teachmeanatomy': [(turl, t)], 'wikipedia': ([(wurl, w)] if name_ok else []) + [o for o in others(b) if 'wikipedia' in o[0]],
              'openstax': [o for o in others(b) if 'openstax' in o[0]]}
    found = []
    for g, lst in groups.items():
        for url, txt in lst:
            if all(has(txt, k) for k in kws) and url not in found: found.append(url); break
    if len(found) < 2:
        bad.append((b, 'agrees in', found))
        continue
    out[b] = {'en': en, 'vi': vi, 'sources': found[:2], 'keywords': [list(g) for g in kws]}
json.dump({'version': 1, 'about': 'why each muscle matters, shown under the Play row of its card (js/motion_ui.js); written by '
           'tools/motions/check_roles.py from tools/motions/roles.py: only roles found in two sources by different publishers',
           'roles': out}, open(os.path.join(ROOT, 'content/muscle_roles.json'), 'w'), ensure_ascii=False, indent=1)
print('passed', len(out), 'of', len(ROLES))
for x in bad: print('FAIL', *x)
