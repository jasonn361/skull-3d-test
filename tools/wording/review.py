#!/usr/bin/env python3
"""How the tables of fix.py are written: the sentences of a file listed for reading, and the new ones taken in.

    python3 tools/wording/review.py list content/skull/cards.json [--all] [--built] [--from N] [--max N]
        every sentence not looked at yet, Vietnamese over English, each with a short id, under its card or fact;
        texts that follow a sentence or a rule by themselves (see fix.py) are left out unless --built is given;
        --skip FILE: lines "vi<TAB>regex" or "en<TAB>regex" of template wordings already judged, left out too
    python3 tools/wording/review.py add EDITS.tsv NAME
        EDITS.tsv: one line "id<TAB>new sentence" for each sentence that changes (others are left out; a text of
        several lines is written on one line with \\n between its lines);
        they go into tables/vi-NAME.json and tables/en-NAME.json after the checks below

Checks at "add" (a change of wording must not change a fact): the numbers, vertebra and nerve-root codes, blanks
(____), slots ({name}), the words left and right, a leading label ("Nguyên ủy: ") and the kind of ending stay the
same; anatomical names that stood in the old sentence stand in the new one. A line that fails is not taken; add
"!" after the id to take it all the same once it has been looked at ("3f2a91c!<TAB>…").
"""
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import texts  # noqa: E402

STATE = os.environ.get('WORDING_STATE', '/tmp/wording-seen.json')
LEADS = {'vi': ['Nguyên ủy', 'Bám tận', 'Động tác', 'Chức năng', 'Chỗ bám', 'Thần kinh', 'Mạch máu', 'Cấp máu', 'Che phủ'],
         'en': ['Origin', 'Insertion', 'Action', 'Function', 'Attachments', 'Nerve', 'Nerve supply', 'Blood supply', 'Covers']}


def full_id(lang, text):
    return hashlib.sha1((lang + '\0' + text).encode('utf-8')).hexdigest()


def sid(lang, text):
    return full_id(lang, text)[:7]


def all_strings():
    """{short id: {long id: (lang, text)}} over every data file; nearly always one sentence to a short id."""
    out = {}
    for rel in texts.data_files():
        text = open(os.path.join(texts.ROOT, rel), encoding='utf-8').read()
        for path, _, _, value in texts.strings(text):
            lang = texts.lang_of(path)
            if lang:
                long = full_id(lang, value)
                out.setdefault(long[:7], {})[long] = (lang, value)
    return out


def units(text):
    """The sentences of a file in order, as (context, {'vi': …, 'en': …}); the context is the nearest id above."""
    doc = json.loads(text)

    def walk(o, ctx):
        if isinstance(o, dict):
            if isinstance(o.get('id'), str):
                names = o.get('names') if isinstance(o.get('names'), dict) else {}
                ctx = o['id'] + (' — ' + str(names.get('vi', '')) + ' | ' + str(names.get('en', '')) if names else '')
                if o.get('about') and isinstance(o['about'], str):
                    ctx += ' (' + o['about'] + ')'
            pair = {k: o[k] for k in texts.LANGS if isinstance(o.get(k), str)}
            if pair:
                yield ctx, pair
            for k, v in o.items():
                tips = k == 'parts' and isinstance(v, dict) and any(isinstance(x, dict) and 'tips' in x for x in v.values())
                if (k in texts.NAME_KEYS and not tips) or (k in texts.LANGS and isinstance(v, str)):
                    continue
                sub = ctx
                if not isinstance(o.get('id'), str) and isinstance(v, (dict, list)) and not k.isdigit() and k not in ('text', 'core', 'extra', 'tips', 'why', 'cards', 'facts', 'questions', 'relations'):
                    sub = (ctx + ' › ' if ctx else '') + k
                yield from walk(v, sub)
        elif isinstance(o, list):
            for v in o:
                yield from walk(v, ctx)
    yield from walk(doc, '')


