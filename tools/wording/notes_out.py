#!/usr/bin/env python3
"""Two notes on how books name or divide things, which the app no longer shows.

The person's rule: what books dispute is not shown. These two notes were stored as cross-checked facts, because
each only says how books name things; the coordinator ruled on 2026-12-28 that they go too and that the app shows
the VTT book's division alone:

- the tarsal bones in two rows (the Vietnamese books; VTT p.106: "Gồm 7 xương, xếp thành 2 hàng trước và sau") or
  in three (some English books): the fact f.tarsals.rows states the two rows as they are, without "Vietnamese
  textbooks describe" (its wording stands in tables/*-81-second-reading-2.json, so fix.py writes it), the card's
  line on three rows goes, and the source that describes three rows is no longer cited for the fact;
- ribs 8 to 12 all called false ribs by some books (the app follows VTT: false ribs 8 to 10, floating ribs 11 and
  12): the fact f.ribs_false.naming is marked "disputed", which hides its line and its bullet like those of every
  disputed fact (sentences() and factLines() in js/content.js).

It changes the two packs in place and keeps their layout (one line each); a second run changes nothing.

    python3 tools/wording/notes_out.py            make the changes
    python3 tools/wording/notes_out.py --check    change nothing; exit 1 when a note is back
Run it after fix.py whenever content/lower_limb or content/thorax was taken from an older copy.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def span(text, at):
    """(start, end) of the JSON object that begins at text[at] == '{'."""
    depth, i, quoted = 0, at, False
    while i < len(text):
        c = text[i]
        if quoted:
            if c == '\\':
                i += 1
            elif c == '"':
                quoted = False
        elif c == '"':
            quoted = True
        elif c == '{':
            depth += 1
        elif c == '}':
            depth -= 1
            if depth == 0:
                return at, i + 1
        i += 1
    raise ValueError('object not closed')


def objects(text, key, value):
    """The spans of every object of the file that holds "key": "value" as its first pair."""
    out, at = [], 0
    for lead in ('{"%s":"%s"' % (key, value), '{"%s": "%s"' % (key, value)):
        at = text.find(lead)
        while at >= 0:
            out.append(span(text, at))
            at = text.find(lead, at + 1)
    return out


def tarsal_fact(text):
    """f.tarsals.rows cites only the two books that describe two rows."""
    for a, b in objects(text, 'id', 'f.tarsals.rows'):
        obj = text[a:b]
        for ref in ('{"ref":"tma-foot-bones"}', '{"ref": "tma-foot-bones"}'):
            for form in (',' + ref, ', ' + ref):
                obj = obj.replace(form, '')
        text = text[:a] + obj + text[b:]
    return text


def tarsal_card(text):
    """The tarsal bones' card loses its line on three rows."""
    lead = '{"vi":"Một số sách tiếng Anh chia thành ba hàng'
    at = text.find(lead)
    if at < 0:
        return text
    a, b = span(text, at)
    if text[b:b + 1] == ',':
        b += 1
    elif text[a - 1:a] == ',':
        a -= 1
    return text[:a] + text[b:]


def ribs_fact(text):
    """f.ribs_false.naming is disputed."""
    for a, b in objects(text, 'id', 'f.ribs_false.naming'):
        obj = text[a:b]
        for form in ('"status":"cross_checked"', '"status": "cross_checked"'):
            obj = obj.replace(form, form.replace('cross_checked', 'disputed'))
        text = text[:a] + obj + text[b:]
    return text


STEPS = [('content/lower_limb/facts.json', tarsal_fact), ('content/lower_limb/cards.json', tarsal_card), ('content/thorax/facts.json', ribs_fact)]


def state():
    """What still shows a note: a list of findings, empty when both are out."""
    out = []
    facts = {f['id']: f for f in json.load(open(os.path.join(ROOT, 'content/lower_limb/facts.json'), encoding='utf-8'))['facts']}
    rows = facts['f.tarsals.rows']
    if 'ba hàng' in rows['text']['vi'] or 'three' in rows['text']['en']:
        out.append('f.tarsals.rows still tells of three rows (run tools/wording/fix.py first)')
    if any(s.get('ref') == 'tma-foot-bones' for s in rows.get('sources', [])):
        out.append('f.tarsals.rows still cites the source that describes three rows')
    for card in json.load(open(os.path.join(ROOT, 'content/lower_limb/cards.json'), encoding='utf-8'))['cards']:
        for row in card.get('text', {}).get('core', []) + card.get('text', {}).get('extra', []):
            if 'ba hàng' in row.get('vi', '') or 'three rows' in row.get('en', ''):
                out.append(f'card {card["id"]} still has the line on three rows')
    ribs = {f['id']: f for f in json.load(open(os.path.join(ROOT, 'content/thorax/facts.json'), encoding='utf-8'))['facts']}
    if ribs['f.ribs_false.naming'].get('status') != 'disputed':
        out.append('f.ribs_false.naming is not marked disputed')
    return out


def main():
    check = '--check' in sys.argv
    changed = 0
    for rel, step in STEPS:
        p = os.path.join(ROOT, rel)
        text = open(p, encoding='utf-8').read()
        new = step(text)
        if new != text:
            json.loads(new)
            changed += 1
            if not check:
                open(p, 'w', encoding='utf-8').write(new)
                print('changed:', rel)
    left = state()
    for line in left:
        print(line)
    print('NOTES OUT: ' + ('FAIL' if left else 'PASS') + ' (tarsal bones: the two rows of the VTT book alone; the note on ribs 8 to 12: hidden)')
    sys.exit(1 if left else 0)


if __name__ == '__main__':
    main()
