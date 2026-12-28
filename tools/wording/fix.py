#!/usr/bin/env python3
"""Brings the wording of the app's texts to the project's style (Vietnamese and English).

    python3 tools/wording/fix.py            rewrite the data files in place (content/, models/*/landmarks.json …)
    python3 tools/wording/fix.py --check    change nothing; exit 1 when a file still holds an old sentence
    python3 tools/wording/fix.py --sources  also the sentences kept in the build tools (tools/**/*.py, *.json, *.mjs),
                                            whole or as the text after a label ("Origin: " + text + ".")
    python3 tools/wording/fix.py --check --built   also list the texts that follow a sentence or a rule

It swaps whole texts: each old sentence in tables/<lang>-*.json for its new one; a text built from such a sentence
("Xương chậu: " in front of it, or the sentence with a blank, see texts.py) follows it; a question's wording made
from a template follows its rule in rules.py. No name, number or id is touched, and a file keeps its layout. It can run any number of times: run it after any tool that writes content
(a builder brings the old sentences back until its own source is corrected), then tools/wording/check.py.
The style rules are in README.md beside this file.
"""
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import texts  # noqa: E402


def fix_json(text, rewriter, log=None):
    """(new text of the file, number of sentences changed)"""
    out, last, n = [], 0, 0
    for path, start, end, value in texts.strings(text):
        lang = texts.lang_of(path)
        new, how = rewriter.new(lang, value) if lang else (None, None)
        if new is None:
            continue
        if log is not None and how != 'table':
            log.setdefault((how, lang, value), new)
        out.append(text[last:start])
        out.append(texts.encode(new, text[start:end]))
        last = end
        n += 1
    out.append(text[last:])
    return ''.join(out), n


def quoted(s):
    """The ways a sentence stands in a tool's source: between quotes, with the quote inside it escaped or not."""
    forms = []
    for q in ("'", '"'):
        body = s.replace('\\', '\\\\').replace(q, '\\' + q)
        forms.append((q + body + q, q))
        if body != s:
            forms.append((q + s + q, q))
    return forms


LABEL = re.compile(r'^([^:.]{2,30}): (.+?)\.?$', re.S)


def bodies(old, new):
    """A labelled line as some builders keep it, without its label ("Origin: " + text + "."): the pairs (old text,
    new text) to look for, with and without the full stop, and with a capital first letter (a builder that lowers
    it behind the label). Nothing when the two lines do not carry the same label or the text is too short to be
    told from a name."""
    a, b = LABEL.match(old), LABEL.match(new)
    if not (a and b and a.group(1) == b.group(1) and len(a.group(2)) >= 12 and a.group(2) != b.group(2)):
        return []
    x, y = a.group(2), b.group(2)
    cap = lambda t: t[:1].upper() + t[1:]
    pairs = [(x, y), (x + '.', y + '.')]
    if cap(x) != x:
        pairs += [(cap(x), cap(y)), (cap(x) + '.', cap(y) + '.')]
    return pairs


# tools whose short texts are the Play row's words, not a card's line without its label: only whole sentences there
NO_BODY = ('tools/motions/',)


LITERAL = re.compile(r"""'((?:[^'\\\n]|\\.)*)'|"((?:[^"\\\n]|\\.)*)\"""")


def followed(text, rewriter, app):
    """The sentences of a tool that no table holds as they stand there: one from before a swap ("big toe"), one that follows
    a rule. Only those whose new wording is a text of the app now (app), so that no other string of a tool is touched."""
    n, failed = 0, len(rewriter.failed)

    def new(m):
        nonlocal n
        q, body = m[0][0], m[1] if m[1] is not None else m[2]
        s = re.sub(r'\\(.)', r'\1', body)
        if ' ' in s and s not in app:
            for lang in texts.LANGS:
                made = rewriter.new(lang, s)[0]
                if made in app:
                    n += 1
                    return q + made.replace('\\', '\\\\').replace(q, '\\' + q) + q
        return m[0]
    text = LITERAL.sub(new, text)
    del rewriter.failed[failed:]   # (a piece of a sentence in a tool is no text of the app that has to follow)
    return text, n


def fix_source(text, tables, rel=''):
    n = 0
    bare = not rel.startswith(NO_BODY)
    for lang in texts.LANGS:
        for old, new in tables[lang].items():
            for a, b in [(old, new)] + (bodies(old, new) if bare else []):
                if a not in text and a.replace("'", "\\'") not in text and a.replace('"', '\\"') not in text:
                    continue
                for form, q in quoted(a):
                    if form in text:
                        text = text.replace(form, q + b.replace('\\', '\\\\').replace(q, '\\' + q) + q)
                        n += 1
    return text, n


def main():
    check = '--check' in sys.argv
    tables = texts.load_tables()
    rewriter = texts.Rewriter(tables)
    log = {}
    changed = 0
    for rel in texts.data_files():
        p = os.path.join(texts.ROOT, rel)
        text = open(p, encoding='utf-8').read()
        new, n = fix_json(text, rewriter, log)
        if n and new != text:
            changed += n
            print(f'{"old wording" if check else "fixed"}: {n:>5}  {rel}')
            if not check:
                open(p, 'w', encoding='utf-8').write(new)
    if '--sources' in sys.argv:
        import glob
        app = {v for rel in texts.data_files() for path, _, _, v in texts.strings(open(os.path.join(texts.ROOT, rel), encoding='utf-8').read()) if texts.lang_of(path)}
        for pat in ('tools/**/*.py', 'tools/**/*.mjs', 'tools/**/*.json'):
            for p in sorted(glob.glob(os.path.join(texts.ROOT, pat), recursive=True)):
                rel = os.path.relpath(p, texts.ROOT).replace(os.sep, '/')
                if rel.startswith('tools/wording/'):
                    continue
                text = open(p, encoding='utf-8').read()
                if rel.endswith('.json'):
                    new, n = fix_json(text, rewriter)
                else:
                    new, n, more = text, 0, True
                    while more:   # (a line put in from the tables may need a swap after it)
                        new, a = fix_source(new, tables, rel)
                        new, more = followed(new, rewriter, app)
                        n += a + more
                if n and new != text:
                    changed += n
                    print(f'{"old wording" if check else "fixed"}: {n:>5}  {rel}')
                    if not check:
                        open(p, 'w', encoding='utf-8').write(new)
    total = sum(len(t) for t in tables.values())
    if '--built' in sys.argv:   # the texts that followed a sentence or a rule, to read them over
        for (how, lang, old), new in sorted(log.items()):
            print(f'{how} {lang}\n  - {old}\n  + {new}')
    failed = sorted(set(rewriter.failed))
    for lang, value, old in failed:
        print(f'cannot follow ({lang}): {value}\n    its sentence changed: {old}\n    write the new text into a table')
    if check:
        print(f'WORDING FIX: {"FAIL, " + str(changed) + " old sentences (run tools/wording/fix.py)" if changed else "PASS"} ({total} sentences in the tables)')
        sys.exit(1 if changed else 0)
    print(f'wording: {changed} sentences rewritten ({total} in the tables)')


if __name__ == '__main__':
    main()