def cmd_list(args):
    show_all = '--all' in args
    start = int(args[args.index('--from') + 1]) if '--from' in args else 0
    most = int(args[args.index('--max') + 1]) if '--max' in args else 10 ** 9
    files = [a for i, a in enumerate(args) if not a.startswith('--') and (i == 0 or args[i - 1] not in ('--from', '--max', '--skip'))]
    seen = set() if show_all else set(json.load(open(STATE))) if os.path.exists(STATE) else set()
    tables = texts.load_tables()
    news = {lang: set(t.values()) for lang, t in tables.items()}
    rewriter = texts.Rewriter(tables)
    corpus = {lang: set() for lang in texts.LANGS}
    for rel in texts.data_files():
        for path, _, _, value in texts.strings(open(os.path.join(texts.ROOT, rel), encoding='utf-8').read()):
            if texts.lang_of(path):
                corpus[texts.lang_of(path)].add(value)
    bases = {lang: texts.Bases(corpus[lang]) for lang in texts.LANGS}

    names = name_list(short=True)
    judged = {lang: [] for lang in texts.LANGS}   # wordings from a template that were read once and are fine
    if '--skip' in args:
        for line in open(args[args.index('--skip') + 1], encoding='utf-8'):
            if line.strip() and not line.startswith('#'):
                lang, _, pattern = line.rstrip('\n').partition('\t')
                judged[lang].append(re.compile(pattern))

    def settled(lang, text):
        """Nothing to read: seen, already reworded, a bare name, or it follows a sentence or a rule by itself."""
        if sid(lang, text) in seen or text in tables[lang] or text in news[lang] or text.lower() in names[lang]:
            return True
        if any(p.fullmatch(text) for p in judged[lang]):
            return True
        if '--built' in args:
            return False
        parts = texts.pieces(text)
        return bool(bases[lang].of(text) or rewriter.by_rule(lang, text) is not None
                    or (len(parts) > 1 and all(part in corpus[lang] for part in parts)))
    n = shown = 0
    for rel in files:
        if os.path.isdir(os.path.join(texts.ROOT, rel)):
            found = sorted(os.listdir(os.path.join(texts.ROOT, rel)))
            order = ['cards.json', 'facts.json', 'relations.json', 'tips.json', 'questions.json']
            rels = [rel.rstrip('/') + '/' + f for f in order if f in found] + [rel.rstrip('/') + '/' + f for f in found if f.endswith('.json') and f not in order]
        else:
            rels = [rel]
        for r in rels:
            last = None
            head = False
            for ctx, pair in units(open(os.path.join(texts.ROOT, r), encoding='utf-8').read()):
                ids = {lang: sid(lang, t) for lang, t in pair.items()}
                todo = [lang for lang in pair if not settled(lang, pair[lang])]
                if not todo:
                    continue
                n += 1
                if n <= start:
                    continue
                if shown >= most:
                    break
                shown += 1
                if not head:
                    print('# ' + r)
                    head = True
                if ctx != last:
                    print('@ ' + ctx)
                    last = ctx
                for lang in texts.LANGS:
                    if lang in pair:
                        mark = '' if lang in todo else '='
                        print(f'{ids[lang]}{mark} {pair[lang]}')
                seen.update(ids[lang] for lang in pair)
    if not show_all:
        json.dump(sorted(seen), open(STATE, 'w'))
    print(f'-- {shown} shown' + (f', more after --from {start + shown}' if shown >= most else ''), file=sys.stderr)


NUM = re.compile(r'\d+(?:[.,]\d+)?|\b(?:[CTLS]\d+|[IVX]+)\b|½|⅓|¼|⅔|¾')
SIDES = {'vi': ['trái', 'phải'], 'en': ['left', 'right']}


