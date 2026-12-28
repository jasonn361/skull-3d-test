#!/usr/bin/env python3
"""Proof that a wording release changed words only: no fact, number, side, name or id.

    python3 tools/wording/same_data.py OLD NEW [--numbers]
        OLD, NEW: two copies of the site (a folder each, e.g. exports of main and of the branch)

Every file under content/ and models/ is compared. A file passes when its two copies are the same, or when it
is a data file with sentences (the list of texts.py) and its copies differ in nothing but sentences: string
values that texts.py reads as Vietnamese or English text. A changed name (a text under a name key, or any
change in a names file such as content/index.json), number, id, key, order or length fails, and so does any
other file that differs (a model, a picture) and a file that exists on one side only.

A sentence whose numbers, vertebra or nerve-root codes, blanks (____), slots ({name}) or words left and right
are not the same before and after is counted apart; --numbers lists these for reading (review.py takes such a
sentence only when it is forced after a look).

Last line: "SAME DATA: PASS (N sentences differ in M files)" or "SAME DATA: FAIL (K)". Exit 0 or 1.
"""
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import texts  # noqa: E402

NUM = re.compile(r'\d+(?:[.,]\d+)?|\b(?:[CTLS]\d+|[IVX]+)\b|½|⅓|¼|⅔|¾')
SIDES = {'vi': ['trái', 'phải'], 'en': ['left', 'right']}

def facts_of(lang, s):
    low = s.lower()
    return (sorted(NUM.findall(s)), s.count('____'), sorted(re.findall(r'\{\w+\}', s)),
            [len(re.findall(r'(?<![\w])' + w + r'(?![\w])', low)) for w in SIDES[lang]])


def walk(a, b, path, out):
    """Differences of two parsed values: ('text', path, old, new) for sentences, ('data', path, why) otherwise."""
    if type(a) is not type(b):
        out.append(('data', path, f'{type(a).__name__} became {type(b).__name__}'))
    elif isinstance(a, dict):
        if list(a) != list(b):
            gone, came = [k for k in a if k not in b], [k for k in b if k not in a]
            out.append(('data', path, 'keys differ' + (f': gone {gone[:5]}' if gone else '') + (f', new {came[:5]}' if came else '') + ('' if gone or came else ' in order')))
        for k in a:
            if k in b:
                walk(a[k], b[k], path + (k,), out)
    elif isinstance(a, list):
        if len(a) != len(b):
            out.append(('data', path, f'{len(a)} entries became {len(b)}'))
        for i, (x, y) in enumerate(zip(a, b)):
            walk(x, y, path + (i,), out)
    elif a != b:
        lang = texts.lang_of(path) if isinstance(a, str) else None
        if lang:
            out.append(('text', path, a, b, lang))
        else:
            out.append(('data', path, f'{json.dumps(a, ensure_ascii=False)[:80]} became {json.dumps(b, ensure_ascii=False)[:80]}'))


def tree(root):
    out = set()
    for top in ('content', 'models'):
        for d, _, names in os.walk(os.path.join(root, top)):
            out.update(os.path.relpath(os.path.join(d, n), root).replace(os.sep, '/') for n in names)
    return out


def main(old, new):
    files = {root: tree(root) for root in (old, new)}
    sentences = set(texts.data_files(old)) | set(texts.data_files(new))
    bad, looked, changed, touched = [], [], 0, 0
    for rel in sorted(files[old] ^ files[new]):
        bad.append(f'{rel}: only in {"OLD" if rel in files[old] else "NEW"}')
    for rel in sorted(files[old] & files[new]):
        ta, tb = (open(os.path.join(root, rel), 'rb').read() for root in (old, new))
        if ta == tb:
            continue
        if rel not in sentences:
            bad.append(f'{rel}: differs (not a file with sentences)')
            continue
        out = []
        walk(json.loads(ta), json.loads(tb), (), out)
        n = 0
        for d in out:
            where = rel + ' ' + '/'.join(str(k) for k in d[1])
            if d[0] == 'data':
                bad.append(f'{where}: {d[2]}')
                continue
            _, _, a, b, lang = d
            n += 1
            if facts_of(lang, a) != facts_of(lang, b):
                looked.append(f'{where} [{lang}]\n    old: {a}\n    new: {b}')
        if n:
            touched += 1
            changed += n
    if '--numbers' in sys.argv:
        print('\n'.join(looked))
    print(f'same data: {changed} sentences differ in {touched} files; in {len(looked)} of them a number, a blank, a slot or a side word differs'
          + (' (--numbers lists them)' if looked and '--numbers' not in sys.argv else ''))
    for line in bad[:60]:
        print('  ' + line)
    print(f'SAME DATA: FAIL ({len(bad)})' if bad else f'SAME DATA: PASS ({changed} sentences differ in {touched} files)')
    return 1 if bad else 0


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    sys.exit(main(os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2])))
