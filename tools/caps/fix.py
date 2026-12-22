#!/usr/bin/env python3
"""Fixes the capitalization the check (tools/caps/check.mjs) finds in content that tools wrote before the rule
was checked (2026-12-18). Idempotent: rerun it after any content tool, then run the check.
 - names stored with a capital (bone tissue names, cranial nerves group in tips) go lower case unless the
   first word is a proper name (tools/caps/proper_words.json) or an acronym
 - "Angle's Class I" -> "Angle's class I" (class is no proper name; the cards already say class I)
 - "hõm Sigma" -> "hõm sigma" (the Greek letter's name), "đốt Axis" -> "đốt axis"
 - the two disputed blood-supply readings in lower_limb_muscles facts get their capital
 - after a short label and a colon at the start of a text ("Chỗ bám: Dây chằng ...", "Hip bone: The ____ ...")
   the text goes on lower case, as everywhere else in the app ("Nguyên ủy: mạc ...", "Động tác: kéo ...")
 - "khớp cùng–cụt" -> "khớp cùng – cụt": in Vietnamese the dash between two names stands between spaces, as the
   textbook (VTT) and most of the app's names have it; a run of numbers keeps it tight, with the dash and not a hyphen
   ("II-IV" -> "II–IV", in English "2-4" -> "2–4")
Usage: python3 tools/caps/fix.py
"""
import json, os, re, glob

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PROPER = set(json.load(open(os.path.join(ROOT, 'tools/caps/proper_words.json')))['words'])
WORD = re.compile(r"[^\W\d_][\w'’]*")


def proper(w):  # "Sharpey's" is the proper name Sharpey (as in check.mjs)
    return w in PROPER or re.sub(r"['’]s$", '', w) in PROPER


def lower_name(s):
    if not isinstance(s, str) or not s:
        return s
    m = WORD.search(s)
    if not m:
        return s
    w = m.group(0)
    if w[0] == w[0].lower() or proper(w) or w.upper() == w or re.search(r'[A-ZĐ]', w[1:]):
        return s
    return s[:m.start()] + w[0].lower() + s[m.start() + 1:]


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


FORMATS = [dict(ensure_ascii=False), dict(ensure_ascii=False, separators=(',', ':')), dict(ensure_ascii=False, indent=1),
           dict(ensure_ascii=False, indent=2), dict(ensure_ascii=False, indent=1, separators=(',', ':')),
           dict(ensure_ascii=False, indent=2, separators=(',', ': '))]


def save(p, d, orig):
    before = json.loads(orig)
    if d == before:
        return False
    body = orig.rstrip('\n')
    fmt = next((f for f in FORMATS if json.dumps(before, **f) == body), None)
    if fmt is None:  # keep the file's look as near as can be
        fmt = FORMATS[2] if '\n' in body else FORMATS[0]
        print('note: format of', os.path.relpath(p, ROOT), 'not matched exactly')
    with open(p, 'w', encoding='utf-8') as f:
        f.write(json.dumps(d, **fmt) + orig[len(body):])
    return True


def names_obj(n):
    for l in ('vi', 'en', 'short'):
        if isinstance(n.get(l), str):
            n[l] = lower_name(n[l])
    if isinstance(n.get('vi_alt'), list):
        n['vi_alt'] = [lower_name(x) for x in n['vi_alt']]
    if isinstance(n.get('en_alt'), list):
        n['en_alt'] = [lower_name(x) for x in n['en_alt']]


REPL = [
    (re.compile(r"\bAngle's Class\b"), "Angle's class"),
    (re.compile(r'\bhõm Sigma\b'), 'hõm sigma'),
    (re.compile(r'\bđốt Axis\b'), 'đốt axis'),
]


LABEL_COLON = re.compile(r"^([^:.!?\n]{2,40}):([ \u00a0]+)([^\W\d_][\w'’]*)")


def colon_fix(s):
    m = LABEL_COLON.match(s)
    if not m or len(m.group(1).split()) > 5:
        return s
    w = m.group(3)
    if w[0] == w[0].lower() or proper(w) or w.upper() == w or re.search(r'[A-ZĐ]', w[1:]):
        return s
    return s[:m.start(3)] + w[0].lower() + s[m.start(3) + 1:]


NUMBER = re.compile(r'[CTLS]?\d+|[IVX]+')
DASH = re.compile(r'(?<=[^\W_])–(?=[^\W_])')
RUN = re.compile(r'(?<![\w-])([CTLS]?\d+|[IVX]+)-(?=([CTLS]?\d+|[IVX]+)(?![\w-]))')


def dash_fix(s, vi):
    def spaced(m):
        before, after = re.search(r'[^\W_]+$', s[:m.start()]).group(0), re.match(r'[^\W_]+', s[m.end():]).group(0)
        return '–' if NUMBER.fullmatch(before) and NUMBER.fullmatch(after) else ' – '
    s = RUN.sub(r'\1–', s)
    return DASH.sub(spaced, s) if vi else s


def text_fix(o, key=None):
    if isinstance(o, dict):
        return {k: text_fix(v, k) for k, v in o.items()}
    if isinstance(o, list):
        return [text_fix(v, key) for v in o]
    if isinstance(o, str):
        for r, t in REPL:
            o = r.sub(t, o)
        if key in ('vi', 'en'):
            o = colon_fix(o)
        if key in ('vi', 'en', 'vi_alt'):
            o = dash_fix(o, key != 'en')
        return o
    return o


def tips_fix(d):
    # memory tips keep the capitals of their mnemonic ("LAMP: Lateral ...") : only the fixed replacements and the dash
    def go(o, key=None):
        if isinstance(o, dict):
            return {k: go(v, k) for k, v in o.items()}
        if isinstance(o, list):
            return [go(v, key) for v in o]
        if isinstance(o, str):
            for r, t in REPL:
                o = r.sub(t, o)
            if key in ('vi', 'en', 'vi_alt'):
                o = dash_fix(o, key != 'en')
        return o
    return go(d)


changed = []
for p in sorted(glob.glob(os.path.join(ROOT, 'content', '**', '*.json'), recursive=True)):
    if os.path.basename(p) == 'relations_across.json':  # a copy of the packs, written by tools/relations/across.mjs
        continue
    orig = open(p, encoding='utf-8').read()
    d = json.loads(orig)
    base = os.path.basename(p)
    rel = os.path.relpath(p, ROOT)
    d = text_fix(d) if base != 'tips.json' else tips_fix(d)
    if base == 'cards.json':
        for c in d.get('cards', []):
            if c.get('type') != 'group' and isinstance(c.get('names'), dict):
                names_obj(c['names'])
    if base == 'index.json':
        for k, e in d.get('entities', {}).items():
            if isinstance(e, dict):
                names_obj(e.get('names', e))
    if base == 'tips.json':
        for k, e in (d.get('parts') or {}).items():
            if isinstance(e, dict) and isinstance(e.get('names'), dict):
                names_obj(e['names'])
    if base == 'facts.json' and 'lower_limb_muscles' in rel:
        for f in d.get('facts', []):
            t = f.get('text') or {}
            for l in ('vi', 'en'):
                if isinstance(t.get(l), str) and t[l][:1].islower():
                    t[l] = t[l][0].upper() + t[l][1:]
    if save(p, d, orig):
        changed.append(rel)
print('changed:', ', '.join(changed) or 'nothing')