def facts_of(lang, s):
    low = s.lower()
    return {
        'numbers': sorted(NUM.findall(s)),
        'blanks': s.count('____'),
        'slots': sorted(re.findall(r'\{\w+\}', s)),
        'sides': [len(re.findall(r'(?<![\w])' + w + r'(?![\w])', low)) for w in SIDES[lang]],
        'lead': next((lead for lead in LEADS[lang] if s.startswith(lead + ': ')), None),
        'end': s.rstrip('”"\')')[-1:] if s.rstrip('”"\')')[-1:] in '.?!:…' else '',
        'capital': s[:1].isupper() if s[:1].isalpha() else None,
    }


def name_list(short=False):
    idx = json.load(open(os.path.join(texts.ROOT, 'content', 'index.json'), encoding='utf-8'))['entities']
    out = {lang: set() for lang in texts.LANGS}
    for e in idx.values():
        for lang in texts.LANGS:
            if isinstance(e.get(lang), str) and (short or len(e[lang]) > 5):
                out[lang].add(e[lang].lower())
    return out


def problems(lang, old, new, names):
    out = []
    a, b = facts_of(lang, old), facts_of(lang, new)
    for k in a:
        if a[k] != b[k]:
            out.append(f'{k}: {a[k]} -> {b[k]}')
    if '  ' in new or re.search(r' [,.;:?!]', new) or new != new.strip():
        out.append('spacing')
    for q, r in (('“', '”'), ('(', ')')):
        if new.count(q) != new.count(r):
            out.append('unbalanced ' + q + r)
    lo, ln = old.lower(), new.lower()
    gone = [n for n in names[lang] if n in lo and n not in ln]
    gone = [n for n in gone if not any(n != m and n in m for m in gone)]
    if gone:
        out.append('names gone: ' + '; '.join(sorted(gone)))
    return out


def cmd_add(args):
    edits, name = args[0], args[1]
    known = all_strings()
    names = name_list()
    tables = {lang: {} for lang in texts.LANGS}
    paths = {lang: os.path.join(texts.HERE, 'tables', f'{lang}-{name}.json') for lang in texts.LANGS}
    for lang, p in paths.items():
        if os.path.exists(p):
            tables[lang] = json.load(open(p, encoding='utf-8'))
    bad = took = same = 0
    for line in open(edits, encoding='utf-8'):
        line = line.rstrip('\n')
        if not line.strip() or line.startswith('#'):
            continue
        i, _, new = line.partition('\t')
        if not _:
            i, _, new = line.partition(' ')
        force = i.endswith('!')
        i = i.rstrip('!')
        fits = {long: v for long, v in known.get(i[:7], {}).items() if long.startswith(i)}
        if len(fits) != 1:
            print('?? no sentence with id', i) if not fits else print(f'?? {len(fits)} sentences with id {i}, write a longer one:\n' + '\n'.join(f'   {long[:12]} {v[1]}' for long, v in fits.items()))
            bad += 1
            continue
        lang, old = next(iter(fits.values()))
        new = new.strip().replace('\\n', '\n')   # (a text of several lines is written on one line, with \n between them)
        if new == old:
            same += 1
            continue
        why = problems(lang, old, new, names)
        if why and not force:
            print(f'-- {i} not taken: ' + ' | '.join(why) + f'\n   old: {old}\n   new: {new}')
            bad += 1
            continue
        tables[lang][old] = new
        took += 1
    for lang, p in paths.items():
        if tables[lang]:
            with open(p, 'w', encoding='utf-8') as fh:
                fh.write('{\n' + ',\n'.join(json.dumps(k, ensure_ascii=False) + ': ' + json.dumps(v, ensure_ascii=False) for k, v in tables[lang].items()) + '\n}\n')
    print(f'taken {took}, unchanged {same}, not taken {bad}')


if __name__ == '__main__':
    if len(sys.argv) > 2 and sys.argv[1] == 'list':
        cmd_list(sys.argv[2:])
    elif len(sys.argv) > 3 and sys.argv[1] == 'add':
        cmd_add(sys.argv[2:])
    else:
        print(__doc__)
