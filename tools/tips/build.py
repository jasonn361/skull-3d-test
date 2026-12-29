#!/usr/bin/env python3
"""Writes the app's own memory tips, and the words of tips that each language says in its own way, into content/<pack>/tips.json.

The person's rule (2026-12-28): each language has its own version, neither is a translation of the other. The Vietnamese page's
tips are made in Vietnamese (vi.py), the English page's in English (en.py). Both files hold the same tables:

    AIDS   an own tip: id ("vi." or "en." in front), text, why, what it refers to, the books behind its fact, the cards it stands on
    ALSO   a tip that a pack holds already and that fits cards of other packs too
    WORDS  tip id -> text, why, caveat of a tip the packs hold for both languages (caveat None: the page shows none)
    CUT    tip id -> why this page does not show it (the other language's page goes on showing its own)
    BOOKS  tip id -> further sources, so that the page's own language has its books among them
    SHOWN  tip ids that waited in the packs as drafts and are shown now (their second source is in BOOKS)
    SOURCES  pages for content/sources.json that nothing else cites yet

    python3 tools/tips/build.py            write
    python3 tools/tips/build.py --check    change nothing; exit 1 when a pack differs, or when a first letter does not fit
Run it after a tool that writes a pack's tips.json; then tools/wording/notes_out.py, tools/names/vtt_names.py and
tools/relations/across.mjs. A tip that was once live is not taken out of AIDS: "hidden": True hides it, for a student's
note may have been made from it.

First letters: a line "Ch – Chị: gân cơ chày sau" gives the letters, the word of the sentence and the thing it stands for. The
check compares all three, for these tips and for every other one of the Vietnamese page.
"""
import glob
import json
import os
import re
import sys
import unicodedata

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import en  # noqa: E402
import vi  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
TABLES = {'vi': vi, 'en': en}
LABEL = {'vi': 'Mẹo của ứng dụng', 'en': "The app's own tip"}


def path(pack):
    return os.path.join(ROOT, 'content', pack, 'tips.json')


def read(p):
    return json.load(open(p, encoding='utf-8'))


def packs():
    return sorted(os.path.basename(os.path.dirname(p)) for p in glob.glob(os.path.join(ROOT, 'content', '*', 'tips.json')))


def layout(text, doc):
    """How the file is written: json.dumps with these arguments gives it back."""
    for how in ({'separators': (',', ':')}, {}, {'indent': 1}, {'indent': 2}):
        if json.dumps(doc, ensure_ascii=False, **how) == text.rstrip('\n'):
            return how
    raise SystemExit('unknown layout of a tips.json')


def own_tip(row, lang):
    """A row of AIDS as the packs hold it."""
    parts = list(dict.fromkeys(card.split('/', 1)[1] for card in row['cards']))
    return {'id': row['id'], 'subject': parts[0], 'kind': row.get('kind', 'rule'), 'rating': 'clean', 'langs': [lang],
            'origin': {'type': row.get('type', 'adapted-vi'), 'label': row.get('label', LABEL[lang]), 'sources': [{'ref': s} for s in row['sources']], 'wording_copied': False},
            'text': {lang: row['text']}, 'why': {lang: row['why']}, **({'caveat': {lang: row['caveat']}} if row.get('caveat') else {}),
            'refers_to': parts + [r for r in row['refers'] if r not in parts],
            'checked': {'vi_reader': vi.READER if lang == 'vi' else None, 'status': 'retired' if row.get('hidden') else 'checked'}}


def wanted():
    """card -> the tips the tables put on it, in order."""
    out = {}
    for lang, table in TABLES.items():
        for row in table.AIDS:
            for card in row['cards']:
                out.setdefault(card, []).append(own_tip(row, lang))
        for home, tip_id, cards, refers in table.ALSO:
            pack, part = home.split('/', 1)
            tip = next(t for t in read(path(pack))['parts'][part]['tips'] if t['id'] == tip_id)
            for card in cards:
                own = card.split('/', 1)[1]
                out.setdefault(card, []).append({**tip, 'refers_to': [own] + [r for r in tip['refers_to'] + refers if r != own]})
    return out


def reword(tip):
    """The words, the languages and the books of a tip that the packs hold themselves."""
    for lang, table in TABLES.items():
        for key, words in table.WORDS.get(tip['id'], {}).items():
            said = tip.setdefault(key, {})
            if words is None:
                said.pop(lang, None)
                if not said:
                    del tip[key]
            else:
                said[lang] = words
        have = tip['origin'].setdefault('sources', [])
        have += [{'ref': s} for s in table.BOOKS.get(tip['id'], []) if s not in [h['ref'] for h in have]]
        if tip['id'] in table.CUT and lang in tip.get('langs', TABLES):
            others = [x for x in tip.get('langs', TABLES) if x != lang and tip['text'].get(x)]
            if others:
                tip['langs'] = others
            else:
                tip['checked']['status'] = 'retired'
        if lang == 'vi' and table.WORDS.get(tip['id']):
            tip['checked']['vi_reader'] = table.READER
        if tip['id'] in getattr(table, 'SHOWN', []):
            tip['checked']['status'] = 'checked'


def sources(check):
    """Adds the pages of SOURCES to content/sources.json; returns the ids that were missing."""
    p = os.path.join(ROOT, 'content', 'sources.json')
    text = open(p, encoding='utf-8').read()
    doc = json.loads(text)
    how = layout(text, doc)
    have = {s['id'] for s in doc['sources']}
    new = [s for table in TABLES.values() for s in getattr(table, 'SOURCES', []) if s['id'] not in have]
    if new and not check:
        doc['sources'] += new
        open(p, 'w', encoding='utf-8').write(json.dumps(doc, ensure_ascii=False, **how) + text[len(text.rstrip('\n')):])
    return [s['id'] for s in new]


def write(check):
    """Puts everything into the packs; returns the packs that changed and the ids of WORDS, CUT and BOOKS that no pack holds."""
    rows, changed = wanted(), []
    homes = {(home, tip_id) for table in TABLES.values() for home, tip_id, _, _ in table.ALSO}
    shared = {tip_id for _, tip_id in homes}
    lost = {tip_id for table in TABLES.values() for tip_id in [*table.WORDS, *table.CUT, *table.BOOKS, *getattr(table, 'SHOWN', [])]}
    for pack in packs():
        text = open(path(pack), encoding='utf-8').read()
        doc = json.loads(text)
        how = layout(text, doc)
        cards = {c['id']: c for c in read(os.path.join(ROOT, 'content', pack, 'cards.json'))['cards']}
        for part, entry in doc['parts'].items():        # what an earlier run put there and the tables no longer name
            here = pack + '/' + part
            keep = {t['id'] for t in rows.get(here, [])}
            entry['tips'] = [t for t in entry['tips'] if t['id'] in keep or (here, t['id']) in homes or not (t['id'][:3] in ('vi.', 'en.') or t['id'] in shared)]
        for card, tips in rows.items():
            if card.split('/', 1)[0] != pack:
                continue
            part = card.split('/', 1)[1]
            names = cards[part]['names']                # (a KeyError here: the card does not exist)
            entry = doc['parts'].setdefault(part, {'names': {'vi': names['vi'], 'vi_alt': names.get('vi_alt', []), 'en': names['en']}, 'no_rule_line': False, 'tips': []})
            for tip in tips:
                at = next((i for i, t in enumerate(entry['tips']) if t['id'] == tip['id']), None)
                if at is None:
                    entry['tips'].append(tip)
                else:
                    entry['tips'][at] = tip
        for entry in doc['parts'].values():
            for tip in entry['tips']:
                lost.discard(tip['id'])
                reword(tip)
        new = json.dumps(doc, ensure_ascii=False, **how) + text[len(text.rstrip('\n')):]
        if new != text:
            changed.append(pack)
            if not check:
                open(path(pack), 'w', encoding='utf-8').write(new)
    return changed, sorted(lost)


# ---- the letters ----
LETTERS = {'ngh', 'ng', 'nh', 'th', 'tr', 'ch', 'ph', 'kh', 'gh', 'gi', 'qu'}      # (or one letter, which any word that begins with it fits)
LINE = re.compile(r'^([^\W\d_]{1,3}) – ([^:]+): (.+?)\.?$')
# a word without its tone, so that Ổ begins with Ô: the letter keeps its own mark (ô, ơ, ă, đ)
TONES = {ord(c): None for c in '\u0300\u0301\u0303\u0309\u0323'}


def words(text):
    return re.findall(r'[^\W\d_]+', text)


def flat(word):
    return unicodedata.normalize('NFC', unicodedata.normalize('NFD', word.lower()).translate(TONES))


def letters(tip):
    """What does not fit in the lines "Ch – Chị: gân cơ chày sau" of one tip."""
    out, said = [], []
    for line in (tip.get('why') or {}).get('vi', '').split('\n'):
        m = LINE.match(line)
        key = m and flat(m.group(1))
        if not m or (len(key) > 1 and key not in LETTERS):
            continue
        word, thing = m.group(2), m.group(3)
        said.append(word)
        if not flat(word).startswith(key):
            out.append(f'“{word}” does not begin with {m.group(1)}')
        if not any(flat(w).startswith(key) for w in words(thing)):
            out.append(f'nothing in “{thing}” begins with {m.group(1)}')
    if said:
        quote = re.search(r'“([^”]+)”', tip['text']['vi'])
        rest = words(quote.group(1)) if quote else []
        for word in (w for s in said for w in words(s)):
            if word in rest:
                rest = rest[rest.index(word) + 1:]
            else:
                out.append(f'“{word}” does not stand in the sentence in this order')
    return out


def misfits():
    out, seen = [], set()
    for pack in packs():
        for part in read(path(pack))['parts'].values():
            for tip in part['tips']:
                shown = tip['checked']['status'] == 'checked' and 'vi' in tip.get('langs', ['vi']) and tip['origin']['type'] != 'circulating-en'
                if shown and tip['text'].get('vi') and tip['id'] not in seen:
                    seen.add(tip['id'])
                    out += [f'{pack} {tip["id"]}: {x}' for x in letters(tip)]
    return out


def main():
    check = '--check' in sys.argv
    added = sources(check)
    known = {s['id']: s for s in read(os.path.join(ROOT, 'content', 'sources.json'))['sources']}
    cited = {(row['id'], s) for table in TABLES.values() for row in table.AIDS for s in row['sources']} | {(i, s) for table in TABLES.values() for i, refs in table.BOOKS.items() for s in refs}
    bad = [f'{i}: the source {s} is not in content/sources.json, or has no address' for i, s in sorted(cited) if not known.get(s, {}).get('url')]
    changed, lost = ([], []) if bad else write(check)
    changed += ['sources.json'] if added else []
    bad += [f'no pack holds the tip {i}' for i in lost]
    bad += [f'content/{pack}{"" if pack.endswith(".json") else "/tips.json"} does not hold what the tables say: run python3 tools/tips/build.py' for pack in changed if check]
    bad += misfits()
    print('\n'.join(bad))
    own = [row for table in TABLES.values() for row in table.AIDS]
    also = [row for table in TABLES.values() for row in table.ALSO]
    print(f'OWN TIPS: {"FAIL" if bad else "PASS"} ({len(own)} own tips on {sum(len(r["cards"]) for r in own)} cards, {len(also)} others on {sum(len(a[2]) for a in also)} further cards, '
          f'{sum(len(t.WORDS) for t in TABLES.values())} with words of their own by language, {len(vi.CUT)} not shown in Vietnamese, {len(en.CUT)} not in English'
          + (f'; written into {", ".join(changed)}' if changed and not check else '') + ')')
    sys.exit(1 if bad else 0)


if __name__ == '__main__':
    main()
